"""Cross-check of a lab2_2-specific closed-form cycle formula against the
lab2_2 RTL sweep (9 configs of an output-stationary conv accelerator).

Run:  python examples/validate_lab2.py     (from the maestro_lite root)

Inputs: data/lab2_2_configs.csv (snapshot of results/lab2_2/dse_<cfg>/summary.json
        and frame_cycles.txt; see provenance note in the CSV).

Framing: the occupancy+drain formula is a white-box closed-form recomputation
of the lab2_2 RTL FSM cycle count (algebraically identical to
347c81ab/report/notes/lab22_cycle_model.md §1.3/§1.5, and the AT = area x cycles
values agree with 347c81ab/report/notes/lab22_dse_analysis.md §4).  It is NOT
an independent MAESTRO directive-driven prediction, so the 0% deviation from
measured cycles is constructive; what this script quantifies is the gap of the
naive peak-MAC lower bound (masked lanes/groups + EMIT drain) and the
area-aware ADP / Pareto recomputation.

Outputs (results/):
  lab2_validation.csv            per-config measured vs naive lower bound / closed-form
                                 recomputation + area-aware metrics
  lab2_validation.json           same + summary statistics + Pareto front
  fig_lab2_pred_vs_measured.png  measured vs closed-form / naive cycles (log-log)
  fig_lab2_pareto.png            area-cycles Pareto front + ADP / energy proxy
"""

from __future__ import annotations

import csv
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from maestro_lite.lab2 import (  # noqa: E402
    Lab2Config, Lab2Layer, load_configs, validate, pareto_front,
)

RESULTS = os.path.join(ROOT, "results")
DATA = os.path.join(ROOT, "data", "lab2_2_configs.csv")
os.makedirs(RESULTS, exist_ok=True)


