"""Bit-accurate, structure-level Python model of the Karimi et al. 8x8 multipliers.

Every multiplier is described as a *netlist* (list of primitive ops on
bit-vectors: inexact multicolumn compressors, exact 4:2 compressors, FAs, HAs,
pass-throughs and an exact ripple-carry adder).  One description drives:
  * a bit-parallel simulator using Python big integers (all 65536 input pairs
    are evaluated simultaneously in one 65536-bit integer per wire), and
  * the structural Verilog emitter (rtl_emit.py), so the RTL and the Python
    model implement the same netlist by construction (the RTL is independently
    checked against Python golden outputs with Xcelium/VCS).

Partial-product assignment
--------------------------
The paper's stylized dot-diagram triangle has rows r0..r7; column c contains
the rows r = |c-7| .. 7 (i.e. 8-|c-7| dots).  We map dot (c, r) to the
canonical partial product "pp_c{c}_{k}" with k = r - |c-7|, where the canonical
list of column c is pp(i,j)=A_i&B_j, i ascending, i+j=c.  This is the natural
"physical row order" reading of the triangle (row r -> A index ascending in
each column).  Signal names are kept symbolic in the netlist so alternative
assignments can be explored (see scripts/assignment_study.py).

Compressor semantics (compressor_model.py):
  comp(n_b, n_a, has_cin, b_bits, a_bits, cin) -> (Sum, Carry, Cout)
    b_bits : n_b bits from the HIGHER column (weight 2^(k+1))
    a_bits : n_a bits from the LOWER  column (weight 2^k)
    Cout   : only meaningful for n_b >= 2 (weight 2^(k+2)); absent for n_b == 1
  A compressor box "with Cin tied 0" is emitted as the same box with its Cin
  input connected to 1'b0 (has_cin=True, cin="1'b0"); the "Without Cin"
  variants (Table 6) are has_cin=False.
"""

from __future__ import annotations

import numpy as np

from compressor_model import approx_comp, exact_42, ha, fa

# Box "shapes" (n_b, n_a, has_cin) per Table 6 naming (first = higher column)
SHAPE = {
    (1, 2, False): "comp_1_2_2_nocin",
    (1, 2, True): "comp_1_2_2",
    (1, 3, True): "comp_1_3_2",
    (2, 2, True): "comp_2_2_2",
    (2, 3, True): "comp_2_3_2",
    (3, 2, False): "comp_3_2_2_nocin",
    (3, 3, False): "comp_3_3_2_nocin",
    (3, 3, True): "comp_3_3_2",
}


# ----------------------------------------------------------------------------
# Netlist container
# ----------------------------------------------------------------------------

class Netlist:
    def __init__(self, name):
        self.name = name
        self.ops = []          # list of op dicts (topological order)
        self.outputs = {}      # bit index -> signal name

    def add_op(self, op):
        self.ops.append(op)
        return op


class Builder:
    """Builds a Netlist column-compressor network from high-level steps."""

    def __init__(self, name):
        self.nl = Netlist(name)
        self.pool = {}                               # (stage, col) -> list of signals
        self.used_pp = set()

    # ---- signal naming ---------------------------------------------------
    @staticmethod
    def row_sig(c, r):
        rmin = abs(c - 7)
        assert rmin <= r <= 7, (c, r)
        return f"pp_c{c}_{r - rmin}"

    def take_rows(self, c, r1, r2=None):
        """Take the PPs of column c in rows r1..r2 (inclusive; r2 may be None)."""
        if r2 is None:
            r2 = r1
        out = []
        for r in range(r1, r2 + 1):
            s = self.row_sig(c, r)
            assert s not in self.used_pp, f"PP reused: {s}"
            self.used_pp.add(s)
            out.append(s)
        return out

    # ---- stage buffers ---------------------------------------------------
    def put(self, bucket, c, *sigs):
        self.pool.setdefault((bucket, c), [])
        for s in sigs:
            if s is not None:
                self.pool[(bucket, c)].append(s)

    def take(self, bucket, c, n):
        lst = self.pool.setdefault((bucket, c), [])
        if len(lst) < n:
            raise ValueError(f"stage {bucket} col {c}: need {n}, have {len(lst)}")
        out = lst[:n]
        del lst[:n]
        return out

    def left(self, bucket, c):
        return list(self.pool.get((bucket, c), []))

    # ---- primitive emitters ---------------------------------------------
    _SUF = {"S": "sum", "Cy": "carry", "Co": "cout"}

    def _sigs(self, prefix, outs):
        return {k: f"{prefix}_{self._SUF[k]}" for k in outs}

    def comp(self, prefix, nb, na, has_cin, b_sigs, a_sigs, cin_sig=None):
        assert len(b_sigs) == nb and len(a_sigs) == na
        if has_cin:
            assert cin_sig is not None
        else:
            assert cin_sig is None
        outs = ["S", "Cy"] + (["Co"] if nb >= 2 else [])
        names = self._sigs(prefix, outs)
        self.nl.add_op({
            "type": "comp", "prefix": prefix, "nb": nb, "na": na, "has_cin": has_cin,
            "b": list(b_sigs), "a": list(a_sigs), "cin": cin_sig,
            "S": names["S"], "Cy": names["Cy"], "Co": names.get("Co"),
        })
        return names["S"], names["Cy"], names.get("Co")

    def exact42(self, prefix, x_sigs, cin_sig="1'b0"):
        assert len(x_sigs) == 4
        names = self._sigs(prefix, ["S", "Cy", "Co"])
        self.nl.add_op({
            "type": "exact42", "prefix": prefix, "x": list(x_sigs), "cin": cin_sig,
            "S": names["S"], "Cy": names["Cy"], "Co": names["Co"],
        })
        return names["S"], names["Cy"], names["Co"]

    def fa(self, prefix, x_sigs):
        """Full adder on exactly three input signals (a, b, cin)."""
        assert len(x_sigs) == 3
        names = self._sigs(prefix, ["S", "Cy"])
        self.nl.add_op({
            "type": "fa", "prefix": prefix, "x": list(x_sigs),
            "S": names["S"], "Cy": names["Cy"],
        })
        return names["S"], names["Cy"]

    def ha(self, prefix, x_sigs):
        assert len(x_sigs) == 2
        names = self._sigs(prefix, ["S", "Cy"])
        self.nl.add_op({
            "type": "ha", "prefix": prefix, "x": list(x_sigs),
            "S": names["S"], "Cy": names["Cy"],
        })
        return names["S"], names["Cy"]

    def set_output(self, bit, sig):
        self.nl.outputs[bit] = sig

    # ---- shared helpers --------------------------------------------------
    def exact_chain(self, bucket, chain, first_cin):
        """Build an exact MSB chain of 4:2 compressors ending in an FA @13.

        chain: list of tuples (col, (r_lo, r_hi), n_pp) from low to high col:
          (11, (4, 7), 4)  -> 4:2 @11 on rows 4..7 (4 PPs)
          (12, (5, 7), 3)  -> 4:2 @12 on rows 5..7 with 4th input tied 0
        The last component is always FA @13 on rows 6..7 + Cin.
        """
        cin = first_cin
        for (c, rr, npp) in chain:
            xs = self.take_rows(c, rr[0], rr[1])
            assert len(xs) == npp, (c, xs)
            if npp == 3:
                xs = xs + ["1'b0"]
            S, Cy, Co = self.exact42(f"E{c}", xs, cin)
            self.put(bucket, c, S)
            self.put(bucket, c + 1, Cy)
            cin = Co
        xs = self.take_rows(13, 6, 7) + [cin]
        S, Cy = self.fa("E13", xs)
        self.put(bucket, 13, S)
        self.put(bucket, 14, Cy)

    def rca_finish(self, bucket, cin_sig, f_low=9):
        """Exact ripple-carry adder on 2-bit columns f_low..14; sets F[f_low..15]."""
        carry = cin_sig
        for c in range(f_low, 15):
            bits = self.take(bucket, c, 2)
            S, carry = self.fa(f"R{c}", bits + [carry])
            self.set_output(c, S)
        self.set_output(15, carry)

    def finish_box_chain(self, bucket, boxes):
        """Cascade of stage-2 boxes followed by the ripple-carry adder.

        boxes: list of dicts from low pair to high pair:
          {"name","nb","na","has_cin","lo_col","cin": sig or None}
        Each box sits at pair (lo_col+1, lo_col): a-inputs are na bits of
        lo_col, b-inputs are nb bits of lo_col+1.  Sum -> F[lo_col],
        Carry -> F[lo_col+1], Cout -> Cin of next box (or ripple carry-in).
        """
        carry = None
        for bx in boxes:
            lo = bx["lo_col"]
            a = self.take(bucket, lo, bx["na"])
            b = self.take(bucket, lo + 1, bx["nb"])
            if bx["has_cin"]:
                cin = bx["cin"] if "cin" in bx else carry
            else:
                cin = None
            S, Cy, Co = self.comp(bx["name"], bx["nb"], bx["na"], bx["has_cin"],
                                  b, a, cin)
            self.set_output(lo, S)
            self.set_output(lo + 1, Cy)
            carry = Co
        self.rca_finish(bucket, carry, f_low=boxes[-1]["lo_col"] + 2)

    def finalize(self, bucket):
        """Check that all stage-2 pool bits were consumed."""
        for c in range(16):
            left = self.left(bucket, c)
            if left:
                raise ValueError(f"stage {bucket} col {c} leftovers: {left}")


