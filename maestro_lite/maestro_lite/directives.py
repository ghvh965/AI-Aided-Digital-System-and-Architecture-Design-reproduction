"""Data-centric directives: parser, dataflow library, Table 1/2 lookups.

Directive syntax (paper Sec. 3.1):
    SpatialMap(size, offset) dim
    TemporalMap(size, offset) dim
    Cluster(k)

Semantics implemented in maestro_lite (see README "Assumptions"):
  * A directive tiles the *unique* index range of `dim` into chunks of
    `offset` new indices (when offset <= size); `size` is the length of the
    data window touched per chunk (for input dims Y/X with offset < size the
    difference size-offset is the halo shared with the neighbouring PE/time
    step).  For offset == size the window equals the chunk.
  * Outer-position directives are explored after inner-position ones; the
    innermost loop is the fastest-varying (time) loop.
  * Directives above `Cluster(k)` map across logical clusters
    (num_pes // k of them); directives below map across the k PEs of one
    cluster.  Without a Cluster directive the whole PE array is one cluster.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Dict, Iterable, List, Optional, Sequence, Tuple, Union


# ---------------------------------------------------------------------------
# Directive dataclasses
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class SpatialMap:
    dim: str
    size: int
    offset: int

    def __str__(self) -> str:  # pragma: no cover - cosmetic
        return f"SpatialMap({self.size}, {self.offset}) {self.dim}"


@dataclass(frozen=True)
class TemporalMap:
    dim: str
    size: int
    offset: int

    def __str__(self) -> str:  # pragma: no cover - cosmetic
        return f"TemporalMap({self.size}, {self.offset}) {self.dim}"


@dataclass(frozen=True)
class Cluster:
    k: int

    def __str__(self) -> str:  # pragma: no cover - cosmetic
        return f"Cluster({self.k})"


Directive = Union[SpatialMap, TemporalMap, Cluster]


# ---------------------------------------------------------------------------
# Dimension-name canonicalisation
# ---------------------------------------------------------------------------
_CANON = {
    "N": "N", "K": "K", "C": "C", "Y": "Y", "X": "X", "R": "R", "S": "S",
    "Y'": "Y", "X'": "X", "Y’": "Y", "X’": "X",
}
# canonical dims of the 2-D convolution iteration space (paper Fig. 1)
CONV_DIMS = ("N", "K", "C", "Y", "X", "R", "S")
OUTPUT_DIMS = ("N", "K", "Y", "X")          # output tensor O[n][k][y'][x']
INPUT_DIMS = ("N", "C", "Y", "X")           # input tensor I[n][c][y][x]
WEIGHT_DIMS = ("K", "C", "R", "S")          # filter tensor W[k][c][r][s]
REDUCTION_DIMS = ("C", "R", "S")


def canon_dim(name: str) -> str:
    name = name.strip().replace("′", "'")
    if name not in _CANON:
        raise ValueError(f"unknown dimension name: {name!r}")
    return _CANON[name]


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------
_ARG = r"((?:[^(),]|\([^()]*\))+)"
_DIR_RE = re.compile(
    r"^\s*(SpatialMap|TemporalMap)\s*\(\s*" + _ARG + r"\s*,\s*" + _ARG + r"\s*\)\s*([A-Za-z_][A-Za-z0-9_']*)\s*$"
)
_CLUSTER_RE = re.compile(r"^\s*Cluster\s*\(\s*" + _ARG + r"\s*\)\s*$")
_SZ_RE = re.compile(r"Sz\s*\(\s*([A-Za-z_][A-Za-z0-9_']*)\s*\)")


def _eval_int(expr: str, sizes: Optional[Dict[str, int]]) -> int:
    expr = expr.strip()
    if re.fullmatch(r"\d+", expr):
        return int(expr)
    if sizes is None:
        raise ValueError(f"non-numeric size {expr!r} needs a `sizes` mapping")

    def repl(m: re.Match) -> str:
        d = m.group(1)
        if d in sizes:
            return str(sizes[d])
        cd = canon_dim(d)
        if cd in sizes:
            return str(sizes[cd])
        raise KeyError(f"Sz({d}) cannot be resolved from {sorted(sizes)}")

    resolved = _SZ_RE.sub(repl, expr)
    if not re.fullmatch(r"[\d\s+\-*()]+", resolved):
        raise ValueError(f"cannot evaluate size expression {expr!r} -> {resolved!r}")
    return int(eval(resolved, {"__builtins__": {}}, {}))  # noqa: S307 - digits/operators only


def parse_directive(line: str, sizes: Optional[Dict[str, int]] = None) -> Optional[Directive]:
    """Parse one directive line.  Returns None for blank / comment lines."""
    line = line.split("//")[0].strip()
    if not line:
        return None
    m = _CLUSTER_RE.match(line)
    if m:
        return Cluster(k=_eval_int(m.group(1), sizes))
    m = _DIR_RE.match(line)
    if m:
        kind, size_s, off_s, dim = m.groups()
        dim = canon_dim(dim)
        size = _eval_int(size_s, sizes)
        offset = _eval_int(off_s, sizes)
        if size <= 0 or offset <= 0:
            raise ValueError(f"size/offset must be positive in {line!r}")
        if offset > size:
            raise ValueError(f"offset > size is not supported ({line!r})")
        cls = SpatialMap if kind == "SpatialMap" else TemporalMap
        return cls(dim=dim, size=size, offset=offset)
    raise ValueError(f"cannot parse directive line: {line!r}")


def parse_dataflow(text: Union[str, Sequence[str]], sizes: Optional[Dict[str, int]] = None) -> List[Directive]:
    """Parse a multi-line dataflow description (or a list of lines)."""
    lines = text.splitlines() if isinstance(text, str) else list(text)
    out: List[Directive] = []
    for ln in lines:
        d = parse_directive(ln, sizes)
        if d is not None:
            out.append(d)
    return out


def substitute_sizes(directives: Iterable[Directive], sizes: Dict[str, int]) -> List[Directive]:
    """Return a copy of `directives` with symbolic sizes resolved."""
    out: List[Directive] = []
    for d in directives:
        if isinstance(d, Cluster):
            k = _eval_int(d.k, sizes) if isinstance(d.k, str) else d.k
            out.append(Cluster(k=k))
            continue
        # directive objects already carry ints; symbolic ones arrive as strings
        size = _eval_int(d.size, sizes) if isinstance(d.size, str) else d.size
        off = _eval_int(d.offset, sizes) if isinstance(d.offset, str) else d.offset
        out.append(type(d)(dim=d.dim, size=size, offset=off))
    return out


def instantiate_dims(directives: Iterable[Directive], layer) -> List[Directive]:
    """Resolve Sz(...) in `directives` against a Layer (R,S,K,C,Y,X dims)."""
    sizes = {
        "N": layer.n, "K": layer.k, "C": layer.c,
        "Y": layer.y_out, "X": layer.x_out,
        "R": layer.r, "S": layer.s,
    }
    return substitute_sizes(directives, sizes)


# ---------------------------------------------------------------------------
# Table 1 (paper p.7): reuse opportunities from spatially mapped dim combined
# with innermost temporally mapped dim.  Lookup helper used by the classifier.
# ---------------------------------------------------------------------------
_TENSOR_NAMES = {"F": "filter", "I": "input", "O": "output"}

# spatial dim -> (coupled tensors, reused tensor, reuse kind)
_TABLE1_SPATIAL = {
    "K": (("F", "O"), "I", "Multicast"),
    "C": (("F", "I"), "O", "Reduction"),
    "R": (("F", "O"), "I", "Multicast"),
    "S": (("F", "O"), "I", "Multicast"),
    "Y": (("I", "O"), "F", "Multicast"),
    "X": (("I", "O"), "F", "Multicast"),
}
# combined (spatial dim, innermost temporal dim) -> (coupled, reused, kind)
_TABLE1_COMBINED = {
    ("K", "C"): (("F", "I"), "O", "Reduction"),
    ("K", "R"): (("F", "O"), "I", "Multicast"),
    ("K", "S"): (("F", "O"), "I", "Multicast"),
    ("K", "Y"): (("I", "O"), "F", "Multicast"),
    ("K", "X"): (("I", "O"), "F", "Multicast"),
    ("C", "K"): (("F", "O"), "I", "Multicast"),
    ("C", "R"): (("F", "O"), "I", "Multicast"),
    ("C", "S"): (("F", "O"), "I", "Multicast"),
    ("C", "Y"): (("I", "O"), "F", "Multicast"),
    ("C", "X"): (("I", "O"), "F", "Multicast"),
    ("R", "K"): (("F", "O"), "I", "Multicast"),
    ("R", "C"): (("F", "I"), "O", "Reduction"),
    ("R", "X"): (("I", "O"), "F", "Multicast"),
    ("R", "Y"): (("I", "O"), "F", "Multicast"),
    ("S", "K"): (("F", "O"), "I", "Multicast"),
    ("S", "C"): (("F", "I"), "O", "Reduction"),
    ("S", "X"): (("I", "O"), "F", "Multicast"),
    ("S", "Y"): (("I", "O"), "F", "Multicast"),
    ("Y", "K"): (("F", "O"), "I", "Multicast"),
    ("Y", "C"): (("F", "I"), "O", "Reduction"),
    ("Y", "R"): (("F", "O"), "I", "Multicast"),
    ("Y", "S"): (("F", "O"), "I", "Multicast"),
    ("X", "K"): (("F", "O"), "I", "Multicast"),
    ("X", "C"): (("F", "I"), "O", "Reduction"),
    ("X", "R"): (("F", "O"), "I", "Multicast"),
    ("X", "S"): (("F", "O"), "I", "Multicast"),
}

TABLE1_REUSE: Dict[Tuple[str, Optional[str]], Tuple[Tuple[str, ...], str, str]] = {}
for _sd, (_coupled, _reused, _kind) in _TABLE1_SPATIAL.items():
    TABLE1_REUSE[(_sd, None)] = (_coupled, _reused, _kind)
TABLE1_REUSE.update(_TABLE1_COMBINED)

# Table 2 (paper p.7): hardware implementation choices for each reuse type
TABLE2_HW_IMPL = {
    ("Spatial", "Multicast"): [
        "Fanout (bus, tree)", "Store-and-Forward (systolic array)"],
    ("Spatial", "Reduction"): [
        "Fanin (reduction tree)", "Reduce-and-Forward (systolic array)"],
    ("Temporal", "Multicast"): [
        "Multiple reads from a buffer (Buf -> MAC)"],
    ("Temporal", "Reduction"): [
        "Multiple read-modify-write to a buffer (Buf <-> MAC)"],
}


def table1_reuse(spatial_dim: Optional[str], temporal_dim: Optional[str] = None):
    """Look up Table 1.  Returns (coupled_tensors, reused_tensor, kind).

    `temporal_dim` is the innermost temporally mapped dimension (None = no
    temporal mapping given / spatial-only row of Table 1).
    """
    sd = canon_dim(spatial_dim) if spatial_dim else None
    td = canon_dim(temporal_dim) if temporal_dim else None
    key = (sd, td)
    if key in TABLE1_REUSE:
        return TABLE1_REUSE[key]
    if td is None and (sd, None) in TABLE1_REUSE:
        return TABLE1_REUSE[(sd, None)]
    raise KeyError(f"no Table 1 entry for spatial={spatial_dim!r}, temporal={temporal_dim!r}")


def table2_hw_impl(reuse_domain: str, kind: str) -> List[str]:
    return list(TABLE2_HW_IMPL[(reuse_domain, kind)])


# ---------------------------------------------------------------------------
# Dataflow library (paper Figures 4, 5, 6 and Table 3)
# ---------------------------------------------------------------------------
def fig4_directives() -> List[Directive]:
    """Figure 4(d) abbreviated dataflow (output-stationary 1-D conv)."""
    return parse_dataflow("SpatialMap(2, 2) X'\nTemporalMap(3, 3) S")


def fig4_full_directives() -> List[Directive]:
    """Figure 4(c) full directive list with all map targets (same mapping)."""
    return parse_dataflow(
        """
        // --- On-Chip Global Buffer ---
        TemporalMap(6, 6) X'
        TemporalMap(6, 6) S
        Cluster(3)
        // --- PE L1 buffer ---
        SpatialMap(2, 2) X'
        TemporalMap(3, 3) S
        Cluster(1)
        // --- PE L0 buffer (Reg) ---
        TemporalMap(1, 1) X'
        TemporalMap(1, 1) S
        """
    )


# Figure 5 A-F (paper p.5).  Each entry: (case, name, directive list, paper text)
FIG5_CASES: List[Tuple[str, str, str, str]] = [
    ("A", "Output-Stationary",
     "SpatialMap(1, 1) X'\nTemporalMap(1, 1) S",
     "Temporal reduction of outputs; Spatial multicast of filter weights"),
    ("B", "Weight-Stationary",
     "TemporalMap(1, 1) S\nSpatialMap(1, 1) X'",
     "Temporal multicast of weights; Spatial multicast of filter weights"),
    ("C", "Collaborative Output-Stationary",
     "TemporalMap(1, 1) X'\nSpatialMap(1, 1) S",
     "Temporal reduction of outputs; Spatial reduction of outputs"),
    ("D", "Collaborative Weight-Stationary",
     "SpatialMap(1, 1) S\nTemporalMap(1, 1) X'",
     "Temporal multicast of weights; Spatial reduction of outputs"),
    ("E", "Tiled Collaborative Weight-Stationary",
     "SpatialMap(2, 2) S\nTemporalMap(1, 1) X'",
     "Temporal multicast of weights; partial temporal multicast of inputs; Spatial reduction of outputs"),
    ("F", "Clustered Tiled Collaborative Weight-Stationary",
     "TemporalMap(3, 3) S\nSpatialMap(1, 1) X'\nCluster(3)\nSpatialMap(1, 1) S\nTemporalMap(1, 1) X'",
     "Temporal multicast of weights; Spatial reduction of outputs"),
]


def fig5_dataflows() -> List[Tuple[str, str, List[Directive], str]]:
    return [(cid, name, parse_dataflow(text), paper)
            for cid, name, text, paper in FIG5_CASES]


def fig6_directives() -> List[Directive]:
    """Figure 6(b) row-stationary dataflow (6-PE, 2 clusters x 3 PEs).

    Striped (`*`) and gray directives are included explicitly here.
    """
    return parse_dataflow(
        """
        TemporalMap(1, 1) N
        TemporalMap(3, 3) C
        TemporalMap(2, 2) K
        SpatialMap(3, 1) Y
        TemporalMap(3, 1) X
        TemporalMap(3, 3) R
        TemporalMap(3, 3) S
        Cluster(3)
        TemporalMap(1, 1) N
        TemporalMap(1, 1) C
        TemporalMap(1, 1) K
        SpatialMap(1, 1) Y
        SpatialMap(1, 1) R
        TemporalMap(3, 1) X
        TemporalMap(3, 3) S
        """
    )


# Table 3 (paper p.10): five evaluation dataflows.  Sizes use Sz(R)/Sz(S) and
# are resolved per layer through `instantiate_dims`.
TABLE3_TEXTS: Dict[str, str] = {
    "C-P": """
        TemporalMap(1, 1) K
        TemporalMap(Sz(R), 1) Y
        TemporalMap(Sz(S), 1) X
        TemporalMap(Sz(R), Sz(R)) R
        TemporalMap(Sz(S), Sz(S)) S
        SpatialMap(1, 1) C
    """,
    "X-P": """
        TemporalMap(1, 1) K
        TemporalMap(1, 1) C
        TemporalMap(Sz(R), Sz(R)) R
        TemporalMap(Sz(S), Sz(S)) S
        TemporalMap(Sz(R), 1) Y
        SpatialMap(Sz(S), 1) X
    """,
    "YX-P": """
        TemporalMap(1, 1) K
        SpatialMap(Sz(R), 1) Y
        TemporalMap(8+Sz(S)-1, 8) X
        TemporalMap(1, 1) C
        TemporalMap(Sz(R), Sz(R)) R
        TemporalMap(Sz(S), Sz(S)) S
        Cluster(8)
        SpatialMap(Sz(S), 1) X
    """,
    "YR-P": """
        TemporalMap(2, 2) C
        TemporalMap(2, 2) K
        SpatialMap(Sz(R), 1) Y
        TemporalMap(Sz(S), 1) X
        TemporalMap(Sz(R), Sz(R)) R
        TemporalMap(Sz(S), Sz(S)) S
        Cluster(Sz(R))
        SpatialMap(1, 1) Y
        SpatialMap(1, 1) R
    """,
    "KC-P": """
        SpatialMap(1, 1) K
        TemporalMap(64, 64) C
        TemporalMap(Sz(R), Sz(R)) R
        TemporalMap(Sz(S), Sz(S)) S
        TemporalMap(Sz(R), 1) Y
        TemporalMap(Sz(S), 1) X
        Cluster(64)
        SpatialMap(1, 1) C
    """,
}
TABLE3_ORDER = ("C-P", "X-P", "YX-P", "YR-P", "KC-P")
TABLE3_CHARACTERISTICS = {
    "C-P": "Large spatial reduction opportunities; small input/filter reuse; C parallelism; no local reuse",
    "X-P": "Large temporal reuse of filter; spatial reuse via halo; X parallelism; weight-stationary",
    "YX-P": "Large temporal reuse of filter; 2-D halo spatial reuse; 2-D X/Y parallelism; output-stationary (Shi-diannao)",
    "YR-P": "Large temporal reuse of input and filter; spatial reduction; row-stationary (Eyeriss)",
    "KC-P": "Spatial reuse of input; 64-way spatial reduction over C; C/K parallelism; weight-stationary (NVDLA)",
}


def table3_dataflows(layer=None) -> List[Tuple[str, List[Directive]]]:
    """Return the five Table 3 dataflows as directive lists.

    If `layer` is given, Sz(R)/Sz(S) are resolved against it.
    """
    out: List[Tuple[str, List[Directive]]] = []
    for name in TABLE3_ORDER:
        # parse with symbolic sizes first, then resolve Sz(...) per layer
        dirs = _parse_symbolic(TABLE3_TEXTS[name])
        if layer is not None:
            dirs = instantiate_dims(dirs, layer)
        out.append((name, dirs))
    return out


def _parse_symbolic(text: str) -> List[Directive]:
    """Parse a dataflow whose size/offset fields may contain Sz(...) / arithmetic."""
    out: List[Directive] = []
    for raw in text.splitlines():
        line = raw.split("//")[0].strip()
        if not line:
            continue
        m = _CLUSTER_RE.match(line)
        if m:
            k = _eval_int(m.group(1), None) if re.fullmatch(r"\s*\d+\s*", m.group(1)) else m.group(1).strip()
            out.append(Cluster(k=k))
            continue
        m = _DIR_RE.match(line)
        if not m:
            raise ValueError(f"cannot parse directive line: {line!r}")
        kind, size_s, off_s, dim = m.groups()
        cls = SpatialMap if kind == "SpatialMap" else TemporalMap
        out.append(cls(dim=canon_dim(dim), size=size_s.strip(), offset=off_s.strip()))
    return out
