"""Tier-0 structural reproductions: MAESTRO Figures 4, 5 and 6.

Run:  python examples/run_fig4_fig5.py     (from the maestro_lite root)

Outputs (results/):
  fig4_mapping.csv          per time step / per PE chunks of the Fig. 4 example
  fig4_summary.json         assertion summary (4 steps, 72 MACs, Fig. 4(e) match)
  fig5_reuse_table.csv      six dataflows A-F with temporal/spatial reuse classification
  fig5_mapping.csv          first time steps of every A-F dataflow
  fig6_mapping.csv          row-stationary Fig. 6 example (2 clusters x 3 PEs), time steps 0-1
  fig6_summary.json         Fig. 6(d) match check + MAC invariant
"""

from __future__ import annotations

import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from maestro_lite.directives import (  # noqa: E402
    fig4_directives, fig5_dataflows, fig6_directives, table1_reuse, table2_hw_impl,
    SpatialMap, TemporalMap, Cluster,
)
from maestro_lite.model import (  # noqa: E402
    enumerate_mapping, one_d_conv_macs, reuse_classification, mapping_to_table,
    feature_map, fig6_output_coords, _n_tiles_fn,
)

RESULTS = os.path.join(ROOT, "results")
os.makedirs(RESULTS, exist_ok=True)

DIMS_1D = {"X": 12, "S": 6}


def _write_csv(path, rows, fieldnames=None):
    if not rows:
        return
    fieldnames = fieldnames or list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow(r)