# ----------------------------------------------------------------------------
# Common stage-2 blocks
# ----------------------------------------------------------------------------

def _stage2_four_boxes(b, S2):
    """Fig. 8(a)-(d): (2,1) 3,2:2, (4,3),(6,5),(8,7) 3,3:2 + RCA 9..14; F0 pass."""
    boxes = [
        {"name": "S1", "nb": 3, "na": 2, "has_cin": False, "lo_col": 1},
        {"name": "S2", "nb": 3, "na": 3, "has_cin": True, "lo_col": 3},
        {"name": "S3", "nb": 3, "na": 3, "has_cin": True, "lo_col": 5},
        {"name": "S4", "nb": 3, "na": 3, "has_cin": True, "lo_col": 7},
    ]
    b.set_output(0, b.take(S2, 0, 1)[0])
    b.finish_box_chain(S2, boxes)


def _stage2_five_boxes(b, S2):
    """Fig. 8(e)-(g): (2,1) 3,2:2, (4,3)..(10,9) 3,3:2 + RCA 11..14; F0 pass."""
    boxes = [
        {"name": "S1", "nb": 3, "na": 2, "has_cin": False, "lo_col": 1},
        {"name": "S2", "nb": 3, "na": 3, "has_cin": True, "lo_col": 3},
        {"name": "S3", "nb": 3, "na": 3, "has_cin": True, "lo_col": 5},
        {"name": "S4", "nb": 3, "na": 3, "has_cin": True, "lo_col": 7},
        {"name": "S5", "nb": 3, "na": 3, "has_cin": True, "lo_col": 9},
    ]
    b.set_output(0, b.take(S2, 0, 1)[0])
    b.finish_box_chain(S2, boxes)


def _exact3(b, bucket, col, name):
    """Exact 3-input compressor (FA, Cin=0) on the 3 bits of `col` in bucket.

    Sum is put back into the same bucket/col; returns the Carry (2^(col+1)).
    """
    bits = b.take(bucket, col, 3)
    S, Cy = b.fa(name, bits)
    b.put(bucket, col, S)
    return Cy


# ----------------------------------------------------------------------------
# Design #1 = Fig. 8(d)
# ----------------------------------------------------------------------------

def build_design1():
    b = Builder("mult_apx_d1")
    S1 = "s1"

    # ---------------- Stage 1 ---------------------------------------------
    e5s, e5c = b.ha("E5", b.take_rows(3, 6, 7))
    b.put(S1, 3, e5s)
    i7s, i7c, i7co = b.comp("I7", 3, 3, True, b.take_rows(5, 5, 7), b.take_rows(4, 5, 7), e5c)
    b.put(S1, 4, i7s); b.put(S1, 5, i7c)
    i6s, i6c, i6co = b.comp("I6", 3, 3, True, b.take_rows(7, 5, 7), b.take_rows(6, 5, 7), i7co)
    b.put(S1, 6, i6s); b.put(S1, 7, i6c)
    i5s, i5c, i5co = b.comp("I5", 3, 3, True, b.take_rows(9, 5, 7), b.take_rows(8, 5, 7), i6co)
    b.put(S1, 8, i5s); b.put(S1, 9, i5c)
    i4s, i4c, i4co = b.comp("I4", 3, 2, False, b.take_rows(6, 2, 4), b.take_rows(5, 3, 4), None)
    b.put(S1, 5, i4s); b.put(S1, 6, i4c)
    i3s, i3c, i3co = b.comp("I3", 3, 3, True, b.take_rows(8, 2, 4), b.take_rows(7, 2, 4), i4co)
    b.put(S1, 7, i3s); b.put(S1, 8, i3c)
    i2s, i2c, _ = b.comp("I2", 1, 3, True, b.take_rows(10, 3, 3), b.take_rows(9, 2, 4), i3co)
    b.put(S1, 9, i2s); b.put(S1, 10, i2c)
    i1s, i1c, _ = b.comp("I1", 1, 2, False, b.take_rows(8, 1, 1), b.take_rows(7, 0, 1), None)
    b.put(S1, 7, i1s); b.put(S1, 8, i1c)
    b.exact_chain(S1, [(10, (4, 7), 4), (11, (4, 7), 4), (12, (5, 7), 3)], i5co)
    # pass-through PPs: all unused PPs (cols 0..6 and col 14)
    for c in list(range(0, 7)) + [14]:
        rmin = abs(c - 7)
        for r in range(rmin, 8):
            s = Builder.row_sig(c, r)
            if s not in b.used_pp:
                b.used_pp.add(s)
                b.put(S1, c, s)
    assert len(b.used_pp) == 64, len(b.used_pp)
    counts = {c: len(b.left(S1, c)) for c in range(15)}
    assert counts == {0: 1, 1: 2, 2: 3, 3: 3, 4: 3, 5: 3, 6: 3, 7: 3, 8: 3,
                      9: 2, 10: 2, 11: 2, 12: 2, 13: 2, 14: 2}, counts

    # ---------------- Stage 2 ---------------------------------------------
    _stage2_four_boxes(b, S1)
    b.finalize(S1)
    return b.nl