def main():
    layer = Lab2Layer()
    configs = load_configs(DATA)
    rows = validate(configs, layer)
    pareto = pareto_front([(r["config"], r["area_um2"], r["measured_cycles"]) for r in rows])
    for r in rows:
        r["on_pareto_front"] = int(r["config"] in pareto)

    analytic_errs = np.array([r["analytic_err_pct"] for r in rows])
    naive_errs = np.array([r["naive_err_pct"] for r in rows])
    adp = {r["config"]: r["adp_area_x_cycles"] for r in rows}
    adp_best = min(adp, key=adp.get)
    fastest = min(rows, key=lambda r: r["measured_cycles"])["config"]
    smallest = min(rows, key=lambda r: r["area_um2"])["config"]
    summary = {
        "layer": {"IN_H": layer.in_h, "IN_W": layer.in_w, "IN_C": layer.in_c,
                  "OUT_C": layer.out_c, "K_H": layer.k_h, "K_W": layer.k_w,
                  "STRIDE": layer.stride, "PAD": layer.pad,
                  "OUT_H": layer.out_h, "OUT_W": layer.out_w,
                  "outputs": layer.outputs, "total_macs": layer.macs},
        "num_configs": len(rows),
        "whitebox_derived": True,
        "cycle_model_kind": ("lab2_2-specific closed-form recomputation / cross-check of the RTL FSM "
                             "cycle counts (occupancy + drain terms); NOT an independent MAESTRO "
                             "directive-driven prediction"),
        "cycle_model_source": ("347c81ab/report/notes/lab22_cycle_model.md §1.3/§1.5: non-OVL "
                               "T = S*[G*IN_C*ceil(NTAPS/P_K) + OUT_C]; OVL T = NGROUPS*Cg + active_last"),
        "analytic_max_abs_err_pct": float(np.max(np.abs(analytic_errs))),
        "analytic_mean_abs_err_pct": float(np.mean(np.abs(analytic_errs))),
        "analytic_cycles_note": ("0% deviation is constructive: the closed form is algebraically the "
                                 "lab2_2 RTL FSM cycle count (same formula as the lab2_2 note), not "
                                 "an independent validation of MAESTRO's full model"),
        "naive_underprediction_pct_range": [float(np.min(naive_errs)), float(np.max(naive_errs))],
        "naive_mean_abs_err_pct": float(np.mean(np.abs(naive_errs))),
        "pareto_front": pareto,
        "pareto_front_matches_lab2_2_report_front_of_8": len(pareto) == 8 and "P_OC2_TK2" not in pareto,
        "pareto_adp_recompute_note": ("ADP = area x cycles recomputed here agrees with "
                                      "347c81ab/report/notes/lab22_dse_analysis.md §4 (AT table: OVL "
                                      "10.045e6 min, TK9 14.264e6) and with its 8-point Pareto front; "
                                      "this is a consistency check of an existing lab2_2 analysis, "
                                      "not a new finding"),
        "dominated_configs": [r["config"] for r in rows if not r["on_pareto_front"]],
        "adp_area_x_cycles": adp,
        "adp_minimizing_config": adp_best,
        "adp_min_over_max_pct": 100.0 * (adp[adp_best] / max(adp.values()) - 1.0),
        "fastest_config": fastest,
        "smallest_area_config": smallest,
        "energy_only_view_note": (
            "MAESTRO's analytical model has no area/power model (area appears only in the DSE tool "
            "with unstated synthesis constants).  Under an energy-only view the fastest / lowest-access "
            "design (P_OC3_TK9, 150 cycles, 95,090 um^2, 0 slack) looks best; an area-aware ADP view "
            "(area x cycles, proportional to per-frame energy at constant clock if power ~ area) "
            "prefers P_OC3_TK2_OVL (303 cycles, 33,151 um^2, ADP = 10.04M vs 14.26M for TK9); this "
            "matches the AT-based ADP selection already in lab22_dse_analysis.md §4/§5(d)."
        ),
    }
    payload = {"summary": summary, "configs": rows}
    with open(os.path.join(RESULTS, "lab2_validation.json"), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    with open(os.path.join(RESULTS, "lab2_validation.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # ---------------- plot 1: closed-form recomputation vs measured ------
    fig, ax = plt.subplots(figsize=(7.2, 6.4))
    meas = np.array([r["measured_cycles"] for r in rows], dtype=float)
    pred = np.array([r["analytic_cycles"] for r in rows], dtype=float)
    naive = np.array([r["naive_peak_cycles"] for r in rows], dtype=float)
    lim = [50, 2200]
    ax.plot(lim, lim, "k-", lw=1, label="identity")
    ax.fill_between(lim, [v * 0.95 for v in lim], [v * 1.05 for v in lim], color="grey", alpha=0.2, label="+-5% band")
    ax.scatter(meas, pred, marker="o", s=70, color="#C44E52", zorder=3,
               label="closed-form recomputation (occupancy+drain; constructive 0%)")
    ax.scatter(meas, naive, marker="^", s=60, color="#4C72B0", zorder=3, label="naive peak-MAC lower bound ceil(MACs/(P_OC*P_K))")
    for r in rows:
        ax.annotate(r["config"], (r["measured_cycles"], r["analytic_cycles"]),
                    textcoords="offset points", xytext=(6, -10 if r["analytic_cycles"] > 500 else 6), fontsize=7)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(lim); ax.set_ylim(lim)
    ax.set_xlabel("measured avg frame cycles (lab2_2 RTL sim)")
    ax.set_ylabel("cycles (closed-form recomputation / naive bound)")
    ax.set_title("lab2_2 cross-check: closed-form cycles vs measured (9 configs, log-log)")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=7.0, loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS, "fig_lab2_pred_vs_measured.png"), dpi=130)
    plt.close(fig)

    # ---------------- plot 2: area-cycles Pareto + ADP -------------------
    fig, axes = plt.subplots(1, 2, figsize=(13.0, 5.4))
    ax = axes[0]
    names = [r["config"] for r in rows]
    xs = np.array([r["area_um2"] / 1000.0 for r in rows])
    ys = np.array([r["measured_cycles"] for r in rows])
    on = np.array([bool(r["on_pareto_front"]) for r in rows])
    front_pts = sorted([(x, y, n) for x, y, n, o in zip(xs, ys, names, on) if o])
    ax.plot([p[0] for p in front_pts], [p[1] for p in front_pts], "--", color="grey", lw=1.2, label="Pareto front (8 configs)")
    ax.scatter(xs[on], ys[on], marker="*", s=230, color="#C44E52", zorder=3, label="on Pareto front")
    ax.scatter(xs[~on], ys[~on], marker="X", s=90, color="#4C72B0", zorder=3, label="dominated (P_OC2_TK2)")
    ax.scatter([xs[names.index(adp_best)]], [ys[names.index(adp_best)]], s=260, facecolors="none",
               edgecolors="green", linewidths=2.0, zorder=4, label=f"min ADP: {adp_best}")
    offsets = {"P_OC1": (8, 4), "P_OC2": (8, 4), "P_OC3": (-46, 4), "P_OC2_TK2": (8, 4),
               "P_OC3_TK2": (-20, 10), "P_OC3_TK2_OVL": (10, 12), "P_OC3_TK3": (8, -4),
               "P_OC3_TK5": (-64, -4), "P_OC3_TK9": (-64, 8)}
    for n, x, y in zip(names, xs, ys):
        dx, dy = offsets.get(n, (5, 5))
        ax.annotate(n, (x, y), textcoords="offset points", xytext=(dx, dy), fontsize=7.5)
    ax.set_yscale("log")
    ax.set_xlabel("Genus cell area (x 1000 um^2)")
    ax.set_ylabel("measured avg frame cycles (log)")
    ax.set_title("lab2_2 area-cycles Pareto front (9 configs)")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=7.5, loc="upper right")

    ax = axes[1]
    order = sorted(rows, key=lambda r: r["adp_area_x_cycles"])
    xpos = np.arange(len(order))
    adp_vals = [r["adp_area_x_cycles"] / 1e6 for r in order]
    cols = ["#55A868" if r["config"] == adp_best else ("#C44E52" if r["config"] == fastest else "#4C72B0") for r in order]
    ax.bar(xpos, adp_vals, color=cols)
    for i, r in enumerate(order):
        ax.text(i, adp_vals[i] + 0.25, f"{adp_vals[i]:.2f}M | {r['measured_cycles']:.0f}c | slack {r['slack_ns']:.3f}",
                ha="center", va="bottom", fontsize=5.8, rotation=90)
    ax.set_xticks(xpos)
    ax.set_xticklabels([r["config"] for r in order], rotation=35, ha="right", fontsize=8)
    ax.set_ylabel("ADP = area x cycles (M um^2 x cycles)")
    ax.set_title("Area-aware energy proxy per frame (lower is better)")
    ax.set_ylim(0, max(adp_vals) * 1.45)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS, "fig_lab2_pareto.png"), dpi=130)
    plt.close(fig)

    print(f"{'config':15s} {'meas':>6s} {'analytic':>8s} {'err%':>8s} {'naive':>6s} {'naiveErr%':>10s} {'util%':>6s} {'ADP(M)':>8s} {'pareto':>7s}")
    for r in rows:
        print(f"{r['config']:15s} {r['measured_cycles']:6.0f} {r['analytic_cycles']:8.0f} {r['analytic_err_pct']:+8.3f} "
              f"{r['naive_peak_cycles']:6d} {r['naive_err_pct']:+10.2f} {r['lane_utilization_pct']:6.1f} "
              f"{r['adp_area_x_cycles']/1e6:8.2f} {str(bool(r['on_pareto_front'])):>7s}")
    print(f"\nclosed-form recompute max |err| = {summary['analytic_max_abs_err_pct']:.3f}% (white-box, constructive)  |  naive error range = "
          f"[{summary['naive_underprediction_pct_range'][0]:.2f}%, {summary['naive_underprediction_pct_range'][1]:.2f}%]")
    print(f"Pareto front ({len(pareto)}): {pareto}")
    print(f"min ADP: {adp_best} ({adp[adp_best]/1e6:.2f}M) vs fastest {fastest} ({adp[fastest]/1e6:.2f}M)")


if __name__ == "__main__":
    main()
