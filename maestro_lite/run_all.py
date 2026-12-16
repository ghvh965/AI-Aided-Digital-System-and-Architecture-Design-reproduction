"""Run everything in order and write results/summary.json.

Usage (from the maestro_lite root):
    python run_all.py            # examples + tests + summary manifest (plots always produced)

Steps:
  1. examples/run_fig4_fig5.py     Tier-0: Figures 4, 5, 6 (exact structural)
  2. examples/run_dataflow_eval.py Tier-1/2: Table 3 dataflows on 5 layers
  3. examples/validate_lab2.py     lab2_2 closed-form cross-check (9 configs; white-box, not an
                                   independent MAESTRO prediction)
  4. tests/test_model.py           unit tests (plain runner; pytest also works)
  5. results/summary.json          manifest + key numbers for the review
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results")
os.makedirs(RESULTS, exist_ok=True)


def run(cmd, title):
    print(f"\n===== {title} =====\n$ {' '.join(cmd)}")
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
    out = proc.stdout.strip()
    err = proc.stderr.strip()
    if out:
        print(out)
    if err and proc.returncode != 0:
        print(err, file=sys.stderr)
    dt = time.time() - t0
    print(f"[{title}] exit={proc.returncode} time={dt:.1f}s")
    if proc.returncode != 0:
        raise SystemExit(f"step failed: {title}")
    return out, dt


def load_json(name):
    with open(os.path.join(RESULTS, name), encoding="utf-8") as fh:
        return json.load(fh)


def main():
    t_start = time.time()
    times = {}
    _, times["fig4_fig5"] = run([sys.executable, os.path.join("examples", "run_fig4_fig5.py")], "Tier-0 Fig 4/5/6")
    _, times["dataflow_eval"] = run([sys.executable, os.path.join("examples", "run_dataflow_eval.py")], "Tier-1/2 dataflow eval")
    _, times["lab2_validation"] = run([sys.executable, os.path.join("examples", "validate_lab2.py")], "lab2_2 closed-form cross-check")
    test_out, times["tests"] = run([sys.executable, os.path.join("tests", "test_model.py")], "unit tests")

    fig4 = load_json("fig4_summary.json")
    fig5 = load_json("fig5_summary.json") if os.path.exists(os.path.join(RESULTS, "fig5_summary.json")) else None
    fig6 = load_json("fig6_summary.json")
    evalj = load_json("dataflow_eval.json")
    lab2 = load_json("lab2_validation.json")

    # rebuild a compact fig5 summary from the reuse table csv
    import csv
    fig5_rows = []
    with open(os.path.join(RESULTS, "fig5_reuse_table.csv"), newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            fig5_rows.append({k: row[k] for k in ("case", "informal_name", "time_steps", "macs_total",
                                                   "temporal_reuse", "spatial_reuse")})

    comp = evalj["trend_comparison"]
    key = {
        "tier0": {
            "fig4_time_steps": fig4["time_steps"],
            "fig4_macs": fig4["macs_total"],
            "fig4e_match": fig4["fig4e_time_step_0_1_match"],
            "fig5_cases": fig5_rows,
            "fig6_macs": fig6["macs_total"],
            "fig6_macs_formula": fig6["macs_formula_N_K_C_Y_X_R_S"],
            "fig6d_checks": len(fig6["fig6d_checks"]),
            "fig6d_mismatches": len(fig6["fig6d_mismatches"]),
            "fig6d_paper_table_matched": len(fig6["fig6d_mismatches"]) == 0,
            "fig6d_cluster1_t1_output_X": fig6["fig6d_checks"]["O_PE3_t1"][3],
            "fig6d_note": fig6["fig6d_note"],
        },
        "tier12": {
            "hw": evalj["hw"],
            "energy_constants": evalj["energy_constants"],
            "all_mac_invariants_ok": all(r["macs_invariant_ok"] for r in evalj["results"].values() for r in r.values()),
            "layers": {lid: {k: v for k, v in l.items() if k in ("op_type", "macs_formula", "Y_out", "X_out", "algorithmic_max_reuse")}
                       for lid, l in evalj["layers"].items()},
            "metric_table": {
                lid: {df: {m: round(r[m], 4) if isinstance(r[m], float) else r[m]
                           for m in ("runtime_cycles", "activation_reuse", "filter_reuse",
                                     "noc_bw_req_gbps", "noc_bw_used_gbps", "energy_total_norm",
                                     "energy_l2_rd_norm", "energy_l2_wr_norm", "occupancy")}
                      for df, r in dfs.items()}
                for lid, dfs in evalj["results"].items()
            },
            "trends": {
                "a_early_reuse_ratios_YR_over_KC": {
                    "early_r50c1": {"act": comp["a_early_r50c1"]["act_ratio_YR_over_KC"],
                                    "filter": comp["a_early_r50c1"]["filter_ratio_YR_over_KC"]},
                    "early_vgg16_c1": {"act": comp["a_early_vgg16_c1"]["act_ratio_YR_over_KC"],
                                       "filter": comp["a_early_vgg16_c1"]["filter_ratio_YR_over_KC"]},
                    "paper": {"act": 5.8, "filter": 15.17},
                },
                "b_late_YR_vs_KC": {
                    "act_rel_diff_pct": comp["b_late_vgg16_c11"]["act_rel_diff_pct"],
                    "filter_rel_diff_pct": comp["b_late_vgg16_c11"]["filter_rel_diff_pct"],
                    "paper": "<11% difference",
                },
                "c_bw_ranking_high_to_low": {lid: comp["c_bw_ranking"][lid]["ranking_high_to_low"]
                                             for lid in comp["c_bw_ranking"]},
                "d_energy": {lid: {"C-P_is_highest": comp["d_energy"][lid]["C-P_is_highest"],
                                   "lowest_energy": comp["d_energy"][lid]["lowest_energy"],
                                   "KC-P_or_YR-P_lowest": comp["d_energy"][lid]["KC-P_or_YR-P_lowest"],
                                   "l2_shares": {n: comp["d_energy"][lid]["per_dataflow"][n]["l2_share"]
                                                 for n in comp["d_energy"][lid]["per_dataflow"]}}
                              for lid in ("early_vgg16_c1", "late_vgg16_c11")},
                "adaptive": comp["d_adaptive"],
            },
        },
        "lab2_crosscheck": lab2["summary"],
        "lab2_crosscheck_rows": [{k: r[k] for k in ("config", "measured_cycles", "naive_peak_cycles", "naive_err_pct",
                                                    "analytic_cycles", "analytic_err_pct", "whitebox_derived",
                                                    "lane_utilization_pct", "area_um2", "adp_area_x_cycles",
                                                    "adp_rel_to_P_OC1", "slack_ns", "on_pareto_front")}
                                 for r in lab2["configs"]],
        "tests": {"passed": "ALL TESTS PASSED" in test_out, "plain_runner_output_tail": test_out.splitlines()[-1] if test_out else ""},
    }

    files = []
    for fn in sorted(os.listdir(RESULTS)):
        if fn == "summary.json":
            continue
        p = os.path.join(RESULTS, fn)
        files.append({"file": f"results/{fn}", "bytes": os.path.getsize(p)})

    summary = {
        "what": "maestro_lite: simplified reproduction of MAESTRO (MICRO 2019, arXiv:1805.02566)",
        "run_time_seconds": {**times, "total": time.time() - t_start},
        "result_files": files,
        "key_numbers": key,
    }
    with open(os.path.join(RESULTS, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(f"\nWrote results/summary.json | total time {summary['run_time_seconds']['total']:.1f}s")


if __name__ == "__main__":
    main()