# ----------------------------------------------------------------------------
# Design #2 = Fig. 10(f): Design #1 with 6 truncated columns (1..6)
# ----------------------------------------------------------------------------

def build_design2(i3_cin="zero"):
    b = Builder("mult_apx_d2")
    S1 = "s1"
    # Kept PPs of truncated columns 0..6 -> F0..F6 directly (row 7-c kept);
    # all other PPs of cols 1..6 (21 PPs) are removed.
    for c in range(7):
        b.set_output(c, b.take_rows(c, 7 - c)[0])
    # FA@7: exact 3-input (full adder, Cin=0) on col7 r5-7
    fa7s, fa7c = b.fa("FA7", b.take_rows(7, 5, 7))
    b.put(S1, 7, fa7s)
    # I4': 3,3:2 w/ Cin @ (9,8) r5-7, Cin = FA7.Carry
    i4s, i4c, i4co = b.comp("I4p", 3, 3, True, b.take_rows(9, 5, 7), b.take_rows(8, 5, 7), fa7c)
    b.put(S1, 8, i4s); b.put(S1, 9, i4c)
    # I3': 3,3:2 @ (8,7) r2-4; Fig. 10(f) shows no Cin arrow into it -> Cin tied 0
    if i3_cin == "zero":
        i3s, i3c, i3co = b.comp("I3p", 3, 3, False, b.take_rows(8, 2, 4), b.take_rows(7, 2, 4), None)
    elif i3_cin == "fa7c":
        i3s, i3c, i3co = b.comp("I3p", 3, 3, True, b.take_rows(8, 2, 4), b.take_rows(7, 2, 4), fa7c)
    else:
        raise ValueError(i3_cin)
    b.put(S1, 7, i3s); b.put(S1, 8, i3c)
    # I2': 1,3:2 w/ Cin @ (10,9) r2-4, Cin = I3'.Cout
    i2s, i2c, _ = b.comp("I2p", 1, 3, True, b.take_rows(10, 3, 3), b.take_rows(9, 2, 4), i3co)
    b.put(S1, 9, i2s); b.put(S1, 10, i2c)
    # I1': 1,2:2 w/o Cin @ (8,7) r0-1
    i1s, i1c, _ = b.comp("I1p", 1, 2, False, b.take_rows(8, 1, 1), b.take_rows(7, 0, 1), None)
    b.put(S1, 7, i1s); b.put(S1, 8, i1c)
    # Exact chain: 4:2@10 (Cin=I4'.Cout) -> 4:2@11 -> 4:2@12(3PP) -> FA@13
    b.exact_chain(S1, [(10, (4, 7), 4), (11, (4, 7), 4), (12, (5, 7), 3)], i4co)
    b.put(S1, 14, *b.take_rows(14, 7))
    counts = {c: len(b.left(S1, c)) for c in range(15)}
    assert counts == {7: 3, 8: 3, 9: 2, 10: 2, 11: 2, 12: 2, 13: 2, 14: 2,
                      **{c: 0 for c in range(7)}}, counts

    # Stage 2: S4' @(8,7) 3,3:2 with Cin tied 0 + RCA 9..14
    s4s, s4c, s4co = b.comp("S4p", 3, 3, False, b.take(S1, 8, 3), b.take(S1, 7, 3), None)
    b.set_output(7, s4s); b.set_output(8, s4c)
    b.rca_finish(S1, s4co, f_low=9)
    b.finalize(S1)
    return b.nl


# ----------------------------------------------------------------------------
# Fig. 8(a)-(g): precise-component chain sweep
# ----------------------------------------------------------------------------

