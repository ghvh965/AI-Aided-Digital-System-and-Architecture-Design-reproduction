"""Golden-gate debug / PP-assignment sensitivity study.

The paper's dot diagrams fix, for every compressor box, how many dots come
from each column and which stylized triangle rows they occupy, but they do NOT
fix which physical partial product A_i & B_j is placed on which triangle dot.
The digest assumed this assignment does not matter; this study shows it DOES
for MED (ER is far more stable).

Experiments (all exhaustive over 65536 input pairs):
 A. Used assignment (row-order: triangle row r of column c -> k = r - |c-7|,
    i.e. A index ascending = standard array column order).
 B. Uniform per-column reversal (equivalent to A<->B transpose): same metrics.
 C. All 2^13 per-column orientation masks (columns 1..13 with >=2 PPs).
 D. All 10 Cin-cascade link toggles of Design #1 (1024 configs).
 E. Stage-2 cascade off (all stage-2 Cins tied 0).
 F. Random PP permutations (60 seeded samples) for D1 and D2 jointly.
 G. All 140 single PP swaps around row-order, plus the complete two-swap
    neighbourhood: every ordered product s2 o s1 of two distinct single swaps
    (s1 != s2), deduplicated so each distinct resulting PP assignment is
    evaluated once.  Reports the best (MED, ER) trade-off near ER=66.9%, the
    minimum MED overall, and the assignment closest to the paper's D1 MED=297.9
    together with its ER.  No asymmetric box port-swap search is implemented
    and no claim relies on one.
 -> results/golden_gate_debug.json

All MED/ER numbers are computed here from scratch.  For speed the per-vector
error is evaluated with bit-sliced big-integer subtraction (exact - approx),
which is checked against the array-based path at start-up for D1 and D2.

Conclusion recorded in README: with the figure-faithful row-order assignment
D1 = (MED 353.70, ER 66.954%) and D2 = (MED 428.53, ER 94.446%).  ER matches
Table 4 to <=0.06 percentage points, MED does not (+18.7% / +4.6%).  No
assignment among the explored families matches both paper MED and ER for D1,
and across assignments D1-MED and D2-MED are almost perfectly correlated
(r ~ 0.999), while the paper's D2-D1 MED gap (111.8) is much larger than any
assignment gap found in the explored families (~75-80).  We report the
mismatch honestly.
"""
import json
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "model"))
import mult_model as mm

PAPER = {"D1_MED": 297.9, "D1_ER": 66.9, "D2_MED": 409.7, "D2_ER": 94.5}
N_VEC = 65536
FULL_MASK = (1 << N_VEC) - 1
ER_TOL = 0.06


