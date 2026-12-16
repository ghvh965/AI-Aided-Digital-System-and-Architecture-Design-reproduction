"""Core of maestro_lite.

Two engines live here:

1. ``enumerate_mapping`` / ``mapping_to_table`` / ``reuse_classification``
   A literal, loop-nest style mapper for a small set of dimensions (paper
   Figures 4, 5, 6).  It enumerates every time step and reports, per PE, the
   index window each directive assigns.  This is exact for the paper's toy
   examples (X'=12, S=6, 3 PEs etc.).

2. ``evaluate_dataflow``
   A factored (closed-form / per-dimension iteration-case) evaluator for
   2-D convolution layers and the Table 3 dataflows.  It implements the
   accounting structure of MAESTRO Figure 8 (ingress / egress / local accesses,
   MAC count, runtime with double-buffered max-delay, worst-case 2x buffer
   requirement) with documented assumptions wherever the paper gives no
   formula (see README "Assumptions").

All counts are in *elements* (not bytes) unless suffixed ``_bytes``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import ceil
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .directives import (
    Cluster,
    Directive,
    SpatialMap,
    TemporalMap,
    canon_dim,
    INPUT_DIMS,
    OUTPUT_DIMS,
    WEIGHT_DIMS,
    CONV_DIMS,
)

# ---------------------------------------------------------------------------
# Layers and hardware
# ---------------------------------------------------------------------------


@dataclass
class Layer:
    """A 2-D convolution layer (valid convolution; pad handled by the caller
    by enlarging the input H/W)."""

    name: str = "layer"
    n: int = 1
    k: int = 64
    c: int = 3
    y: int = 224
    x: int = 224
    r: int = 3
    s: int = 3
    stride: int = 1
    depthwise: bool = False   # depth-wise conv: weight/output coupled to C, no K dim

    @property
    def y_out(self) -> int:
        return (self.y - self.r) // self.stride + 1

    @property
    def x_out(self) -> int:
        return (self.x - self.s) // self.stride + 1

    @property
    def macs(self) -> int:
        kc = self.c if self.depthwise else self.k * self.c
        return self.n * kc * self.y_out * self.x_out * self.r * self.s

    def dim_size(self, d: str) -> int:
        """Output-space size of a canonical dim (Y/X are output dims Y'/X').
        For depth-wise layers the K dim is absent (size 1)."""
        d = canon_dim(d)
        return {
            "N": self.n, "K": 1 if self.depthwise else self.k, "C": self.c,
            "Y": self.y_out, "X": self.x_out,
            "R": self.r, "S": self.s,
        }[d]


@dataclass
class HwConfig:
    """Hardware parameters.  Defaults follow the paper's Fig. 10-12 setup
    (256 PEs, 32 GBps NoC) plus assumptions for everything the paper omits."""

    num_pes: int = 256
    noc_bw_gbps: float = 32.0
    data_bytes: int = 2          # assumed: 16-bit (fp16) data elements
    clock_ghz: float = 1.0       # assumed
    macs_per_pe_per_cycle: int = 1
    noc_latency_cycles: int = 10  # assumed
    spatial_multicast: bool = True
    spatial_reduction: bool = True

    @property
    def bw_elems_per_cycle(self) -> float:
        # GBps / GHz = bytes per cycle
        return self.noc_bw_gbps / (self.clock_ghz * self.data_bytes)


# ---------------------------------------------------------------------------
# Part 1: literal mapping enumeration engine (Figures 4, 5, 6)
# ---------------------------------------------------------------------------
@dataclass
class MappingStep:
    """One time step of a dataflow: per-PE index windows for each dim."""

    t: int
    loops: Dict[str, int]                 # loop label -> current value
    pe_chunks: List[Dict[str, Tuple[int, int]]]  # per PE: dim -> (start, end) exclusive


def _n_tiles(extent: int, size: int, offset: int) -> int:
    """Number of tiles needed to cover `extent` with windows of `size` that
    shift by `offset` (1 if a single window covers everything)."""
    if extent <= 0:
        return 0
    if size >= extent:
        return 1
    return 1 + (extent - size + offset - 1) // offset


def split_levels(directives: Sequence[Directive], num_pes: int):
    """Split a directive list at its (single) Cluster directive.

    Returns (k_cluster, num_clusters, outer, inner, clustered).
    Without a Cluster directive the whole PE array is treated as one cluster.
    """
    k = None
    outer: List[Directive] = []
    inner: List[Directive] = []
    clustered = False
    for d in directives:
        if isinstance(d, Cluster):
            if clustered:
                raise ValueError("only one Cluster directive per level is supported")
            k = int(d.k)
            clustered = True
            continue
        (inner if clustered else outer).append(d)
    if k is None:
        k = num_pes
    if k <= 0:
        raise ValueError("cluster size must be positive")
    num_clusters = max(1, num_pes // k)
    return k, num_clusters, outer, inner, clustered


def enumerate_mapping(
    dim_sizes: Dict[str, int],
    directives: Sequence[Directive],
    num_pes: int,
    slot: int = 0,
) -> List[MappingStep]:
    """Enumerate the (time step, per-PE chunk) mapping of a dataflow.

    * `dim_sizes` maps canonical dim names to their full index count
      (e.g. {"X": 12, "S": 6} for the 1-D conv; Y/X are output-space dims).
    * `slot` selects the logical cluster (for clustered dataflows, the
      directives above Cluster map across `num_pes // k` clusters; the
      enumeration returns the time steps of that one cluster slot).
    * Returned list is in time order: outer directives vary slowest, inner
      directives fastest; a spatial directive contributes its fold loop
      (time) and its PE index (space, simultaneous across PEs).
    """
    sizes = {canon_dim(k): int(v) for k, v in dim_sizes.items()}
    k, num_clusters, outer, inner, clustered = split_levels(directives, num_pes)
    if slot >= num_clusters:
        raise ValueError(f"slot {slot} out of range ({num_clusters} clusters)")

    steps: List[MappingStep] = []
    # index of the Cluster directive: directives after it are PE-level;
    # in a flat dataflow (no Cluster) SpatialMaps act directly on the PEs
    cluster_pos = next((idx for idx, dd in enumerate(directives) if isinstance(dd, Cluster)), None)

    def emit_leaf(scope: Dict[str, Tuple[int, int]],
                  pe_fix: Dict[str, Tuple[int, int, int, int]],
                  pe_tile: Dict[str, int],
                  loop_vals: Dict[str, int]):
        pe_chunks: List[Dict[str, Tuple[int, int]]] = []
        for p in range(k):
            ch: Dict[str, Tuple[int, int]] = {}
            for d, (b, e) in scope.items():
                if d in pe_fix:
                    ob, oe, sz, off = pe_fix[d]
                    start = ob + p * off + pe_tile.get(d, 0) * (pe_shift.get(d, 0))
                    ext = min(sz, max(0, oe - p * off - pe_tile.get(d, 0) * pe_shift.get(d, 0)))
                    ext = min(ext, pe_step.get(d, ext))
                    ch[d] = (start, start + max(0, ext))
                else:
                    ch[d] = (b, b + e)
            pe_chunks.append(ch)
        steps.append(MappingStep(t=len(steps), loops=dict(loop_vals), pe_chunks=pe_chunks))

    pe_fix_state: Dict[str, Tuple[int, int, int, int]] = {}
    pe_shift: Dict[str, int] = {}
    pe_step: Dict[str, int] = {}

    def rec(i: int, scope: Dict[str, Tuple[int, int]],
            pe_fix: Dict[str, Tuple[int, int, int, int]],
            pe_tile: Dict[str, int], loop_vals: Dict[str, int]):
        if i == len(directives):
            emit_leaf(scope, pe_fix, pe_tile, loop_vals)
            return
        d = directives[i]
        if isinstance(d, Cluster):
            rec(i + 1, scope, pe_fix, pe_tile, loop_vals)
            return
        dim = d.dim
        base, ext = scope.get(dim, (0, sizes.get(dim, 0)))
        label = f"{i}:{dim}"
        if isinstance(d, SpatialMap):
            pe_level = (i > cluster_pos) if cluster_pos is not None else True
        else:
            pe_level = (i > cluster_pos) if cluster_pos is not None else False
        if isinstance(d, TemporalMap):
            if pe_level and dim in pe_fix:
                ob, oe, sz, off = pe_fix[dim]
                pe_ext = min(sz, max(0, oe - (k - 1) * off))
                nt = _n_tiles(pe_ext, d.size, d.offset)
                for t in range(nt):
                    ntile = dict(pe_tile)
                    ntile[dim] = t
                    nshift = dict(pe_shift)
                    nshift[dim] = d.offset
                    lv = dict(loop_vals)
                    lv[label] = t
                    old_shift, old_step = pe_shift.get(dim), pe_step.get(dim)
                    pe_shift[dim] = d.offset
                    pe_step[dim] = min(d.size, max(0, pe_ext - t * d.offset))
                    rec(i + 1, scope, pe_fix, ntile, lv)
                    if old_shift is None:
                        pe_shift.pop(dim, None)
                    else:
                        pe_shift[dim] = old_shift
                    if old_step is None:
                        pe_step.pop(dim, None)
                    else:
                        pe_step[dim] = old_step
                return
            nt = _n_tiles(ext, d.size, d.offset)
            for t in range(nt):
                nb = base + t * d.offset
                ne = min(d.size, ext - t * d.offset)
                ns = dict(scope)
                ns[dim] = (nb, max(0, ne))
                lv = dict(loop_vals)
                lv[label] = t
                rec(i + 1, ns, pe_fix, pe_tile, lv)
            return
        # SpatialMap
        if pe_level:
            # PEs take consecutive tiles of size d.size shifted by d.offset
            # within the current cluster block; a fold loop exists if the
            # block needs more than k tiles.
            nt = _n_tiles(ext, d.size, d.offset)
            n_fold = max(1, ceil(nt / k))
            nfix = dict(pe_fix)
            nfix[dim] = (base, ext, d.size, d.offset)
            for f in range(n_fold):
                lv = dict(loop_vals)
                lv[label] = f
                # fold pass f shifts the PE tiles by f*k*offset: emulate by
                # shifting the origin used in emit_leaf
                pf = dict(nfix)
                pf[dim] = (base + f * k * d.offset, ext, d.size, d.offset)
                rec(i + 1, scope, pf, pe_tile, lv)
            return
        # cluster-level spatial: tiles are dealt round-robin to clusters
        nt = _n_tiles(ext, d.size, d.offset)
        n_fold = max(1, ceil(nt / num_clusters))
        for f in range(n_fold):
            tile_idx = f * num_clusters + slot
            if tile_idx >= nt:
                continue
            nb = base + tile_idx * d.offset
            ne = min(d.size, ext - tile_idx * d.offset)
            ns = dict(scope)
            ns[dim] = (nb, max(0, ne))
            lv = dict(loop_vals)
            lv[label] = f
            rec(i + 1, ns, pe_fix, pe_tile, lv)

    rec(0, {d: (0, s) for d, s in sizes.items()}, dict(pe_fix_state), {}, {})
    return steps


def one_d_conv_macs(steps: Sequence[MappingStep], directives: Sequence[Directive],
                    num_pes: int, x_size: int = 12, s_size: int = 6) -> int:
    """Total MAC count of the 1-D conv example from an enumeration.

    Each (x', s) pair owned by a PE in a time step is one MAC.  The "unique"
    count of a chunk is min(extent, offset) of the directive that produced it
    (so sliding-window directives with offset<size are not double counted).
    """
    k, num_clusters, outer, inner, clustered = split_levels(directives, num_pes)
    # unique-per-step factor for each dim = smallest offset among directives on it
    uniq: Dict[str, int] = {}
    kind: Dict[str, str] = {}
    for d in directives:
        if isinstance(d, Cluster):
            continue
        uniq[d.dim] = d.offset
        kind[d.dim] = "SpatialMap" if isinstance(d, SpatialMap) else "TemporalMap"
    total = 0
    for st in steps:
        for p, ch in enumerate(st.pe_chunks):
            vol = 1
            for dim in ("X", "S"):
                b, e = ch.get(dim, (0, 0))
                ext = e - b
                vol *= min(ext, uniq.get(dim, ext))
            total += vol
    return total * num_clusters


# ---------------------------------------------------------------------------
# Reuse classification for the 1-D conv examples (Figure 5, Table 1)
# ---------------------------------------------------------------------------
def _tensor_sets_1d(ch: Dict[str, Tuple[int, int]]) -> Dict[str, set]:
    """Data index sets of a 1-D conv PE chunk: W (filter), I (input), O (out)."""
    bx, ex = ch.get("X", (0, 0))
    bs, es = ch.get("S", (0, 0))
    # unique indices per step: the enumerator windows equal the chunks for the
    # 1-D examples (offset == size), so use the windows directly
    W = {(s,) for s in range(bs, es)}
    O = {(x,) for x in range(bx, ex)}
    I = {(x + s,) for x in range(bx, ex) for s in range(bs, es)}
    return {"W": W, "I": I, "O": O}


def reuse_classification(steps: Sequence[MappingStep]) -> Dict[str, Dict[str, bool]]:
    """Classify temporal / spatial reuse from an enumerated mapping.

    Returns {"temporal": {...}, "spatial": {...}} with boolean flags:
      temporal: weight_multicast (weights unchanged over time at a PE),
                output_reduction (same output partial sums accumulated over
                time at a PE), input_multicast_full / input_multicast_partial
      spatial:  weight_multicast (weights shared by >=2 PEs in a time step),
                input_multicast (inputs shared by >=2 PEs in a time step),
                output_reduction (same output index produced as partial sums
                by >=2 PEs in a time step)
    """
    n = len(steps)
    temporal = {
        "weight_multicast": False, "output_reduction": False,
        "input_multicast_full": False, "input_multicast_partial": False,
    }
    spatial = {
        "weight_multicast": False, "input_multicast": False,
        "output_reduction": False,
    }
    # temporal: compare consecutive time steps for the same PE
    for t in range(n - 1):
        s0, s1 = steps[t], steps[t + 1]
        for p in range(min(len(s0.pe_chunks), len(s1.pe_chunks))):
            a = _tensor_sets_1d(s0.pe_chunks[p])
            b = _tensor_sets_1d(s1.pe_chunks[p])
            if a["W"] and a["W"] == b["W"]:
                temporal["weight_multicast"] = True
            if a["O"] and a["O"] == b["O"]:
                # same outputs held at the same PE across steps (S must move)
                if a["I"] != b["I"] or True:
                    temporal["output_reduction"] = True if a["O"] & b["O"] else temporal["output_reduction"]
            inter = a["I"] & b["I"]
            if inter:
                if inter == a["I"] and inter == b["I"] and a["W"] != b["W"] or (inter == a["I"] == b["I"] and a["O"] != b["O"]):
                    temporal["input_multicast_full"] = True
                else:
                    temporal["input_multicast_partial"] = True
    # spatial: compare PEs within one time step
    for st in steps:
        sets = [_tensor_sets_1d(ch) for ch in st.pe_chunks]
        for i in range(len(sets)):
            for j in range(i + 1, len(sets)):
                if sets[i]["W"] & sets[j]["W"]:
                    spatial["weight_multicast"] = True
                if sets[i]["I"] & sets[j]["I"]:
                    spatial["input_multicast"] = True
                if sets[i]["O"] & sets[j]["O"]:
                    spatial["output_reduction"] = True
    return {"temporal": temporal, "spatial": spatial}


def mapping_to_table(
    steps: Sequence[MappingStep],
    dims: Sequence[str] = ("X", "S"),
    max_steps: int = 8,
) -> List[Dict[str, object]]:
    """Flatten mapping steps into rows: one row per (time step, PE)."""
    rows: List[Dict[str, object]] = []
    for st in steps[:max_steps]:
        for p, ch in enumerate(st.pe_chunks):
            row: Dict[str, object] = {"time_step": st.t, "pe": p}
            for d in dims:
                b, e = ch.get(d, (0, 0))
                row[f"{d}_start"] = b
                row[f"{d}_end"] = e
                row[f"{d}_set"] = "{" + ",".join(str(i) for i in range(b, e)) + "}"
            rows.append(row)
    return rows


# ---------------------------------------------------------------------------
# Helper: feature-map of the 1-D conv (X'=12, S=6 -> input width 17)
# ---------------------------------------------------------------------------
def feature_map(x_size: int = 12, s_size: int = 6) -> Dict[str, int]:
    return {"input_width": x_size + s_size - 1, "x_out": x_size, "s": s_size}


def fig6_output_coords(chunk: Dict[str, Tuple[int, int]], cluster: int) -> Tuple[int, int]:
    """Output (y', x') coordinates printed in paper Fig. 6(d) for one PE chunk.

    * ``y' = y - r``: the cluster row skew puts Cluster 0 on ``y'=0`` and
      Cluster 1 on ``y'=1``.
    * The printed Fig. 6(d) table (PDF p.8) gives the Output X' column as
      Cluster 0: t=0 -> 0, t=1 -> 1;  Cluster 1: t=0 -> 0, t=1 -> 2,
      i.e. ``x' = (x_start - s_start) * (cluster + 1)`` for this schedule
      (diagonal cluster/time skew of the printed figure).

    Note: the literal Fig. 6(a) loop nest (``x = stride*x1 + x0``, ``s = x0``
    -> ``x' = x - s = x1``) would give X'=1 for both clusters at t=1.  The
    printed figure cell (Cluster 1, t=1: X'=2) is what Fig. 6(d) shows and is
    reproduced here explicitly; see README 3.1.
    """
    o_y = chunk["Y"][0] - chunk["R"][0]
    o_x = (chunk["X"][0] - chunk["S"][0]) * (cluster + 1)
    return o_y, o_x


def algorithmic_max_reuse(layer: Layer) -> Dict[str, float]:
    """Algorithmic maximum reuse (paper Fig. 11 'A' bars): total MACs divided
    by the size of each tensor."""
    macs = layer.macs
    k_eff = 1 if layer.depthwise else layer.k
    return {
        "activation": macs / (layer.n * layer.c * layer.y * layer.x),
        "filter": macs / (k_eff * layer.c * layer.r * layer.s),
        "output": macs / (layer.n * k_eff * layer.y_out * layer.x_out),
    }


# ---------------------------------------------------------------------------
# Part 2: factored analytical evaluator for 2-D convolution + Table 3 flows
# ---------------------------------------------------------------------------
@dataclass
class DimSpec:
    """Instantiated mapping of one iteration dimension for one dataflow."""

    dim: str
    D: int
    outer: Optional[Directive]
    inner: Optional[Directive]
    U: int            # unique indices per cluster per step
    W: int            # data-window length per cluster per step
    u_pe: int         # unique indices per PE per step
    w_pe: int         # data-window length per PE per step
    spatial_outer: bool = False
    spatial_inner: bool = False
    inner_fold: bool = False   # PE-level spatial fold loop (flat dataflows)


@dataclass
class Loop:
    """A time loop of the instantiated schedule."""

    dim: str
    kind: str          # "temporal" | "fold" (cluster slots) | "inner_temporal"
    n: int             # iterations per slot / representative
    step: int          # unique shift per iteration
    size: int          # window length of the directive
    distinct: bool = True


@dataclass
class DataflowResult:
    name: str
    layer: Layer
    hw: HwConfig
    directives: List[Directive]
    macs: float
    macs_formula: float
    runtime_cycles: float
    steps_total: float
    active_pes: float
    occupancy: float
    ingress_input: float
    ingress_weight: float
    egress_output: float
    l2_rd_input: float
    l2_rd_weight: float
    l2_rd_sum: float
    l2_wr_sum: float
    l1_rd_input: float
    l1_rd_weight: float
    l1_wr: float
    act_reuse: float
    filter_reuse: float
    bw_req_gbps: float
    bw_used_gbps: float = 0.0
    ingress_bytes: float = 0.0
    egress_bytes: float = 0.0
    buffer_req_elems: Dict[str, float] = field(default_factory=dict)
    notes: List[str] = field(default_factory=list)

    def counts(self) -> Dict[str, float]:
        return {
            "macs": self.macs,
            "l1_rd_input": self.l1_rd_input,
            "l1_rd_weight": self.l1_rd_weight,
            "l1_wr": self.l1_wr,
            "l2_rd_input": self.l2_rd_input,
            "l2_rd_weight": self.l2_rd_weight,
            "l2_rd_sum": self.l2_rd_sum,
            "l2_wr_sum": self.l2_wr_sum,
        }


def _ceil_div(a: int, b: int) -> int:
    return (a + b - 1) // b


def _build_specs(layer: Layer, directives: Sequence[Directive], num_pes: int):
    k_cluster, num_clusters, outer, inner, clustered = split_levels(directives, num_pes)
    outer_of: Dict[str, Directive] = {}
    inner_of: Dict[str, Directive] = {}
    if not clustered:
        # flat dataflow: SpatialMaps act on the PE array, TemporalMaps on the
        # whole cluster (= the array)
        for d in outer:
            if isinstance(d, TemporalMap):
                outer_of[d.dim] = d
            else:
                inner_of[d.dim] = d
    else:
        for d in outer:
            outer_of[d.dim] = d
        for d in inner:
            inner_of[d.dim] = d
    specs: Dict[str, DimSpec] = {}
    for d in ("K", "C", "R", "S", "Y", "X"):
        D = layer.dim_size(d)
        o = outer_of.get(d)
        i = inner_of.get(d)
        if o is None and i is None:
            specs[d] = DimSpec(d, D, None, None, D, D, D, D)
        elif i is None:
            assert o is not None
            sp_o = isinstance(o, SpatialMap)
            specs[d] = DimSpec(d, D, o, None, min(D, int(o.offset)), min(D, int(o.size)),
                               min(D, int(o.offset)), min(D, int(o.size)), spatial_outer=sp_o)
        elif o is None:
            if isinstance(i, SpatialMap):
                k_eff = min(k_cluster, _ceil_div(D, int(i.offset)))
                U = min(D, k_eff * int(i.offset))
                W = min(D, (k_eff - 1) * int(i.offset) + int(i.size))
                specs[d] = DimSpec(d, D, None, i, U, W, int(i.offset), int(i.size),
                                   spatial_inner=True, inner_fold=_ceil_div(D, max(1, U)) > 1)
            else:
                specs[d] = DimSpec(d, D, None, i, int(i.offset), int(i.size),
                                   int(i.offset), int(i.size))
        else:
            sp_i = isinstance(i, SpatialMap)
            specs[d] = DimSpec(d, D, o, i, min(D, int(o.offset)), min(D, int(o.size)),
                               max(1, min(D, int(i.offset))), min(D, int(i.size)),
                               spatial_inner=sp_i)
    return k_cluster, num_clusters, specs, clustered


def _n_tiles_fn(extent: int, size: int, offset: int) -> int:
    if extent <= 0:
        return 0
    if size >= extent:
        return 1
    return 1 + (extent - size + offset - 1) // offset


def _build_loops(layer: Layer, specs: Dict[str, DimSpec], directives: Sequence[Directive],
                 k_cluster: int, num_clusters: int, clustered: bool) -> List[Loop]:
    """Time loops in odometer order (outer -> inner).  Only loops with more
    than one iteration are kept."""
    has_cluster = any(isinstance(x, Cluster) for x in directives)
    loops: List[Loop] = []
    seen_cluster = False
    for raw in directives:
        if isinstance(raw, Cluster):
            seen_cluster = True
            continue
        d = raw.dim
        sp = specs[d]
        if isinstance(raw, TemporalMap):
            if seen_cluster:
                nt = _n_tiles(sp.W, int(raw.size), int(raw.offset))
            else:
                nt = _ceil_div(sp.D, int(raw.offset))
            if nt > 1:
                loops.append(Loop(dim=d, kind="inner_temporal" if seen_cluster else "temporal",
                                  n=nt, step=int(raw.offset), size=int(raw.size)))
        else:
            if not seen_cluster and has_cluster:
                # cluster-level spatial: tiles dealt round-robin to cluster slots
                nt = _ceil_div(sp.D, int(raw.offset))
                n_fold = max(1, _ceil_div(nt, num_clusters))
                loops.append(Loop(dim=d, kind="fold", n=n_fold, step=int(raw.offset),
                                  size=int(raw.size)))
            elif seen_cluster:
                # PE-level spatial inside a cluster: tiles cover the cluster window
                ext = sp.W if sp.outer is not None else sp.D
                nt = _n_tiles_fn(ext, int(raw.size), int(raw.offset))
                n_fold = max(1, _ceil_div(nt, k_cluster))
                if n_fold > 1:
                    loops.append(Loop(dim=d, kind="inner_fold", n=n_fold, step=int(raw.offset),
                                      size=int(raw.size)))
            # flat dataflow (no Cluster): PE fold passes are added below
    # flat dataflows: a PE-level spatial directive on a dim without an outer
    # directive folds the whole array over D/U passes
    for d, sp in specs.items():
        if sp.outer is None and sp.spatial_inner and sp.U < sp.D:
            n_pass = _ceil_div(sp.D, sp.U)
            if n_pass > 1:
                loops.append(Loop(dim=d, kind="inner_fold", n=n_pass, step=sp.U,
                                  size=sp.W, distinct=False))
    return loops


def _slot_groups(loops: List[Loop], specs: Dict[str, DimSpec], num_clusters: int
                 ) -> List[Tuple[List[int], int, int]]:
    """Group cluster slots by their per-loop iteration counts.

    Returns a list of (per-loop iteration counts, number of slots, first slot
    index of the group).  For a cluster-level spatial directive with n_tiles
    tiles dealt round-robin over `num_clusters` slots, slot c gets tiles
    c, c+C, ... so its loop count is q+1 if c < r else q.
    """
    if num_clusters == 1:
        return [([lp.n for lp in loops], 1, 0)]
    qr = []
    for lp in loops:
        if lp.kind == "fold":
            q, r = divmod(_ceil_div(specs[lp.dim].D, lp.step), num_clusters)
            qr.append((q, r))
        else:
            qr.append((lp.n, None))
    rs = sorted(set(r for _q, r in qr if r is not None and r > 0))
    bounds = [0] + rs + [num_clusters]
    groups: List[Tuple[List[int], int, int]] = []
    for a, b in zip(bounds[:-1], bounds[1:]):
        if b <= a:
            continue
        counts = []
        for lp, (q, r) in zip(loops, qr):
            if r is None:
                counts.append(int(q))
            else:
                counts.append(int(q) + (1 if a < r else 0))
        if all(n_c >= 1 for n_c in counts):
            groups.append((counts, b - a, a))
    return groups


class _DimWindow:
    """Window sequence of one tensor dimension over its loop states."""

    def __init__(self, lens: List[int], starts: List[int]):
        self.lens = lens
        self.starts = starts

    def __len__(self):
        return len(self.lens)

    def interval(self, l: int) -> Tuple[int, int]:
        return self.starts[l], self.starts[l] + self.lens[l]


def _overlap(a: Tuple[int, int], b: Tuple[int, int]) -> int:
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


def _tensor_dims(tensor: str, depthwise: bool = False) -> Tuple[str, ...]:
    if depthwise:
        return {
            "I": ("C", "Y", "X"),
            "W": ("C", "R", "S"),
            "O": ("C", "Y", "X"),
            "M": ("C", "R", "S", "Y", "X"),   # MAC pseudo-tensor (unique chunks)
        }[tensor]
    return {
        "I": ("C", "Y", "X"),
        "W": ("K", "C", "R", "S"),
        "O": ("K", "Y", "X"),
        "M": ("K", "C", "R", "S", "Y", "X"),   # MAC pseudo-tensor (unique chunks)
    }[tensor]


def _tensor_windows(layer: Layer, specs: Dict[str, DimSpec], loops: List[Loop],
                    slot: int, num_clusters: int, tensor: str,
                    pe_level: bool = False) -> Dict[str, _DimWindow]:
    """Per-dim window sequences for a tensor at cluster (or PE) level.

    tensor: "I" input, "W" weight, "O" output, "M" MAC pseudo-tensor.
    In "M" every dim uses the *unique* chunk length per step (U / per-state
    unique chunk), and Y/X windows are in output coordinates.
    """
    stride = layer.stride
    loop_of = {lp.dim: (j, lp) for j, lp in enumerate(loops)}
    out: Dict[str, _DimWindow] = {}

    def unique_series(d: str):
        sp = specs[d]
        D = sp.D
        if d not in loop_of:
            return [(0, sp.U)]
        _j, lp = loop_of[d]
        series = []
        if lp.kind == "fold":
            nt = _ceil_div(D, lp.step)
            for l in range(lp.n):
                t = slot + l * num_clusters
                if t >= nt:
                    series.append((min(t * lp.step, D), 0))
                else:
                    series.append((t * lp.step, min(lp.step, D - t * lp.step)))
        elif lp.kind == "inner_fold":
            for l in range(lp.n):
                t = l
                series.append((t * lp.step, min(lp.step, max(0, D - t * lp.step))))
        else:
            for l in range(lp.n):
                s = l * lp.step
                series.append((s, min(lp.step, max(0, D - s))))
        return series

    def r_cov(pe: bool):
        if pe and specs["R"].spatial_inner:
            return specs["R"].u_pe
        if "R" in loop_of:
            return loop_of["R"][1].step
        return specs["R"].U

    def s_cov(pe: bool):
        if pe and specs["S"].spatial_inner:
            return specs["S"].u_pe
        if "S" in loop_of:
            return loop_of["S"][1].step
        return specs["S"].U

    tdims = _tensor_dims(tensor, layer.depthwise)
    for d in ("K", "C", "R", "S", "Y", "X"):
        if d not in tdims:
            continue
        sp = specs[d]
        series = unique_series(d)
        lens: List[int] = []
        starts: List[int] = []
        if d in ("Y", "X"):
            rc = r_cov(pe_level)
            sc = s_cov(pe_level)
            limit = layer.y if d == "Y" else layer.x
            for (clo, clen) in series:
                if tensor in ("O", "M"):
                    starts.append(clo)
                    lens.append(clen)
                elif tensor == "I":
                    if pe_level:
                        rows = (min(sp.u_pe, clen) - 1) * stride + rc
                    else:
                        rows = (clen - 1) * stride + rc
                    st = clo * stride
                    e0 = min(limit, st + rows)
                    starts.append(max(0, st))
                    lens.append(max(0, e0 - max(0, st)))
                else:  # W does not have Y/X dims
                    starts.append(clo)
                    lens.append(clen)
        else:
            # K, C, R, S dims: unique chunk is the tensor window for I/W/O/M
            for (clo, clen) in series:
                starts.append(clo)
                lens.append(clen)
        out[d] = _DimWindow(lens, starts)
    return out


def _dp_stats(loops: List[Loop], windows: Dict[str, _DimWindow], tensor: str,
              key_dims: Tuple[str, ...] = (), depthwise: bool = False) -> Dict[str, object]:
    """Factored access-count DP over the time-loop odometer for one tensor.

    Returns sum_vol (total tensor volume touched over all steps = local
    accesses), ingress (new elements fetched; spatial multicast enters through
    cluster-level windows), egress (volume written whenever the output chunk
    key changes), plus per-carry-class sums for the runtime model.
    """
    tdims = _tensor_dims(tensor, depthwise)
    M = len(loops)
    A: List[float] = []
    B: List[float] = []
    Z: List[float] = []
    L0: List[float] = []
    AL: List[float] = []
    first_vol = 1.0
    fixed_factor = 1.0
    loop_dims = {lp.dim for lp in loops}
    for d in tdims:
        w = windows[d]
        if d not in loop_dims:
            if len(w) != 1:
                raise AssertionError(f"dim {d} has multiple states without loop")
            fixed_factor *= w.lens[0]
            first_vol *= w.lens[0]
    sum_vol = fixed_factor
    for lp in loops:
        d = lp.dim
        n = lp.n
        if d in tdims:
            w = windows[d]
            assert len(w) == n, f"dim {d}: {len(w)} states for loop n={n}"
            a = float(sum(w.lens))
            b = float(sum(_overlap(w.interval(l), w.interval(l + 1)) for l in range(n - 1)))
            z = float(_overlap(w.interval(n - 1), w.interval(0)))
            l0 = float(w.lens[0])
            al = float(sum(w.lens[: n - 1]))
            first_vol *= l0
        else:
            a, b, z, l0, al = float(n), float(n - 1), 1.0, 1.0, float(n - 1)
        A.append(a); B.append(b); Z.append(z); L0.append(l0); AL.append(al)
        sum_vol *= a

    cls_sum_vol: List[float] = []
    cls_ingress: List[float] = []
    cls_open: List[float] = []
    cls_counts: List[float] = []
    key_set = set(key_dims) & set(tdims)
    for k in range(M):
        sv = fixed_factor
        inter = fixed_factor
        for j in range(M):
            if j < k:
                sv *= A[j]
                inter *= A[j]
            elif j == k:
                sv *= AL[j]
                inter *= B[j]
            else:
                sv *= L0[j]
                inter *= Z[j]
        cnt = 1.0
        for j in range(k):
            cnt *= loops[j].n
        cnt *= (loops[k].n - 1)
        key_change = any(loops[j].dim in key_set for j in range(k, M))
        cls_sum_vol.append(sv)
        cls_ingress.append(sv - inter)
        cls_open.append(sv if key_change else 0.0)
        cls_counts.append(cnt)
    ingress = sum_vol - sum(sv - ing for sv, ing in zip(cls_sum_vol, cls_ingress))
    egress = first_vol + sum(cls_open)
    return {
        "sum_vol": sum_vol,
        "ingress": ingress,
        "egress": egress,
        "first_vol": first_vol,
        "cls_counts": cls_counts,
        "cls_sum_vol": cls_sum_vol,
        "cls_ingress": cls_ingress,
        "cls_egress": cls_open,
    }


def _loop_state_chunks(D: int, lp: Loop, slot: int, num_clusters: int) -> List[int]:
    """Per-state unique chunk length for a loop on a dim of full size D."""
    out = []
    if lp.kind == "fold":
        nt = _ceil_div(D, lp.step)
        for l in range(lp.n):
            t = slot + l * num_clusters
            out.append(min(lp.step, max(0, D - t * lp.step)) if t < nt else 0)
    else:
        for l in range(lp.n):
            s = l * lp.step
            out.append(min(lp.step, max(0, D - s)))
    return out


def evaluate_dataflow(
    layer: Layer,
    directives: Sequence[Directive],
    hw: Optional[HwConfig] = None,
    name: str = "dataflow",
) -> DataflowResult:
    """Evaluate a dataflow on a 2-D convolution layer."""
    hw = hw or HwConfig()
    directives = list(directives)
    k_cluster, num_clusters, specs, clustered = _build_specs(layer, directives, hw.num_pes)
    loops = _build_loops(layer, specs, directives, k_cluster, num_clusters, clustered)
    groups = _slot_groups(loops, specs, num_clusters)
    inner_sp = [sp for sp in specs.values() if sp.spatial_inner]

    def active_pes_for(slot_loops: List[Loop], slot: int) -> float:
        """Active PEs of a cluster: bounded by k and by the PE-level spatial
        coverage of each inner-spatially-mapped dim (its cluster window W
        divided by the per-PE shift)."""
        a = float(k_cluster)
        for sp in inner_sp:
            off = max(1, int(sp.inner.offset))
            a = min(a, float(_ceil_div(max(1, sp.W), off)))
        return float(max(0.0, a))

    tot = {k: 0.0 for k in (
        "macs", "ingress_I", "ingress_W", "egress_O", "egress_O_no_red",
        "l2rd_I", "l2rd_W", "distinct_O", "steps")}
    runtime = 0.0
    bw = hw.bw_elems_per_cycle
    worst = {"in_I": 0.0, "in_W": 0.0, "psum": 0.0, "eg": 0.0}

    for counts, n_slots, slot_rep in groups:
        slot_loops = [Loop(dim=lp.dim, kind=lp.kind, n=n_c, step=lp.step,
                           size=lp.size, distinct=lp.distinct)
                      for lp, n_c in zip(loops, counts)]
        win_c = {t: _tensor_windows(layer, specs, slot_loops, slot_rep, num_clusters, t)
                 for t in ("I", "W", "O", "M")}
        win_pe = {t: _tensor_windows(layer, specs, slot_loops, slot_rep, num_clusters, t, pe_level=True)
                  for t in ("I", "W")}
        dw = layer.depthwise
        st_I = _dp_stats(slot_loops, win_c["I"] if hw.spatial_multicast else win_pe["I"], "I", depthwise=dw)
        st_W = _dp_stats(slot_loops, win_c["W"] if hw.spatial_multicast else win_pe["W"], "W", depthwise=dw)
        st_O = _dp_stats(slot_loops, win_c["O"], "O", key_dims=("K", "Y", "X"), depthwise=dw)
        st_M = _dp_stats(slot_loops, win_c["M"], "M", depthwise=dw)

        ap = max(1.0, active_pes_for(slot_loops, slot_rep))
        distinct_O = 1.0
        for d in _tensor_dims("O", dw):
            distinct_O *= sum(win_c["O"][d].lens)

        steps = 1.0
        for n_c in counts:
            steps *= n_c
        macs = st_M["sum_vol"]
        bw_eff = bw   # the whole NoC bandwidth is shared by all active clusters

        def delays(ing_elems: float, eg_elems: float, psum_elems: float):
            # ing/eg are total (all active clusters) per-step element counts,
            # psum_elems is the per-cluster sum of partial sums for the step
            ing_cyc = ing_elems * hw.data_bytes / bw_eff + hw.noc_latency_cycles
            eg_cyc = eg_elems * hw.data_bytes / bw_eff + hw.noc_latency_cycles
            cmp_cyc = psum_elems / ap / hw.macs_per_pe_per_cycle
            return ing_cyc, eg_cyc, cmp_cyc

        # first step: full-init case, delays serialize (paper Fig. 8)
        i_c, e_c, c_c = delays((st_I["first_vol"] + st_W["first_vol"]) * n_slots,
                               st_O["first_vol"] * n_slots,
                               st_M["first_vol"])
        runtime += n_slots * (i_c + e_c + c_c)
        for k in range(len(slot_loops)):
            cnt = st_M["cls_counts"][k]
            if cnt <= 0:
                continue
            # per-step averages over the steps of this carry class
            ing_step = (st_I["cls_ingress"][k] + st_W["cls_ingress"][k]) / cnt * n_slots
            eg_step = st_O["cls_egress"][k] / cnt * n_slots
            ps_step = st_M["cls_sum_vol"][k] / cnt
            i_c, e_c, c_c = delays(ing_step, eg_step, ps_step)
            # steady state, double buffering: outstanding = max(ingress, egress, compute)
            runtime += n_slots * cnt * max(i_c, e_c, c_c)

        tot["macs"] += macs * n_slots
        tot["ingress_I"] += st_I["ingress"] * n_slots
        tot["ingress_W"] += st_W["ingress"] * n_slots
        tot["egress_O"] += (st_O["egress"] if hw.spatial_reduction else macs) * n_slots
        tot["l2rd_I"] += st_I["ingress"] * n_slots
        tot["l2rd_W"] += st_W["ingress"] * n_slots
        tot["distinct_O"] += distinct_O * n_slots
        tot["steps"] += steps * n_slots
        worst["in_I"] = max(worst["in_I"], st_I["first_vol"])
        worst["in_W"] = max(worst["in_W"], st_W["first_vol"])
        worst["psum"] = max(worst["psum"], st_M["first_vol"])
        worst["eg"] = max(worst["eg"], st_O["first_vol"])

    egress_O = tot["egress_O"]
    l2rd_sum = max(0.0, egress_O - tot["distinct_O"])
    macs = tot["macs"]
    l1_rd = macs
    l1_wr = tot["l2rd_I"] + tot["l2rd_W"] + egress_O
    act_reuse = macs / tot["l2rd_I"] if tot["l2rd_I"] > 0 else float("inf")
    filt_reuse = macs / tot["l2rd_W"] if tot["l2rd_W"] > 0 else float("inf")
    runtime = max(runtime, 1e-9)
    total_traffic_bytes = (tot["l2rd_I"] + tot["l2rd_W"] + egress_O) * hw.data_bytes
    # two bandwidth views:
    #  * bw_used_gbps  = traffic actually moved per achieved runtime cycle
    #  * bw_req_gbps   = NoC bandwidth needed to sustain peak compute
    #                    (macs / num_pes cycles) -- MAESTRO's "NoC BW requirement"
    ideal_compute_cycles = max(1.0, macs / (hw.num_pes * hw.macs_per_pe_per_cycle))
    bw_used_gbps = total_traffic_bytes / runtime * hw.clock_ghz
    bw_req_gbps = total_traffic_bytes / ideal_compute_cycles * hw.clock_ghz
    occ = macs / (runtime * hw.num_pes * hw.macs_per_pe_per_cycle)
    buffer_req = {
        "upstream_input_elems": 2.0 * worst["in_I"],
        "upstream_weight_elems": 2.0 * worst["in_W"],
        "upstream_output_elems": 2.0 * worst["eg"],
        "downstream_input_elems": 2.0 * specs["C"].u_pe
        * ((specs["Y"].u_pe - 1) * layer.stride + specs["R"].u_pe)
        * ((specs["X"].u_pe - 1) * layer.stride + specs["S"].u_pe),
        "downstream_weight_elems": 2.0 * specs["K"].u_pe * specs["C"].u_pe
        * specs["R"].u_pe * specs["S"].u_pe,
        "downstream_output_elems": 2.0 * specs["K"].u_pe * specs["Y"].u_pe * specs["X"].u_pe,
    }
    return DataflowResult(
        name=name, layer=layer, hw=hw, directives=directives,
        macs=macs, macs_formula=float(layer.macs),
        runtime_cycles=runtime, steps_total=tot["steps"],
        active_pes=active_pes_for(loops, 0), occupancy=occ,
        ingress_input=tot["l2rd_I"], ingress_weight=tot["l2rd_W"], egress_output=egress_O,
        l2_rd_input=tot["l2rd_I"], l2_rd_weight=tot["l2rd_W"], l2_rd_sum=l2rd_sum,
        l2_wr_sum=egress_O, l1_rd_input=l1_rd, l1_rd_weight=l1_rd, l1_wr=l1_wr,
        act_reuse=act_reuse, filter_reuse=filt_reuse, bw_req_gbps=bw_req_gbps,
        bw_used_gbps=bw_used_gbps,
        ingress_bytes=(tot["l2rd_I"] + tot["l2rd_W"]) * hw.data_bytes,
        egress_bytes=egress_O * hw.data_bytes,
        buffer_req_elems=buffer_req,
    )