def build_fig8(idx):
    """idx = 0..6 for Fig. 8(a)..(g) (idx=3 == Design #1)."""
    lab = "abcdefg"[idx]
    if idx == 3:
        nl = build_design1()
        nl.name = "mult_apx_f8d"
        return nl
    b = Builder(f"mult_apx_f8{lab}")
    S1 = "s1"
    PASS_LOW = [(6, 1), (5, 2), (14, 7), (4, 3), (4, 4), (3, 4), (3, 5),
                (2, 5), (2, 6), (2, 7), (1, 6), (1, 7), (0, 7)]

    if idx == 0:                      # Fig. 8(a): 1 precise component (HA@13)
        h5s, h5c = b.ha("H5", b.take_rows(5, 3, 4))
        b.put(S1, 5, h5s)
        # chain 1: (4,3) 3,2:2 -> (6,5)r5-7 -> (8,7)r5-7 -> (10,9)r5-7 -> (12,11) 2,3:2 -> Cout stage2 col13
        b43s, b43c, b43co = b.comp("I43", 3, 2, False, b.take_rows(4, 5, 7), b.take_rows(3, 6, 7), None)
        b.put(S1, 3, b43s); b.put(S1, 4, b43c)
        b65s, b65c, b65co = b.comp("I65", 3, 3, True, b.take_rows(6, 5, 7), b.take_rows(5, 5, 7), b43co)
        b.put(S1, 5, b65s); b.put(S1, 6, b65c)
        b87s, b87c, b87co = b.comp("I87", 3, 3, True, b.take_rows(8, 5, 7), b.take_rows(7, 5, 7), b65co)
        b.put(S1, 7, b87s); b.put(S1, 8, b87c)
        b109s, b109c, b109co = b.comp("I109", 3, 3, True, b.take_rows(10, 5, 7), b.take_rows(9, 5, 7), b87co)
        b.put(S1, 9, b109s); b.put(S1, 10, b109c)
        b1211s, b1211c, b1211co = b.comp("I1211", 2, 3, True, b.take_rows(12, 6, 7), b.take_rows(11, 5, 7), b109co)
        b.put(S1, 11, b1211s); b.put(S1, 12, b1211c); b.put(S1, 13, b1211co)
        # chain 2: (7,6)r2-4 <- H5.Carry ; -> (9,8)r2-4 -> (11,10)r3-4 (1,2:2)
        b76s, b76c, b76co = b.comp("I76", 3, 3, True, b.take_rows(7, 2, 4), b.take_rows(6, 2, 4), h5c)
        b.put(S1, 6, b76s); b.put(S1, 7, b76c)
        b98s, b98c, b98co = b.comp("I98", 3, 3, True, b.take_rows(9, 2, 4), b.take_rows(8, 2, 4), b76co)
        b.put(S1, 8, b98s); b.put(S1, 9, b98c)
        b1110s, b1110c, _ = b.comp("I1110", 1, 2, True, b.take_rows(11, 4, 4), b.take_rows(10, 3, 4), b98co)
        b.put(S1, 10, b1110s); b.put(S1, 11, b1110c)
        # top box (8,7) r0-1: 1,2:2 w/o Cin
        b87ts, b87tc, _ = b.comp("I87t", 1, 2, False, b.take_rows(8, 1, 1), b.take_rows(7, 0, 1), None)
        b.put(S1, 7, b87ts); b.put(S1, 8, b87tc)
        # exact: HA@13 r6,r7
        e13s, e13c = b.ha("E13", b.take_rows(13, 6, 7))
        b.put(S1, 13, e13s); b.put(S1, 14, e13c)
        for (c, r) in PASS_LOW + [(12, 5)]:
            b.put(S1, c, *b.take_rows(c, r))
        counts = {c: len(b.left(S1, c)) for c in range(15)}
        assert counts == {0: 1, 1: 2, 2: 3, 3: 3, 4: 3, 5: 3, 6: 3, 7: 3, 8: 3,
                          9: 2, 10: 2, 11: 2, 12: 2, 13: 2, 14: 2}, counts
        assert len(b.used_pp) == 64, len(b.used_pp)
        _stage2_four_boxes(b, S1)
        b.finalize(S1)
        return b.nl

    if idx == 1:                      # Fig. 8(b): 2 precise (FA@12 3PP, HA@13) + helpers HA@5, HA@3
        h5s, h5c = b.ha("H5", b.take_rows(5, 3, 4))
        b.put(S1, 5, h5s)
        h3s, h3c = b.ha("H3", b.take_rows(3, 6, 7))
        b.put(S1, 3, h3s)
        # upper chain: (7,6)r2-4 <- H5.Carry -> (9,8)r2-4 -> (11,10)r3-4 (1,2:2)
        b76s, b76c, b76co = b.comp("I76", 3, 3, True, b.take_rows(7, 2, 4), b.take_rows(6, 2, 4), h5c)
        b.put(S1, 6, b76s); b.put(S1, 7, b76c)
        b98s, b98c, b98co = b.comp("I98", 3, 3, True, b.take_rows(9, 2, 4), b.take_rows(8, 2, 4), b76co)
        b.put(S1, 8, b98s); b.put(S1, 9, b98c)
        b1110s, b1110c, _ = b.comp("I1110", 1, 2, True, b.take_rows(11, 4, 4), b.take_rows(10, 3, 4), b98co)
        b.put(S1, 10, b1110s); b.put(S1, 11, b1110c)
        # lower chain: (5,4)r5-7 <- H3.Carry -> (7,6)r5-7 -> (9,8)r5-7 -> (11,10)r5-7 -> Cout stage2 col12
        b54s, b54c, b54co = b.comp("I54", 3, 3, True, b.take_rows(5, 5, 7), b.take_rows(4, 5, 7), h3c)
        b.put(S1, 4, b54s); b.put(S1, 5, b54c)
        c76s, c76c, c76co = b.comp("I76b", 3, 3, True, b.take_rows(7, 5, 7), b.take_rows(6, 5, 7), b54co)
        b.put(S1, 6, c76s); b.put(S1, 7, c76c)
        c98s, c98c, c98co = b.comp("I98b", 3, 3, True, b.take_rows(9, 5, 7), b.take_rows(8, 5, 7), c76co)
        b.put(S1, 8, c98s); b.put(S1, 9, c98c)
        c1110s, c1110c, c1110co = b.comp("I1110b", 3, 3, True, b.take_rows(11, 5, 7), b.take_rows(10, 5, 7), c98co)
        b.put(S1, 10, c1110s); b.put(S1, 11, c1110c); b.put(S1, 12, c1110co)
        # top box (8,7) r0-1
        b87ts, b87tc, _ = b.comp("I87t", 1, 2, False, b.take_rows(8, 1, 1), b.take_rows(7, 0, 1), None)
        b.put(S1, 7, b87ts); b.put(S1, 8, b87tc)
        # exact: FA@12 (3 PPs r5-7, Cin=0); HA@13 r6,r7
        f12s, f12c = b.fa("E12", b.take_rows(12, 5, 7))
        b.put(S1, 12, f12s); b.put(S1, 13, f12c)
        e13s, e13c = b.ha("E13", b.take_rows(13, 6, 7))
        b.put(S1, 13, e13s); b.put(S1, 14, e13c)
        for (c, r) in PASS_LOW:
            b.put(S1, c, *b.take_rows(c, r))
        counts = {c: len(b.left(S1, c)) for c in range(15)}
        assert counts == {0: 1, 1: 2, 2: 3, 3: 3, 4: 3, 5: 3, 6: 3, 7: 3, 8: 3,
                          9: 2, 10: 2, 11: 2, 12: 2, 13: 2, 14: 2}, counts
        assert len(b.used_pp) == 64, len(b.used_pp)
        _stage2_four_boxes(b, S1)
        b.finalize(S1)
        return b.nl

    if idx == 2:                      # Fig. 8(c): 3 precise (4:2@11, 4:2@12(3PP), FA@13)
        i4s, i4c, i4co = b.comp("I4", 3, 2, False, b.take_rows(6, 2, 4), b.take_rows(5, 3, 4), None)
        b.put(S1, 5, i4s); b.put(S1, 6, i4c)
        i3s, i3c, i3co = b.comp("I3", 3, 3, True, b.take_rows(8, 2, 4), b.take_rows(7, 2, 4), i4co)
        b.put(S1, 7, i3s); b.put(S1, 8, i3c)
        # Fig. 8(c): 2,3:2 @ (10,9) r2-4 (b=col10 r3,r4; a=col9 r2-4), Cout -> stage2 col11
        i2s, i2c, i2co = b.comp("I2", 2, 3, True, b.take_rows(10, 3, 4), b.take_rows(9, 2, 4), i3co)
        b.put(S1, 9, i2s); b.put(S1, 10, i2c); b.put(S1, 11, i2co)
        i43s, i43c, i43co = b.comp("I43", 3, 2, False, b.take_rows(4, 5, 7), b.take_rows(3, 6, 7), None)
        b.put(S1, 3, i43s); b.put(S1, 4, i43c)
        i65s, i65c, i65co = b.comp("I65", 3, 3, True, b.take_rows(6, 5, 7), b.take_rows(5, 5, 7), i43co)
        b.put(S1, 5, i65s); b.put(S1, 6, i65c)
        i87s, i87c, i87co = b.comp("I87", 3, 3, True, b.take_rows(8, 5, 7), b.take_rows(7, 5, 7), i65co)
        b.put(S1, 7, i87s); b.put(S1, 8, i87c)
        i109s, i109c, i109co = b.comp("I109", 3, 3, True, b.take_rows(10, 5, 7), b.take_rows(9, 5, 7), i87co)
        b.put(S1, 9, i109s); b.put(S1, 10, i109c)
        t_s, t_c, _ = b.comp("I87t", 1, 2, False, b.take_rows(8, 1, 1), b.take_rows(7, 0, 1), None)
        b.put(S1, 7, t_s); b.put(S1, 8, t_c)
        b.exact_chain(S1, [(11, (4, 7), 4), (12, (5, 7), 3)], i109co)
        for (c, r) in PASS_LOW:
            b.put(S1, c, *b.take_rows(c, r))
        counts = {c: len(b.left(S1, c)) for c in range(15)}
        assert counts == {0: 1, 1: 2, 2: 3, 3: 3, 4: 3, 5: 3, 6: 3, 7: 3, 8: 3,
                          9: 2, 10: 2, 11: 2, 12: 2, 13: 2, 14: 2}, counts
        assert len(b.used_pp) == 64, len(b.used_pp)
        _stage2_four_boxes(b, S1)
        b.finalize(S1)
        return b.nl

    if idx == 4:                      # Fig. 8(e): 5 precise (4:2@9..12 + FA@13)
        i4s, i4c, i4co = b.comp("I4", 3, 2, False, b.take_rows(6, 2, 4), b.take_rows(5, 3, 4), None)
        b.put(S1, 5, i4s); b.put(S1, 6, i4c)
        i3s, i3c, i3co = b.comp("I3", 3, 3, True, b.take_rows(8, 2, 4), b.take_rows(7, 2, 4), i4co)
        b.put(S1, 7, i3s); b.put(S1, 8, i3c); b.put(S1, 9, i3co)
        i2s, i2c, _ = b.comp("I2", 1, 2, False, b.take_rows(10, 3, 3), b.take_rows(9, 2, 3), None)
        b.put(S1, 9, i2s); b.put(S1, 10, i2c)
        i43s, i43c, i43co = b.comp("I43", 3, 2, False, b.take_rows(4, 5, 7), b.take_rows(3, 6, 7), None)
        b.put(S1, 3, i43s); b.put(S1, 4, i43c)
        i65s, i65c, i65co = b.comp("I65", 3, 3, True, b.take_rows(6, 5, 7), b.take_rows(5, 5, 7), i43co)
        b.put(S1, 5, i65s); b.put(S1, 6, i65c)
        i87s, i87c, i87co = b.comp("I87", 3, 3, True, b.take_rows(8, 5, 7), b.take_rows(7, 5, 7), i65co)
        b.put(S1, 7, i87s); b.put(S1, 8, i87c)
        t_s, t_c, _ = b.comp("I87t", 1, 2, False, b.take_rows(8, 1, 1), b.take_rows(7, 0, 1), None)
        b.put(S1, 7, t_s); b.put(S1, 8, t_c)
        b.exact_chain(S1, [(9, (4, 7), 4), (10, (4, 7), 4), (11, (4, 7), 4), (12, (5, 7), 3)], i87co)
        for (c, r) in PASS_LOW:
            b.put(S1, c, *b.take_rows(c, r))
        counts = {c: len(b.left(S1, c)) for c in range(15)}
        assert counts == {0: 1, 1: 2, 2: 3, 3: 3, 4: 3, 5: 3, 6: 3, 7: 3, 8: 3,
                          9: 3, 10: 3, 11: 2, 12: 2, 13: 2, 14: 2}, counts
        assert len(b.used_pp) == 64, len(b.used_pp)
        _stage2_five_boxes(b, S1)
        b.finalize(S1)
        return b.nl

    if idx == 5:                      # Fig. 8(f): 6 precise (4:2@8..12 + FA@13) + HA@3
        h3s, h3c = b.ha("H3", b.take_rows(3, 6, 7))
        b.put(S1, 3, h3s)
        i54s, i54c, i54co = b.comp("I54", 3, 3, True, b.take_rows(5, 5, 7), b.take_rows(4, 5, 7), h3c)
        b.put(S1, 4, i54s); b.put(S1, 5, i54c)
        i76s, i76c, i76co = b.comp("I76", 3, 3, True, b.take_rows(7, 5, 7), b.take_rows(6, 5, 7), i54co)
        b.put(S1, 6, i76s); b.put(S1, 7, i76c)
        i4s, i4c, i4co = b.comp("I4", 3, 2, False, b.take_rows(6, 2, 4), b.take_rows(5, 3, 4), None)
        b.put(S1, 5, i4s); b.put(S1, 6, i4c)
        i23s, i23c, i23co = b.comp("I23", 2, 3, True, b.take_rows(8, 2, 3), b.take_rows(7, 2, 4), i4co)
        b.put(S1, 7, i23s); b.put(S1, 8, i23c)
        i2s, i2c, _ = b.comp("I2", 1, 2, True, b.take_rows(10, 3, 3), b.take_rows(9, 2, 3), i23co)
        b.put(S1, 9, i2s); b.put(S1, 10, i2c)
        t_s, t_c, _ = b.comp("I87t", 1, 2, False, b.take_rows(8, 1, 1), b.take_rows(7, 0, 1), None)
        b.put(S1, 7, t_s); b.put(S1, 8, t_c)
        b.exact_chain(S1, [(8, (4, 7), 4), (9, (4, 7), 4), (10, (4, 7), 4), (11, (4, 7), 4), (12, (5, 7), 3)], i76co)
        for (c, r) in PASS_LOW:
            b.put(S1, c, *b.take_rows(c, r))
        counts = {c: len(b.left(S1, c)) for c in range(15)}
        assert counts == {0: 1, 1: 2, 2: 3, 3: 3, 4: 3, 5: 3, 6: 3, 7: 3, 8: 3,
                          9: 3, 10: 3, 11: 2, 12: 2, 13: 2, 14: 2}, counts
        assert len(b.used_pp) == 64, len(b.used_pp)
        _stage2_five_boxes(b, S1)
        b.finalize(S1)
        return b.nl

    if idx == 6:                      # Fig. 8(g): 7 precise (4:2@7..12 + FA@13)
        i43s, i43c, i43co = b.comp("I43", 3, 2, False, b.take_rows(4, 5, 7), b.take_rows(3, 6, 7), None)
        b.put(S1, 3, i43s); b.put(S1, 4, i43c)
        i65s, i65c, i65co = b.comp("I65", 3, 3, True, b.take_rows(6, 5, 7), b.take_rows(5, 5, 7), i43co)
        b.put(S1, 5, i65s); b.put(S1, 6, i65c)
        i4s, i4c, i4co = b.comp("I4", 3, 2, False, b.take_rows(6, 2, 4), b.take_rows(5, 3, 4), None)
        b.put(S1, 5, i4s); b.put(S1, 6, i4c)
        i87s, i87c, i87co = b.comp("I87", 3, 3, True, b.take_rows(8, 1, 3), b.take_rows(7, 1, 3), i4co)
        b.put(S1, 7, i87s); b.put(S1, 8, i87c)
        i2s, i2c, _ = b.comp("I2", 1, 2, True, b.take_rows(10, 3, 3), b.take_rows(9, 2, 3), i87co)
        b.put(S1, 9, i2s); b.put(S1, 10, i2c)
        b.exact_chain(S1, [(7, (4, 7), 4), (8, (4, 7), 4), (9, (4, 7), 4), (10, (4, 7), 4),
                           (11, (4, 7), 4), (12, (5, 7), 3)], i65co)
        for (c, r) in PASS_LOW + [(7, 0)]:
            b.put(S1, c, *b.take_rows(c, r))
        counts = {c: len(b.left(S1, c)) for c in range(15)}
        assert counts == {0: 1, 1: 2, 2: 3, 3: 3, 4: 3, 5: 3, 6: 3, 7: 3, 8: 3,
                          9: 3, 10: 3, 11: 2, 12: 2, 13: 2, 14: 2}, counts
        assert len(b.used_pp) == 64, len(b.used_pp)
        _stage2_five_boxes(b, S1)
        b.finalize(S1)
        return b.nl
    raise ValueError(idx)