def main():
    a, b, Ab, Bb = mm.build_inputs()
    exact = a.astype(np.int64) * b.astype(np.int64)
    E_bits = [mm._pack((exact >> i) & 1) for i in range(16)]
    orig_row_sig = mm.Builder.row_sig
    STATE = {"perm": None, "mask": None}

    def row_sig(c, r):
        rmin = abs(c - 7)
        k = r - rmin
        if STATE["perm"] is not None:
            k = STATE["perm"][c][k]
        elif STATE["mask"] is not None:
            n = 8 - rmin
            if STATE["mask"][c]:
                k = n - 1 - k
        return f"pp_c{c}_{k}"

    mm.Builder.row_sig = staticmethod(row_sig)

    def full_metrics(nl):
        """Reference path: materialise the 65536 outputs as an array."""
        F = mm.simulate(nl, Ab, Bb)
        approx = mm.outputs_to_array(F).astype(np.int64)
        ed = exact - approx
        return float(np.abs(ed).mean()), float((ed != 0).mean() * 100.0), int((ed < 0).sum())

    def metrics(nl):
        """Fast exact path: bit-sliced (exact - approx) on 65536-bit integers.

        borrow after the 16-bit subtraction flags inputs where approx > exact;
        for those (not expected for these always-underestimating netlists) we
        fall back to the array path so the result is always exact.
        """
        F = mm.simulate(nl, Ab, Bb)
        borrow = 0
        any_diff = 0
        abs_sum = 0
        for i in range(16):
            e = E_bits[i]
            f = F[i]
            d = e ^ f ^ borrow
            borrow = ((~e & (f | borrow)) | (f & borrow)) & FULL_MASK
            any_diff |= d
            abs_sum += (1 << i) * d.bit_count()
        if borrow:
            return full_metrics(nl)
        return abs_sum / float(N_VEC), any_diff.bit_count() / float(N_VEC) * 100.0, 0

    out = {"paper": PAPER}

    # A: row-order (used)
    STATE["perm"] = None; STATE["mask"] = None
    nl1 = mm.build_design1()
    m1 = metrics(nl1)
    m1_full = full_metrics(nl1)
    nl2 = mm.build_design2()
    m2 = metrics(nl2)
    m2_full = full_metrics(nl2)
    fast_ok = (abs(m1[0] - m1_full[0]) < 1e-9 and abs(m1[1] - m1_full[1]) < 1e-9 and m1[2] == m1_full[2]
               and abs(m2[0] - m2_full[0]) < 1e-9 and abs(m2[1] - m2_full[1]) < 1e-9 and m2[2] == m2_full[2])
    assert fast_ok, (m1, m1_full, m2, m2_full)
    out["metric_implementation_check"] = {
        "bit_sliced_matches_array_path_D1_D2": bool(fast_ok),
        "D1_full": {"MED": m1_full[0], "ER": m1_full[1]},
        "D2_full": {"MED": m2_full[0], "ER": m2_full[1]},
    }
    out["A_row_order"] = {"D1": {"MED": m1[0], "ER": m1[1], "overestimates": m1[2]},
                          "D2": {"MED": m2[0], "ER": m2[1], "overestimates": m2[2]},
                          "note": "D1 ER matches paper (66.954 vs 66.9), MED is +18.7%; D2 ER 94.446 vs 94.5, MED +4.6%"}
    # B: uniform per-column reversal
    ident = {c: list(range(8 - abs(c - 7))) if c < 15 else [] for c in range(16)}
    STATE["perm"] = {c: (list(reversed(ident[c])) if ident[c] else []) for c in range(16)}
    mb1 = metrics(mm.build_design1())
    out["B_uniform_reversal"] = {"D1": {"MED": mb1[0], "ER": mb1[1]},
                                 "identical_to_A": abs(mb1[0] - m1[0]) < 1e-9}
    STATE["perm"] = None

    # C: per-column orientation masks
    cols = [c for c in range(1, 14) if 8 - abs(c - 7) >= 2]
    resC = []
    for bits in range(1 << len(cols)):
        mask = [0] * 16
        for i, c in enumerate(cols):
            mask[c] = (bits >> i) & 1
        STATE["mask"] = mask
        try:
            m = metrics(mm.build_design1())
        except Exception:
            continue
        resC.append((m[0], m[1], bits))
    STATE["mask"] = None
    resC.sort()
    near_er = [r for r in resC if abs(r[1] - 66.9) < ER_TOL]
    er_vals = [r[1] for r in resC]
    out["C_orientation_masks"] = {
        "n_masks": len(resC),
        "MED_min": resC[0][0], "MED_at_min_ER": resC[0][1],
        "MED_max": resC[-1][0], "MED_max_ER": resC[-1][1],
        "ER_min": min(er_vals), "ER_max": max(er_vals),
        "n_masks_with_ER_within_0.06_of_66.9": len(near_er),
        "MED_range_when_ER_matches": [min(r[0] for r in near_er), max(r[0] for r in near_er)] if near_er else None,
        "note": "no mask gives MED near 297.9 together with ER 66.9; every mask whose ER is "
                "within 0.06 of 66.9 has MED 353.6-353.7; ER spans ~6 pp across masks",
    }

    # D: Cin cascade link toggles (1024) on row-order D1
    def build_cfg(cfg):
        bb = mm.Builder("d1cfg"); S1 = "s1"; L = lambda i: bool(cfg >> i & 1)
        e5s, e5c = bb.ha("E5", bb.take_rows(3, 6, 7)); bb.put(S1, 3, e5s)
        i7s, i7c, i7co = bb.comp("I7", 3, 3, L(0), bb.take_rows(5, 5, 7), bb.take_rows(4, 5, 7), e5c if L(0) else None)
        bb.put(S1, 4, i7s); bb.put(S1, 5, i7c)
        i6s, i6c, i6co = bb.comp("I6", 3, 3, L(1), bb.take_rows(7, 5, 7), bb.take_rows(6, 5, 7), i7co if L(1) else None)
        bb.put(S1, 6, i6s); bb.put(S1, 7, i6c)
        i5s, i5c, i5co = bb.comp("I5", 3, 3, L(2), bb.take_rows(9, 5, 7), bb.take_rows(8, 5, 7), i6co if L(2) else None)
        bb.put(S1, 8, i5s); bb.put(S1, 9, i5c)
        i4s, i4c, i4co = bb.comp("I4", 3, 2, False, bb.take_rows(6, 2, 4), bb.take_rows(5, 3, 4), None)
        bb.put(S1, 5, i4s); bb.put(S1, 6, i4c)
        i3s, i3c, i3co = bb.comp("I3", 3, 3, L(3), bb.take_rows(8, 2, 4), bb.take_rows(7, 2, 4), i4co if L(3) else None)
        bb.put(S1, 7, i3s); bb.put(S1, 8, i3c)
        i2s, i2c, _ = bb.comp("I2", 1, 3, L(4), bb.take_rows(10, 3, 3), bb.take_rows(9, 2, 4), i3co if L(4) else None)
        bb.put(S1, 9, i2s); bb.put(S1, 10, i2c)
        i1s, i1c, _ = bb.comp("I1", 1, 2, False, bb.take_rows(8, 1, 1), bb.take_rows(7, 0, 1), None)
        bb.put(S1, 7, i1s); bb.put(S1, 8, i1c)
        cin = i5co if L(5) else "1'b0"
        for (c, rr, npp) in [(10, (4, 7), 4), (11, (4, 7), 4), (12, (5, 7), 3)]:
            xs = bb.take_rows(c, rr[0], rr[1])
            if npp == 3:
                xs = xs + ["1'b0"]
            S, Cy, Co = bb.exact42(f"E{c}", xs, cin)
            bb.put(S1, c, S); bb.put(S1, c + 1, Cy)
            cin = Co if L({10: 6, 11: 7, 12: 8}[c]) else "1'b0"
        S, Cy = bb.fa("E13", bb.take_rows(13, 6, 7) + [cin])
        bb.put(S1, 13, S); bb.put(S1, 14, Cy)
        for c in list(range(7)) + [14]:
            for r in range(abs(c - 7), 8):
                s = orig_row_sig(c, r)
                if s not in bb.used_pp:
                    bb.used_pp.add(s); bb.put(S1, c, s)
        boxes = [{"name": "S1", "nb": 3, "na": 2, "has_cin": False, "lo_col": 1},
                 {"name": "S2", "nb": 3, "na": 3, "has_cin": L(9), "lo_col": 3},
                 {"name": "S3", "nb": 3, "na": 3, "has_cin": L(9), "lo_col": 5},
                 {"name": "S4", "nb": 3, "na": 3, "has_cin": L(9), "lo_col": 7}]
        bb.set_output(0, bb.take(S1, 0, 1)[0])
        bb.finish_box_chain(S1, boxes)
        return bb.nl

    resD = []
    for cfg in range(1024):
        m = metrics(build_cfg(cfg))
        resD.append((cfg, m))
    hitsD = [(cfg, m) for cfg, m in resD if abs(m[0] - 297.9) < 6 and abs(m[1] - 66.9) < 0.4]
    out["D_cascade_toggles"] = {
        "n_configs": 1024,
        "default_all_links_on": {"MED": resD[1023][1][0], "ER": resD[1023][1][1]},
        "n_configs_matching_paper_MED_and_ER": len(hitsD),
        "closest_ER_to_66.9": {"cfg": format(min(resD, key=lambda r: abs(r[1][1] - 66.9))[0], "010b"),
                                "MED": min(resD, key=lambda r: abs(r[1][1] - 66.9))[1][0],
                                "ER": min(resD, key=lambda r: abs(r[1][1] - 66.9))[1][1]},
    }

    # E: stage-2 cascade off
    def build_nocascade():
        bb = mm.Builder("d1nc"); S1 = "s1"
        e5s, e5c = bb.ha("E5", bb.take_rows(3, 6, 7)); bb.put(S1, 3, e5s)
        i7s, i7c, i7co = bb.comp("I7", 3, 3, True, bb.take_rows(5, 5, 7), bb.take_rows(4, 5, 7), e5c); bb.put(S1, 4, i7s); bb.put(S1, 5, i7c)
        i6s, i6c, i6co = bb.comp("I6", 3, 3, True, bb.take_rows(7, 5, 7), bb.take_rows(6, 5, 7), i7co); bb.put(S1, 6, i6s); bb.put(S1, 7, i6c)
        i5s, i5c, i5co = bb.comp("I5", 3, 3, True, bb.take_rows(9, 5, 7), bb.take_rows(8, 5, 7), i6co); bb.put(S1, 8, i5s); bb.put(S1, 9, i5c)
        i4s, i4c, i4co = bb.comp("I4", 3, 2, False, bb.take_rows(6, 2, 4), bb.take_rows(5, 3, 4), None); bb.put(S1, 5, i4s); bb.put(S1, 6, i4c)
        i3s, i3c, i3co = bb.comp("I3", 3, 3, True, bb.take_rows(8, 2, 4), bb.take_rows(7, 2, 4), i4co); bb.put(S1, 7, i3s); bb.put(S1, 8, i3c)
        i2s, i2c, _ = bb.comp("I2", 1, 3, True, bb.take_rows(10, 3, 3), bb.take_rows(9, 2, 4), i3co); bb.put(S1, 9, i2s); bb.put(S1, 10, i2c)
        i1s, i1c, _ = bb.comp("I1", 1, 2, False, bb.take_rows(8, 1, 1), bb.take_rows(7, 0, 1), None); bb.put(S1, 7, i1s); bb.put(S1, 8, i1c)
        bb.exact_chain(S1, [(10, (4, 7), 4), (11, (4, 7), 4), (12, (5, 7), 3)], i5co)
        for c in list(range(7)) + [14]:
            for r in range(abs(c - 7), 8):
                s = orig_row_sig(c, r)
                if s not in bb.used_pp:
                    bb.used_pp.add(s); bb.put(S1, c, s)
        boxes = [{"name": "S1", "nb": 3, "na": 2, "has_cin": False, "lo_col": 1},
                 {"name": "S2", "nb": 3, "na": 3, "has_cin": False, "lo_col": 3},
                 {"name": "S3", "nb": 3, "na": 3, "has_cin": False, "lo_col": 5},
                 {"name": "S4", "nb": 3, "na": 3, "has_cin": False, "lo_col": 7}]
        bb.set_output(0, bb.take(S1, 0, 1)[0])
        bb.finish_box_chain(S1, boxes)
        return bb.nl

    mnc = metrics(build_nocascade())
    out["E_stage2_cascade_off"] = {"MED": mnc[0], "ER": mnc[1],
                                   "note": "all stage-2 Cins tied 0; both MED and ER move away from Table 4"}

    # F: random permutations, D1 & D2 jointly
    rng = random.Random(4242)
    rand_rows = []
    for _ in range(60):
        perm = {c: (list(range(8 - abs(c - 7))) if c < 15 else []) for c in range(16)}
        for c in range(15):
            if len(perm[c]) > 1:
                rng.shuffle(perm[c])
        STATE["perm"] = perm
        r1 = metrics(mm.build_design1())
        r2 = metrics(mm.build_design2())
        rand_rows.append((r1[0], r1[1], r2[0], r2[1]))
    STATE["perm"] = None
    R = np.array(rand_rows)
    out["F_random_permutations"] = {
        "n_samples": 60,
        "D1_MED_range": [float(R[:, 0].min()), float(R[:, 0].max())],
        "D1_ER_range": [float(R[:, 1].min()), float(R[:, 1].max())],
        "D2_MED_range": [float(R[:, 2].min()), float(R[:, 2].max())],
        "D2_ER_range": [float(R[:, 3].min()), float(R[:, 3].max())],
        "corr_D1MED_D2MED": float(np.corrcoef(R[:, 0], R[:, 2])[0, 1]),
        "D2_minus_D1_MED_range": [float((R[:, 2] - R[:, 0]).min()), float((R[:, 2] - R[:, 0]).max())],
        "paper_D2_minus_D1_MED": PAPER["D2_MED"] - PAPER["D1_MED"],
        "note": "D1 and D2 MED move together across the 60 random assignments explored here; the "
                "paper's D2-D1 gap (111.8) is far outside the 74.8-79.4 range spanned by these samples.",
    }

    # G: all 140 single swaps and the complete two-swap neighbourhood around row-order
    STATE["perm"] = None
    swaps = []
    for c in range(15):
        n = 8 - abs(c - 7)
        for i in range(n):
            for j in range(i + 1, n):
                swaps.append((c, i, j))
    assert len(swaps) == 140, len(swaps)

    def perm_key(p):
        return tuple(tuple(p[c]) for c in range(16))

    def apply_swaps(sw_list):
        perm = {cc: list(ident[cc]) for cc in range(16)}
        for (c, i, j) in sw_list:
            perm[c][i], perm[c][j] = perm[c][j], perm[c][i]
        return perm

    # G.1 single swaps
    single = []
    seen = {perm_key(apply_swaps([])): ()}
    for sw in swaps:
        perm = apply_swaps((sw,))
        seen[perm_key(perm)] = (sw,)
        STATE["perm"] = perm
        m = metrics(mm.build_design1())
        single.append({"swap": list(sw), "MED": m[0], "ER": m[1]})
    near_single = [s for s in single if abs(s["ER"] - 66.9) < ER_TOL]
    best_single = sorted(single, key=lambda s: s["MED"])[:3]

    # G.2 two-swap neighbourhood: ordered products s2 o s1 of distinct single
    # swaps; each distinct resulting assignment is evaluated once.
    two = []
    n_ordered_pairs = 0
    for sw1 in swaps:
        for sw2 in swaps:
            if sw1 == sw2:
                continue
            n_ordered_pairs += 1
            perm = apply_swaps((sw1, sw2))
            key = perm_key(perm)
            if key in seen:
                continue
            seen[key] = (sw1, sw2)
            STATE["perm"] = perm
            m = metrics(mm.build_design1())
            two.append({"swaps": [list(sw1), list(sw2)], "MED": m[0], "ER": m[1]})
    STATE["perm"] = None
    n_unique_total = len(seen)  # identity + 140 singles + unique two-swap products

    # combined view over identity + singles + two-swap products
    all_rows = ([{"swaps": [], "MED": m1[0], "ER": m1[1]}]
                + [{"swaps": [s["swap"]], "MED": s["MED"], "ER": s["ER"]} for s in single]
                + two)
    er_match_all = [r for r in all_rows if abs(r["ER"] - 66.9) < ER_TOL]
    er_match = sorted(er_match_all, key=lambda r: r["MED"])
    min_med = min(all_rows, key=lambda r: r["MED"])
    closest_med = min(all_rows, key=lambda r: abs(r["MED"] - 297.9))
    near_paper_med = [r for r in all_rows if abs(r["MED"] - 297.9) < 8.0]
    hits_both = [r for r in all_rows if abs(r["MED"] - 297.9) < 6.0 and abs(r["ER"] - 66.9) < 0.4]

    two_summary = {
        "definition": "ordered products s2 o s1 of two distinct elementary PP swaps (s1 != s2) from the "
                      "140 single-swap list, applied to the row-order assignment of Design #1; each "
                      "distinct resulting assignment evaluated once",
        "n_ordered_pair_products": n_ordered_pairs,
        "n_unique_two_swap_assignments": len(two),
        "n_unique_assignments_identity_plus_single_plus_two": n_unique_total,
        "n_with_ER_within_0.06_of_66.9": len(er_match_all),
        "min_MED_among_ER_matching": er_match[0]["MED"],
        "best_ER_matching": er_match[:3],
        "min_MED_overall": {"MED": min_med["MED"], "ER": min_med["ER"], "swaps": min_med["swaps"]},
        "closest_to_paper_MED_297.9": {"MED": closest_med["MED"], "ER": closest_med["ER"],
                                       "swaps": closest_med["swaps"]},
        "assignments_within_8_of_paper_MED": {
            "MED_window": [297.9 - 8.0, 297.9 + 8.0],
            "n": len(near_paper_med),
            "ER_range": [min(r["ER"] for r in near_paper_med), max(r["ER"] for r in near_paper_med)],
        },
        "n_matching_paper_MED_and_ER": len(hits_both),
        "note": ("exhaustive over all 140 single swaps and all two-swap products around row-order; "
                 "best ER-matching MED is %.3f (still %.1f%% above 297.9); the assignment closest to "
                 "paper MED=297.9 has MED %.3f, ER %.3f%%; no explored assignment matches both."
                 % (er_match[0]["MED"], (er_match[0]["MED"] / 297.9 - 1.0) * 100.0,
                    closest_med["MED"], closest_med["ER"])),
    }
    out["G_swaps"] = {
        "n_single_swaps": len(single),
        "min_MED_single_swap": best_single,
        "n_single_with_ER_within_0.06_of_66.9": len(near_single),
        "min_MED_among_ER_matching_single_swap": min((s["MED"] for s in near_single), default=None),
        "two_swap": two_summary,
    }

    json.dump(out, open(os.path.join(ROOT, "results", "golden_gate_debug.json"), "w"), indent=2)
    print(json.dumps(out, indent=1)[:6000])


if __name__ == "__main__":
    main()