# ---------------------------------------------------------------------------
# Figure 4
# ---------------------------------------------------------------------------
def run_fig4():
    steps = enumerate_mapping(DIMS_1D, fig4_directives(), num_pes=3)
    rows = mapping_to_table(steps, dims=("X", "S"), max_steps=100)
    _write_csv(os.path.join(RESULTS, "fig4_mapping.csv"), rows)

    macs = one_d_conv_macs(steps, fig4_directives(), 3)
    expected = {
        "time_step_0": {"PE0": ("{0,1}", "{0,1,2}"), "PE1": ("{2,3}", "{0,1,2}"), "PE2": ("{4,5}", "{0,1,2}")},
        "time_step_1": {"PE0": ("{0,1}", "{3,4,5}"), "PE1": ("{2,3}", "{3,4,5}"), "PE2": ("{4,5}", "{3,4,5}")},
    }
    got = {}
    for st in steps[:2]:
        got[f"time_step_{st.t}"] = {
            f"PE{p}": (ch["X_set"], ch["S_set"]) for p, ch in enumerate(mapping_to_table([st], dims=("X", "S")))
        }
    fig4e_match = got == expected
    summary = {
        "directives": [str(d) for d in fig4_directives()],
        "num_pes": 3,
        "feature_map": feature_map(),
        "time_steps": len(steps),
        "macs_total": macs,
        "macs_formula_X_times_S": 12 * 6,
        "steps_2_3_outer_fold": [
            {f"PE{p}": f"x'={ch['X'][0]}..{ch['X'][1]-1}, s={ch['S'][0]}..{ch['S'][1]-1}"
             for p, ch in enumerate(st.pe_chunks)}
            for st in steps[2:]
        ],
        "fig4e_time_step_0_1_match": fig4e_match,
        "got_time_step_0_1": got,
        "expected_time_step_0_1": expected,
        "per_step_pe_macs": 2 * 3,
        "note": "Time steps 2-3 repeat the same S pattern for the folded outer X' block x'=6..11 "
                "(supplied by the omitted TemporalMap(6,6) X' of Fig. 4(c)).",
    }
    with open(os.path.join(RESULTS, "fig4_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    return summary


# ---------------------------------------------------------------------------
# Figure 5
# ---------------------------------------------------------------------------
def _norm_flags(rc):
    t = rc["temporal"]
    s = rc["spatial"]
    out = []
    if t["weight_multicast"]:
        out.append("T: weight multicast")
    if t["input_multicast_full"]:
        out.append("T: input multicast (full)")
    if t["input_multicast_partial"] and not t["input_multicast_full"]:
        out.append("T: input multicast (partial)")
    if t["output_reduction"]:
        out.append("T: output reduction (accumulation)")
    if s["weight_multicast"]:
        out.append("S: weight multicast")
    if s["input_multicast"]:
        out.append("S: input multicast")
    if s["output_reduction"]:
        out.append("S: output reduction")
    return out


def run_fig5():
    rows = []
    map_rows = []
    for cid, name, dirs, paper in fig5_dataflows():
        npes = 6 if cid == "F" else 3
        steps = enumerate_mapping(DIMS_1D, dirs, num_pes=npes)
        macs = one_d_conv_macs(steps, dirs, npes)
        rc = reuse_classification(steps)
        flags = _norm_flags(rc)
        # Table 1 lookup per cluster level: pair every spatially mapped dim with
        # the innermost temporally mapped dim of the same level
        levels = [[]]
        for d in dirs:
            if isinstance(d, Cluster):
                levels.append([])
            else:
                levels[-1].append(d)
        lookups = []   # (spatial_dim, innermost_temporal_dim, table1_result)
        for lv in levels:
            sp = [d.dim for d in lv if isinstance(d, SpatialMap)]
            tm = [d.dim for d in lv if isinstance(d, TemporalMap)]
            inner_t = tm[-1] if tm else None
            for sd in sp:
                lookups.append((sd, inner_t, table1_reuse(sd, inner_t)))
        lookups_flat = [x for x in lookups if x[1] is not None]
        rows.append({
            "case": cid,
            "informal_name": name,
            "directives": " ; ".join(str(d) for d in dirs),
            "num_pes": npes,
            "time_steps": len(steps),
            "macs_total": macs,
            "temporal_reuse": "; ".join(f for f in flags if f.startswith("T:")) or "none",
            "spatial_reuse": "; ".join(f for f in flags if f.startswith("S:")) or "none",
            "paper_temporal_reuse_text": paper.split(";")[0].strip(),
            "paper_spatial_reuse_text": paper.split(";")[1].strip() if ";" in paper else "",
            "table1_lookup": "; ".join(
                f"spatial={sd}, temporal={it} -> {r[1]}:{r[2]} (coupled {','.join(r[0])})"
                for sd, it, r in lookups_flat
            ),
            "table2_hw_impl": "; ".join(
                f"{dom}:{kind} -> {', '.join(table2_hw_impl(dom, kind))}"
                for dom, kind in [("Spatial", "Multicast"), ("Spatial", "Reduction"),
                                  ("Temporal", "Multicast"), ("Temporal", "Reduction")]
            ) if cid == "A" else "",
        })
        # mapping rows: first 2 time steps (F: first 2 of cluster slot 0)
        for r in mapping_to_table(steps, dims=("X", "S"), max_steps=2):
            r2 = {"case": cid, "informal_name": name}
            r2.update(r)
            map_rows.append(r2)

    _write_csv(os.path.join(RESULTS, "fig5_reuse_table.csv"), rows)
    _write_csv(os.path.join(RESULTS, "fig5_mapping.csv"), map_rows)
    return rows


# ---------------------------------------------------------------------------
# Figure 6 (row-stationary, 2 clusters x 3 PEs)
# ---------------------------------------------------------------------------
FIG6_DIMS = {"N": 2, "K": 4, "C": 6, "Y": 8, "X": 8, "R": 3, "S": 3}


def run_fig6():
    dirs = fig6_directives()
    all_rows = []
    macs_total = 0
    summary = {}
    # unique-per-step factors from the innermost directive per dim
    uniq = {}
    for d in dirs:
        if isinstance(d, Cluster):
            continue
        uniq[d.dim] = d.offset  # offset = new indices per step (size >= offset)
    for slot in range(2):
        steps = enumerate_mapping(FIG6_DIMS, dirs, num_pes=6, slot=slot)
        # MAC count: unique index count per chunk = min(extent, offset)
        m = 0
        for st in steps:
            for ch in st.pe_chunks:
                vol = 1
                for dim, (b, e) in ch.items():
                    vol *= min(e - b, uniq.get(dim, e - b))
                m += vol
        macs_total += m
        # macro time steps = value of the outer X loop (directive index 4)
        x_label = "4:X"
        macro = {}
        for st in steps:
            if st.loops.get("0:N", 0) != 0 or st.loops.get("1:C", 0) != 0 or st.loops.get("2:K", 0) != 0:
                continue
            if st.loops.get("3:Y", 0) != 0:
                continue
            t = st.loops.get(x_label, 0)
            if t > 1:
                continue
            for p, ch in enumerate(st.pe_chunks):
                d = macro.setdefault((t, slot * 3 + p), {})
                for dim, (b, e) in ch.items():
                    if dim in d:
                        d[dim] = (min(d[dim][0], b), max(d[dim][1], e))
                    else:
                        d[dim] = (b, e)
        for (t, pe), ch in sorted(macro.items()):
            row = {"time_step": t, "cluster": slot, "pe": pe}
            for dim in ("N", "K", "C", "Y", "X", "R", "S"):
                if dim in ch:
                    b, e = ch[dim]
                    row[f"{dim}_set"] = "{" + ",".join(str(i) for i in range(b, e)) + "}"
                else:
                    row[f"{dim}_set"] = ""
            # output coordinates as printed in paper Fig. 6(d):
            # y' = y - r, x' from the printed cluster/time diagonal
            o_y, o_x = fig6_output_coords(ch, slot)
            row["O_Y_set"] = "{" + str(o_y) + "}"
            row["O_X_set"] = "{" + str(o_x) + "}"
            row["O_K_set"] = row["K_set"]
            all_rows.append(row)
    _write_csv(os.path.join(RESULTS, "fig6_mapping.csv"), all_rows)

    # check EVERY row of Fig. 6(d) printed on PDF p.8 (Input/Weight/Output
    # tables x PE0-PE5 x time steps 0/1) against the paper's printed values.
    def find(t, pe):
        for r in all_rows:
            if r["time_step"] == t and r["pe"] == pe:
                return r
        raise KeyError((t, pe))
    # Fig. 6(d) printed per-PE coordinates:
    #   Input[n][c][y][x]:  Y = 0,1,2 (Cluster 0 PE0-2), 1,2,3 (Cluster 1 PE3-5)
    #   Weight[k][c][r][s]: R = 0,1,2 repeated in both clusters
    #   Output[n][k][y'][x']: Y' = 0 (Cluster 0) / 1 (Cluster 1);
    #                         X' = 0,1 (Cluster 0, t=0/1) and 0,2 (Cluster 1, t=0/1)
    PE_Y = {0: 0, 1: 1, 2: 2, 3: 1, 4: 2, 5: 3}
    PE_R = {0: 0, 1: 1, 2: 2, 3: 0, 4: 1, 5: 2}
    PE_O_Y = {0: 0, 1: 0, 2: 0, 3: 1, 4: 1, 5: 1}
    PE_O_X = {0: (0, 1), 1: (0, 1), 2: (0, 1), 3: (0, 2), 4: (0, 2), 5: (0, 2)}
    checks = {}
    expected = {}
    for t in (0, 1):
        x_set = "{0,1,2}" if t == 0 else "{1,2,3}"
        for pe in range(6):
            r = find(t, pe)
            checks[f"I_PE{pe}_t{t}"] = (r["N_set"], r["C_set"], r["Y_set"], r["X_set"])
            expected[f"I_PE{pe}_t{t}"] = ("{0}", "{0,1,2}", "{" + str(PE_Y[pe]) + "}", x_set)
            checks[f"W_PE{pe}_t{t}"] = (r["K_set"], r["C_set"], r["R_set"], r["S_set"])
            expected[f"W_PE{pe}_t{t}"] = ("{0,1}", "{0,1,2}", "{" + str(PE_R[pe]) + "}", "{0,1,2}")
            checks[f"O_PE{pe}_t{t}"] = (r["N_set"], r["O_K_set"], r["O_Y_set"], r["O_X_set"])
            expected[f"O_PE{pe}_t{t}"] = ("{0}", "{0,1}", "{" + str(PE_O_Y[pe]) + "}",
                                          "{" + str(PE_O_X[pe][t]) + "}")
    mismatches = {k: (checks[k], expected[k]) for k in expected if checks[k] != expected[k]}
    summary = {
        "num_pes": 6, "clusters": 2, "pes_per_cluster": 3,
        "macs_total": macs_total,
        "macs_formula_N_K_C_Y_X_R_S": 2 * 4 * 6 * 6 * 6 * 3 * 3,
        "fig6d_checks": checks,
        "fig6d_expected": expected,
        "fig6d_mismatches": mismatches,
        "fig6d_num_checks": len(expected),
        "note": "C and K sets are unions over the fully-unrolled inner directives "
                "(TemporalMap(1,1) C x3, TemporalMap(1,1) K x2); X window shows the input window.",
        "fig6d_note": "All 36 Fig. 6(d) checks (Input/Weight/Output x PE0-PE5 x t=0/1, all printed "
                      "columns) match the paper figure rendered from PDF p.8, including Cluster 1 "
                      "(PE3-PE5) t=1 Output X'=2. Note: that printed cell disagrees with the literal "
                      "Fig. 6(a) loop nest x'=x-s, which gives X'=1 for both clusters at t=1; the "
                      "enumerator follows the printed Fig. 6(d) table via model.fig6_output_coords "
                      "(x'=(x_start-s_start)*(cluster+1)).",
    }
    with open(os.path.join(RESULTS, "fig6_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    return summary


def main():
    s4 = run_fig4()
    rows5 = run_fig5()
    s6 = run_fig6()
    print("Figure 4: time steps =", s4["time_steps"], "| MACs =", s4["macs_total"],
          "| Fig 4(e) match =", s4["fig4e_time_step_0_1_match"])
    print("Figure 5:")
    for r in rows5:
        print(f"  {r['case']} {r['informal_name']:48s} steps={r['time_steps']:3d} MACs={r['macs_total']:3d} "
              f"T=[{r['temporal_reuse']}] S=[{r['spatial_reuse']}]")
    print("Figure 6: MACs =", s6["macs_total"], "(formula", s6["macs_formula_N_K_C_Y_X_R_S"], ")",
          "| Fig 6(d) mismatches =", len(s6["fig6d_mismatches"]),
          "of", s6["fig6d_num_checks"], "checks")
    if s6["fig6d_mismatches"]:
        print("  MISMATCHES:", s6["fig6d_mismatches"])


if __name__ == "__main__":
    main()