# ----------------------------------------------------------------------------
# Fig. 10(a)-(g): truncation sweep of Design #1
# ----------------------------------------------------------------------------

def build_fig10(k):
    """k = 1..7 truncated columns of Design #1 (Fig. 10(a)..(g)); k=6 == Design #2."""
    lab = "abcdefg"[k - 1]
    if k == 6:
        nl = build_design2()
        nl.name = "mult_apx_f10f"
        return nl
    b = Builder(f"mult_apx_f10{lab}")
    S1 = "s1"
    # kept PPs F0..Fk: one per truncated column c (row 7-c); other PPs removed
    for c in range(k + 1):
        b.set_output(c, b.take_rows(c, 7 - c)[0])

    if k in (1, 2, 3, 4, 5):
        # ---- stage-1 inexact boxes common to k=1..5 (D1-like, minus removed) ----
        if k in (1, 2):
            e5s, e5c = b.ha("E5", b.take_rows(3, 6, 7))
            b.put(S1, 3, e5s)
        if k in (1, 2, 3):
            if k < 3:
                i7s, i7c, i7co = b.comp("I7", 3, 3, True, b.take_rows(5, 5, 7), b.take_rows(4, 5, 7), e5c)
            else:
                i7s, i7c, i7co = b.comp("I7", 3, 3, False, b.take_rows(5, 5, 7), b.take_rows(4, 5, 7), None)
            b.put(S1, 4, i7s); b.put(S1, 5, i7c)
            i6s, i6c, i6co = b.comp("I6", 3, 3, True, b.take_rows(7, 5, 7), b.take_rows(6, 5, 7), i7co)
            b.put(S1, 6, i6s); b.put(S1, 7, i6c)
            i5s, i5c, i5co = b.comp("I5", 3, 3, True, b.take_rows(9, 5, 7), b.take_rows(8, 5, 7), i6co)
            b.put(S1, 8, i5s); b.put(S1, 9, i5c)
        elif k == 4:
            # exact 3-input bar @5 r5-7 (FA, Cin=0): Sum->stage2 col5, Carry->Cin I6
            x5s, x5c = b.fa("X5", b.take_rows(5, 5, 7))
            b.put(S1, 5, x5s)
            i6s, i6c, i6co = b.comp("I6", 3, 3, True, b.take_rows(7, 5, 7), b.take_rows(6, 5, 7), x5c)
            b.put(S1, 6, i6s); b.put(S1, 7, i6c)
            i5s, i5c, i5co = b.comp("I5", 3, 3, True, b.take_rows(9, 5, 7), b.take_rows(8, 5, 7), i6co)
            b.put(S1, 8, i5s); b.put(S1, 9, i5c)
        elif k == 5:
            # exact 3-input bar @6 r2-4: Sum->stage2 col6, Carry->Cin I3(8,7)r2-4
            x6s, x6c = b.fa("X6", b.take_rows(6, 2, 4))
            b.put(S1, 6, x6s)
            i6s, i6c, i6co = b.comp("I6", 3, 3, False, b.take_rows(7, 5, 7), b.take_rows(6, 5, 7), None)
            b.put(S1, 6, i6s); b.put(S1, 7, i6c)
            i5s, i5c, i5co = b.comp("I5", 3, 3, True, b.take_rows(9, 5, 7), b.take_rows(8, 5, 7), i6co)
            b.put(S1, 8, i5s); b.put(S1, 9, i5c)
        if k in (1, 2, 3, 4):
            i4s, i4c, i4co = b.comp("I4", 3, 2, False, b.take_rows(6, 2, 4), b.take_rows(5, 3, 4), None)
            b.put(S1, 5, i4s); b.put(S1, 6, i4c)
            i3s, i3c, i3co = b.comp("I3", 3, 3, True, b.take_rows(8, 2, 4), b.take_rows(7, 2, 4), i4co)
            b.put(S1, 7, i3s); b.put(S1, 8, i3c)
            i2s, i2c, _ = b.comp("I2", 1, 3, True, b.take_rows(10, 3, 3), b.take_rows(9, 2, 4), i3co)
            b.put(S1, 9, i2s); b.put(S1, 10, i2c)
            i1s, i1c, _ = b.comp("I1", 1, 2, False, b.take_rows(8, 1, 1), b.take_rows(7, 0, 1), None)
            b.put(S1, 7, i1s); b.put(S1, 8, i1c)
            b.exact_chain(S1, [(10, (4, 7), 4), (11, (4, 7), 4), (12, (5, 7), 3)], i5co)
        elif k == 5:
            i3s, i3c, i3co = b.comp("I3", 3, 3, True, b.take_rows(8, 2, 4), b.take_rows(7, 2, 4), x6c)
            b.put(S1, 7, i3s); b.put(S1, 8, i3c)
            i2s, i2c, _ = b.comp("I2", 1, 3, True, b.take_rows(10, 3, 3), b.take_rows(9, 2, 4), i3co)
            b.put(S1, 9, i2s); b.put(S1, 10, i2c)
            i1s, i1c, _ = b.comp("I1", 1, 2, False, b.take_rows(8, 1, 1), b.take_rows(7, 0, 1), None)
            b.put(S1, 7, i1s); b.put(S1, 8, i1c)
            b.exact_chain(S1, [(10, (4, 7), 4), (11, (4, 7), 4), (12, (5, 7), 3)], i5co)
        if k == 1:
            passes = [(2, 5), (2, 6), (2, 7), (3, 4), (3, 5), (4, 3), (4, 4), (5, 2), (6, 1), (14, 7)]
            exp = {0: 0, 1: 0, 2: 3, 3: 3, 4: 3, 5: 3, 6: 3, 7: 3, 8: 3, 9: 2, 10: 2, 11: 2, 12: 2, 13: 2, 14: 2}
            for (c, r) in passes:
                b.put(S1, c, *b.take_rows(c, r))
            counts = {c: len(b.left(S1, c)) for c in range(15)}
            assert counts == exp, counts
            c2 = _exact3(b, S1, 2, "X2")
            b.set_output(2, b.take(S1, 2, 1)[0])
            boxes = [
                {"name": "S2", "nb": 3, "na": 3, "has_cin": True, "lo_col": 3, "cin": c2},
                {"name": "S3", "nb": 3, "na": 3, "has_cin": True, "lo_col": 5},
                {"name": "S4", "nb": 3, "na": 3, "has_cin": True, "lo_col": 7},
            ]
            b.finish_box_chain(S1, boxes)
            b.finalize(S1)
            return b.nl
        if k == 2:
            passes = [(3, 4), (3, 5), (4, 3), (4, 4), (5, 2), (6, 1), (14, 7)]
            exp = {0: 0, 1: 0, 2: 0, 3: 3, 4: 3, 5: 3, 6: 3, 7: 3, 8: 3, 9: 2, 10: 2, 11: 2, 12: 2, 13: 2, 14: 2}
            for (c, r) in passes:
                b.put(S1, c, *b.take_rows(c, r))
            counts = {c: len(b.left(S1, c)) for c in range(15)}
            assert counts == exp, counts
            boxes = [
                {"name": "S2", "nb": 3, "na": 3, "has_cin": False, "lo_col": 3},
                {"name": "S3", "nb": 3, "na": 3, "has_cin": True, "lo_col": 5},
                {"name": "S4", "nb": 3, "na": 3, "has_cin": True, "lo_col": 7},
            ]
            b.finish_box_chain(S1, boxes)
            b.finalize(S1)
            return b.nl
        if k == 3:
            passes = [(4, 3), (4, 4), (5, 2), (6, 1), (14, 7)]
            exp = {0: 0, 1: 0, 2: 0, 3: 0, 4: 3, 5: 3, 6: 3, 7: 3, 8: 3, 9: 2, 10: 2, 11: 2, 12: 2, 13: 2, 14: 2}
            for (c, r) in passes:
                b.put(S1, c, *b.take_rows(c, r))
            counts = {c: len(b.left(S1, c)) for c in range(15)}
            assert counts == exp, counts
            c4 = _exact3(b, S1, 4, "X4")
            b.set_output(4, b.take(S1, 4, 1)[0])
            boxes = [
                {"name": "S3", "nb": 3, "na": 3, "has_cin": True, "lo_col": 5, "cin": c4},
                {"name": "S4", "nb": 3, "na": 3, "has_cin": True, "lo_col": 7},
            ]
            b.finish_box_chain(S1, boxes)
            b.finalize(S1)
            return b.nl
        if k == 4:
            passes = [(5, 2), (6, 1), (14, 7)]
            exp = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0, 5: 3, 6: 3, 7: 3, 8: 3, 9: 2, 10: 2, 11: 2, 12: 2, 13: 2, 14: 2}
            for (c, r) in passes:
                b.put(S1, c, *b.take_rows(c, r))
            counts = {c: len(b.left(S1, c)) for c in range(15)}
            assert counts == exp, counts
            boxes = [
                {"name": "S3", "nb": 3, "na": 3, "has_cin": False, "lo_col": 5},
                {"name": "S4", "nb": 3, "na": 3, "has_cin": True, "lo_col": 7},
            ]
            b.finish_box_chain(S1, boxes)
            b.finalize(S1)
            return b.nl
        if k == 5:
            passes = [(6, 1), (14, 7)]
            exp = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 3, 7: 3, 8: 3, 9: 2, 10: 2, 11: 2, 12: 2, 13: 2, 14: 2}
            for (c, r) in passes:
                b.put(S1, c, *b.take_rows(c, r))
            counts = {c: len(b.left(S1, c)) for c in range(15)}
            assert counts == exp, counts
            c6 = _exact3(b, S1, 6, "X6b")
            b.set_output(6, b.take(S1, 6, 1)[0])
            boxes = [
                {"name": "S4", "nb": 3, "na": 3, "has_cin": True, "lo_col": 7, "cin": c6},
            ]
            b.finish_box_chain(S1, boxes)
            b.finalize(S1)
            return b.nl

    if k == 7:
        # exact 3-input bar @8 r2-4: Sum->stage2 col8, Carry->Cin I2(10,9)r2-4;
        # I5 (9,8)r5-7 3,3:2 w/o Cin; no (8,7) r2-4 box, no I1
        x8s, x8c = b.fa("X8", b.take_rows(8, 2, 4))
        b.put(S1, 8, x8s)
        i2s, i2c, _ = b.comp("I2", 1, 3, True, b.take_rows(10, 3, 3), b.take_rows(9, 2, 4), x8c)
        b.put(S1, 9, i2s); b.put(S1, 10, i2c)
        i5s, i5c, i5co = b.comp("I5", 3, 3, False, b.take_rows(9, 5, 7), b.take_rows(8, 5, 7), None)
        b.put(S1, 8, i5s); b.put(S1, 9, i5c)
        b.exact_chain(S1, [(10, (4, 7), 4), (11, (4, 7), 4), (12, (5, 7), 3)], i5co)
        b.put(S1, 8, *b.take_rows(8, 1))
        b.put(S1, 14, *b.take_rows(14, 7))
        counts = {c: len(b.left(S1, c)) for c in range(15)}
        assert counts == {0: 0, 1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 3,
                          9: 2, 10: 2, 11: 2, 12: 2, 13: 2, 14: 2}, counts
        c8 = _exact3(b, S1, 8, "X8b")
        b.set_output(8, b.take(S1, 8, 1)[0])
        b.rca_finish(S1, c8, f_low=9)
        b.finalize(S1)
        return b.nl
    raise ValueError(k)


# ----------------------------------------------------------------------------
# Bit-parallel simulator (Python big integers, 65536 bits per wire)
# ----------------------------------------------------------------------------

def _pack(bits_u8):
    return int.from_bytes(np.packbits(bits_u8.astype(np.uint8), bitorder="little").tobytes(), "little")


def _unpack(x, n=65536):
    return np.unpackbits(np.frombuffer(int(x).to_bytes((n + 7) // 8, "little"), dtype=np.uint8),
                         bitorder="little")[:n]


def _maj3(x, y, z):
    return (x & y) | (x & z) | (y & z)


def build_inputs():
    """Return (a_arr, b_arr, A_bits, B_bits) for all 65536 (a,b), index = a | b<<8."""
    k = np.arange(65536, dtype=np.uint32)
    a = (k & 0xFF).astype(np.uint8)
    b = ((k >> 8) & 0xFF).astype(np.uint8)
    A_bits = [_pack((a >> i) & 1) for i in range(8)]
    B_bits = [_pack((b >> i) & 1) for i in range(8)]
    return a, b, A_bits, B_bits


def simulate(nl, A_bits=None, B_bits=None, return_all=False):
    """Evaluate a Netlist on all 65536 vector pairs; returns F_bits list[16]."""
    if A_bits is None:
        _, _, A_bits, B_bits = build_inputs()
    N = 65536
    FULL = (1 << N) - 1
    env = {}
    for c in range(15):
        k = 0
        for i in range(8):
            j = c - i
            if 0 <= j <= 7:
                env[f"pp_c{c}_{k}"] = A_bits[i] & B_bits[j]
                k += 1

    def get(sig):
        if sig is None or sig == "1'b0":
            return 0
        if sig == "1'b1":
            return FULL
        return env[sig]

    for op in nl.ops:
        t = op["type"]
        if t == "comp":
            nb, na, hc = op["nb"], op["na"], op["has_cin"]
            b = [get(s) for s in op["b"]]
            a = [get(s) for s in op["a"]]
            cin = get(op["cin"])
            if na == 3:
                s_a = a[0] ^ a[1] ^ a[2]
                c_a = _maj3(a[0], a[1], a[2])
            elif na == 2:
                s_a = a[0] ^ a[1]
                c_a = a[0] & a[1]
            elif na == 1:
                s_a = a[0]
                c_a = 0
            else:
                raise ValueError(na)
            if nb == 3:
                s_b = b[0] ^ b[1] ^ b[2]
                c_b = _maj3(b[0], b[1], b[2])
            elif nb == 2:
                s_b = b[0] ^ b[1]
                c_b = b[0] & b[1]
            elif nb == 1:
                s_b = b[0]
                c_b = 0
            else:
                raise ValueError(nb)
            if hc:
                S = s_a ^ cin
                Cy = s_b | c_a | (s_a & cin)
            else:
                S = s_a
                Cy = s_b | c_a
            Co = c_b if nb >= 2 else 0
            env[op["S"]] = S
            env[op["Cy"]] = Cy
            if op.get("Co"):
                env[op["Co"]] = Co
        elif t == "exact42":
            x = [get(s) for s in op["x"]]
            cin = get(op["cin"])
            Cout = _maj3(x[0], x[1], x[2])
            s3 = x[0] ^ x[1] ^ x[2]
            S = s3 ^ x[3] ^ cin
            Cy = _maj3(s3, x[3], cin)
            env[op["S"]] = S
            env[op["Cy"]] = Cy
            env[op["Co"]] = Cout
        elif t == "fa":
            x = [get(s) for s in op["x"]]
            S = x[0] ^ x[1] ^ x[2]
            Cy = _maj3(x[0], x[1], x[2])
            env[op["S"]] = S
            env[op["Cy"]] = Cy
        elif t == "ha":
            x = [get(s) for s in op["x"]]
            env[op["S"]] = x[0] ^ x[1]
            env[op["Cy"]] = x[0] & x[1]
        else:
            raise ValueError(t)
    F_bits = []
    for i in range(16):
        sig = nl.outputs.get(i)
        if sig is None:
            raise ValueError(f"output F{i} undriven")
        if sig == "1'b0":
            F_bits.append(0)
        elif sig == "1'b1":
            F_bits.append(FULL)
        else:
            F_bits.append(env[sig])
    if return_all:
        return F_bits, env
    return F_bits


def outputs_to_array(F_bits):
    n = 65536
    vals = np.zeros(n, dtype=np.uint32)
    for i, f in enumerate(F_bits):
        vals |= (_unpack(f, n).astype(np.uint32) << i)
    return vals


def eval_netlist(nl, exact_arr=None, a=None, b=None):
    """Evaluate netlist and return basic error metrics over all 65536 pairs."""
    if a is None:
        a, b, Ab, Bb = build_inputs()
        F = simulate(nl, Ab, Bb)
        exact = a.astype(np.int64) * b.astype(np.int64) if exact_arr is None else exact_arr
    else:
        F = simulate(nl)
        exact = a.astype(np.int64) * b.astype(np.int64) if exact_arr is None else exact_arr
    approx = outputs_to_array(F).astype(np.int64)
    ed = exact - approx
    absed = np.abs(ed)
    return {
        "MED": float(absed.mean()),
        "NED": float(absed.mean() / 65025.0),
        "ER": float((ed != 0).mean() * 100.0),
        "MaxED": int(absed.max()),
        "mean_signed_error": float(ed.mean()),
        "min_signed": int(ed.min()),
        "max_signed": int(ed.max()),
        "n_negative": int((ed < 0).sum()),
        "n_positive": int((ed > 0).sum()),
    }


if __name__ == "__main__":
    a, b, Ab, Bb = build_inputs()
    exact = a.astype(np.int64) * b.astype(np.int64)
    print("=== Golden gate candidates ===")
    for name, fn in [("D1 (Fig 8d)", build_design1), ("D2 (Fig 10f, i3cin=0)", build_design2)]:
        nl = fn()
        m = eval_netlist(nl, exact, a, b)
        print(f"{name:24s} MED={m['MED']:.3f} NED={m['NED']:.3e} ER={m['ER']:.3f}% "
              f"MaxED={m['MaxED']} signed_mean={m['mean_signed_error']:.3f} neg={m['n_negative']}")
    print("\n=== Fig. 8 precise-component sweep ===")
    for i, lab in enumerate("abcdefg"):
        nl = build_fig8(i)
        m = eval_netlist(nl, exact, a, b)
        print(f"8({lab}) n_precise={i+1}: MED={m['MED']:.3f} NED={m['NED']:.4e} ER={m['ER']:.3f}% MaxED={m['MaxED']} neg={m['n_negative']}")
    print("\n=== Fig. 10 truncation sweep ===")
    for k in range(1, 8):
        nl = build_fig10(k)
        m = eval_netlist(nl, exact, a, b)
        print(f"10({chr(ord('a')+k-1)}) k={k}: MED={m['MED']:.3f} NED={m['NED']:.4e} ER={m['ER']:.3f}% MaxED={m['MaxED']} neg={m['n_negative']}")
