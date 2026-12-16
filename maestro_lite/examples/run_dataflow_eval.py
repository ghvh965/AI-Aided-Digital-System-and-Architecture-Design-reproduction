"""Tier-1/2 dataflow evaluation with the five MAESTRO Table 3 dataflows on
representative layer shapes (256 PEs, 32 GBps NoC, 16-bit data).

Run:  python examples/run_dataflow_eval.py     (from the maestro_lite root)

Outputs (results/):
  dataflow_eval.csv / dataflow_eval.json   all metrics per layer x dataflow
  adaptive_summary.csv                     per-operator best dataflow vs best static
  trend_comparison.json                    paper claim vs model result
  fig_reuse_factors.png                    activation / filter reuse bar charts
  fig_energy_breakdown.png                 normalized energy stacked bars (early/late)
  fig_runtime_energy.png                   runtime & normalized energy comparison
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

from maestro_lite.directives import table3_dataflows, TABLE3_ORDER  # noqa: E402
from maestro_lite.model import (  # noqa: E402
    Layer, HwConfig, evaluate_dataflow, algorithmic_max_reuse,
)
from maestro_lite.energy import DEFAULT_ENERGY, energy_breakdown  # noqa: E402

RESULTS = os.path.join(ROOT, "results")
os.makedirs(RESULTS, exist_ok=True)

# ---------------------------------------------------------------------------
# Layer shapes (ASSUMPTIONS: the paper does not tabulate layer shapes; these
# are standard external VGG16 / ResNet50 / MobileNetV2 shapes, valid conv)
# ---------------------------------------------------------------------------
LAYERS = [
    # paper Fig. 11 "Early layer": ResNet50 CONV1 (224x224x3, 7x7, stride 2, pad 3
    # -> padded input 230x230, output 112x112)
    ("early_r50c1", "early", Layer("ResNet50-CONV1-like", n=1, k=64, c=3, y=230, x=230, r=7, s=7, stride=2)),
    # paper Fig. 12 early layer: VGG16 CONV1 (224x224x3 -> 64, 3x3, stride 1)
    ("early_vgg16_c1", "early", Layer("VGG16-CONV1-like", n=1, k=64, c=3, y=224, x=224, r=3, s=3, stride=1)),
    # paper Fig. 11/12 "Late layer": VGG16 CONV13/11-like (14x14x512 -> 512, 3x3)
    ("late_vgg16_c11", "late", Layer("VGG16-CONV11-like", n=1, k=512, c=512, y=14, x=14, r=3, s=3, stride=1)),
    # point-wise 1x1: ResNet50 bottleneck 1x1 reduce (56x56x256 -> 64)
    ("pointwise_1x1", "pointwise", Layer("ResNet50-bottleneck-1x1-like", n=1, k=64, c=256, y=56, x=56, r=1, s=1, stride=1)),
    # depth-wise 3x3: MobileNetV2-like (112x112x32, K absent: weight/output coupled to C)
    ("depthwise_3x3", "depthwise", Layer("MobileNetV2-DW3x3-like", n=1, k=1, c=32, y=112, x=112, r=3, s=3, stride=1, depthwise=True)),
]

HW = HwConfig(num_pes=256, noc_bw_gbps=32.0, data_bytes=2, clock_ghz=1.0,
              macs_per_pe_per_cycle=1, noc_latency_cycles=10)

# Paper values read off Figure 11 / 12 plots (NOT printed numbers) -- see digest
PAPER_FIG11 = {
    # layer -> df -> (activation_reuse, filter_reuse, bw_gbps)  [plot read-off]
    "early": {
        "C-P": (2, 10000, 15), "X-P": (10, 20, 40), "YX-P": (10, 500, 20),
        "YR-P": (17, 7500, 5), "KC-P": (2.5, 500, 250),
    },
    "late": {
        "C-P": (2, 2, 185), "X-P": (15, 130, 130), "YX-P": (18, 150, 18),
        "YR-P": (45, 150, 3), "KC-P": (40, 150, 55),
    },
    "pointwise": {
        "C-P": (1.5, 15000, 70), "X-P": (1.5, 15000, 60), "YX-P": (1.5, 350, 260),
        "YR-P": (6, 13000, 12), "KC-P": (2.5, 8000, 280),
    },
    "depthwise": {
        "C-P": (1.5, 2, 190), "X-P": (7, 2, 20), "YX-P": (10, 2, 35),
        "YR-P": (12, 2, 8), "KC-P": (9, 2, 165),
    },
}
PAPER_FIG12 = {  # normalized energy (MAC energy of C-P = 1 unit basis) read off plot
    "early_vgg16_c1": {"C-P": 91, "X-P": 73, "YX-P": 80, "YR-P": 70, "KC-P": 47},
    "late_vgg16_c11": {"C-P": 910, "X-P": 580, "YX-P": 560, "YR-P": 340, "KC-P": 320},
}


def main():
    rows = []
    detail = {"hw": {"num_pes": HW.num_pes, "noc_bw_gbps": HW.noc_bw_gbps, "data_bytes": HW.data_bytes,
                     "clock_ghz": HW.clock_ghz, "macs_per_pe_per_cycle": HW.macs_per_pe_per_cycle,
                     "noc_latency_cycles": HW.noc_latency_cycles,
                     "spatial_multicast": HW.spatial_multicast, "spatial_reduction": HW.spatial_reduction},
              "energy_constants": {"e_mac": DEFAULT_ENERGY.e_mac, "e_l1_rd": DEFAULT_ENERGY.e_l1_rd,
                                   "e_l1_wr": DEFAULT_ENERGY.e_l1_wr, "e_l2_rd": DEFAULT_ENERGY.e_l2_rd,
                                   "e_l2_wr": DEFAULT_ENERGY.e_l2_wr, "note": DEFAULT_ENERGY.note},
              "layers": {}, "results": {}}

    for lid, op, layer in LAYERS:
        dirs = table3_dataflows(layer)
        amax = algorithmic_max_reuse(layer)
        detail["layers"][lid] = {
            "op_type": op, "name": layer.name, "N": layer.n, "K": layer.k, "C": layer.c,
            "Y": layer.y, "X": layer.x, "R": layer.r, "S": layer.s, "stride": layer.stride,
            "Y_out": layer.y_out, "X_out": layer.x_out, "depthwise": layer.depthwise,
            "macs_formula": layer.macs, "algorithmic_max_reuse": amax,
        }
        detail["results"][lid] = {}
        for name, dl in dirs:
            r = evaluate_dataflow(layer, dl, HW, name)
            e = energy_breakdown(r.counts(), DEFAULT_ENERGY)
            norm = {k: v / layer.macs for k, v in e.items()}  # C-P MAC energy = macs * E_mac
            row = {
                "layer": lid, "op_type": op, "dataflow": name,
                "macs": r.macs, "macs_formula": layer.macs,
                "macs_invariant_ok": abs(r.macs - layer.macs) < 1e-6 * layer.macs,
                "runtime_cycles": r.runtime_cycles,
                "steps": r.steps_total,
                "active_pes_per_cluster": r.active_pes,
                "occupancy": r.occupancy,
                "activation_reuse": r.act_reuse,
                "filter_reuse": r.filter_reuse,
                "noc_bw_req_gbps": r.bw_req_gbps, "noc_bw_used_gbps": r.bw_used_gbps,
                "l2_rd_input": r.l2_rd_input, "l2_rd_weight": r.l2_rd_weight,
                "l2_rd_sum": r.l2_rd_sum, "l2_wr_sum": r.l2_wr_sum,
                "l1_rd_input": r.l1_rd_input, "l1_rd_weight": r.l1_rd_weight, "l1_wr": r.l1_wr,
                "energy_mac_norm": norm["mac"], "energy_l1_rd_norm": norm["l1_rd"],
                "energy_l1_wr_norm": norm["l1_wr"], "energy_l2_rd_norm": norm["l2_rd"],
                "energy_l2_wr_norm": norm["l2_wr"], "energy_total_norm": norm["total"],
                "energy_total_mac_units": e["total"],
                "algo_max_act_reuse": amax["activation"], "algo_max_filter_reuse": amax["filter"],
            }
            rows.append(row)
            detail["results"][lid][name] = row

    # ---------------- CSV / JSON ------------------------------------------
    csv_path = os.path.join(RESULTS, "dataflow_eval.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # ---------------- adaptive vs static ----------------------------------
    by_op = {}
    for lid, op, layer in LAYERS:
        by_op.setdefault(op, []).append(lid)
    def pick_best(metric, layers_subset, minimize=True):
        best = None
        for lid in layers_subset:
            for name in TABLE3_ORDER:
                v = detail["results"][lid][name][metric]
                if best is None or (v < best[1] if minimize else v > best[1]):
                    best = (name, v)
        return best
    adaptive_rows = []
    best_static_rt = pick_best("runtime_cycles", [l[0] for l in LAYERS])
    best_static_en = pick_best("energy_total_norm", [l[0] for l in LAYERS])
    for op, lids in by_op.items():
        b_rt = pick_best("runtime_cycles", lids)
        b_en = pick_best("energy_total_norm", lids)
        adaptive_rows.append({
            "op_type": op, "layers": ",".join(lids),
            "best_runtime_dataflow": b_rt[0],
            "static_best_runtime": best_static_rt[1],
            "static_best_dataflow_for_runtime": best_static_rt[0],
            "adaptive_runtime": b_rt[1],
            "best_energy_dataflow": b_en[0],
            "static_best_energy": best_static_en[1],
            "static_best_dataflow_for_energy": best_static_en[0],
            "adaptive_energy": b_en[1],
        })
    with open(os.path.join(RESULTS, "adaptive_summary.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(adaptive_rows[0].keys()))
        w.writeheader()
        w.writerows(adaptive_rows)

    # equal-weight (per operator type) adaptive reduction
    ops = list(by_op.keys())
    def adaptive_gain(metric):
        static_total = sum(detail["results"][by_op[op][0]][best_static_for(metric)]["runtime_cycles" if metric == "rt" else "energy_total_norm"] for op in ops)
        adaptive_total = sum(min(detail["results"][by_op[op][0]][n]["runtime_cycles" if metric == "rt" else "energy_total_norm"] for n in TABLE3_ORDER) for op in ops)
        return 100.0 * (static_total - adaptive_total) / static_total, static_total, adaptive_total
    def best_static_for(metric):
        key = "runtime_cycles" if metric == "rt" else "energy_total_norm"
        sums = {n: sum(detail["results"][by_op[op][0]][n][key] for op in ops) for n in TABLE3_ORDER}
        return min(sums, key=sums.get)
    rt_gain, rt_s, rt_a = adaptive_gain("rt")
    en_gain, en_s, en_a = adaptive_gain("en")

    # ---------------- trend comparison -----------------------------------
    def vals(lid, df, metric):
        return detail["results"][lid][df][metric]
    comp = {}
    # (a) early-layer YR-P vs KC-P reuse ratios
    for lid in ("early_r50c1", "early_vgg16_c1"):
        comp[f"a_{lid}"] = {
            "act_reuse_YR-P": vals(lid, "YR-P", "activation_reuse"),
            "act_reuse_KC-P": vals(lid, "KC-P", "activation_reuse"),
            "act_ratio_YR_over_KC": vals(lid, "YR-P", "activation_reuse") / vals(lid, "KC-P", "activation_reuse"),
            "filter_reuse_YR-P": vals(lid, "YR-P", "filter_reuse"),
            "filter_reuse_KC-P": vals(lid, "KC-P", "filter_reuse"),
            "filter_ratio_YR_over_KC": vals(lid, "YR-P", "filter_reuse") / vals(lid, "KC-P", "filter_reuse"),
            "paper_act_ratio": 5.8, "paper_filter_ratio": 15.17,
        }
    # (b) late layer YR-P vs KC-P difference
    comp["b_late_vgg16_c11"] = {
        "act_reuse_YR-P": vals("late_vgg16_c11", "YR-P", "activation_reuse"),
        "act_reuse_KC-P": vals("late_vgg16_c11", "KC-P", "activation_reuse"),
        "act_rel_diff_pct": 100.0 * (vals("late_vgg16_c11", "YR-P", "activation_reuse") - vals("late_vgg16_c11", "KC-P", "activation_reuse")) / vals("late_vgg16_c11", "KC-P", "activation_reuse"),
        "filter_reuse_YR-P": vals("late_vgg16_c11", "YR-P", "filter_reuse"),
        "filter_reuse_KC-P": vals("late_vgg16_c11", "KC-P", "filter_reuse"),
        "filter_rel_diff_pct": 100.0 * (vals("late_vgg16_c11", "YR-P", "filter_reuse") - vals("late_vgg16_c11", "KC-P", "filter_reuse")) / vals("late_vgg16_c11", "KC-P", "filter_reuse"),
        "paper_claim": "difference < 11%",
    }
    # (c) NoC BW ordering per layer
    comp["c_bw_ranking"] = {}
    for lid, op, layer in LAYERS:
        order = sorted(TABLE3_ORDER, key=lambda n: -vals(lid, n, "noc_bw_req_gbps"))
        comp["c_bw_ranking"][lid] = {
            "ranking_high_to_low": order,
            "gbps": {n: vals(lid, n, "noc_bw_req_gbps") for n in TABLE3_ORDER},
            "YR-P_is_lowest": order[-1] == "YR-P",
            "paper_readoff_gbps": {n: PAPER_FIG11[op][n][2] for n in TABLE3_ORDER},
        }
    # (d) energy breakdown: dominance of L2 accesses and C-P highest
    comp["d_energy"] = {}
    for lid in ("early_vgg16_c1", "late_vgg16_c11"):
        d = {}
        for n in TABLE3_ORDER:
            r = detail["results"][lid][n]
            l2_share = (r["energy_l2_rd_norm"] + r["energy_l2_wr_norm"]) / r["energy_total_norm"]
            d[n] = {"total_norm": r["energy_total_norm"], "l2_share": l2_share,
                    "l2_rd_norm": r["energy_l2_rd_norm"], "l2_wr_norm": r["energy_l2_wr_norm"],
                    "l1_rd_norm": r["energy_l1_rd_norm"], "l1_wr_norm": r["energy_l1_wr_norm"],
                    "mac_norm": r["energy_mac_norm"],
                    "paper_readoff_total": PAPER_FIG12[lid][n]}
        lowest = min(d, key=lambda n: d[n]["total_norm"])
        highest = max(d, key=lambda n: d[n]["total_norm"])
        comp["d_energy"][lid] = {"per_dataflow": d, "lowest_energy": lowest, "highest_energy": highest,
                                 "C-P_is_highest": highest == "C-P",
                                 "KC-P_or_YR-P_lowest": lowest in ("KC-P", "YR-P")}
    comp["d_adaptive"] = {
        "equal_weight_op_types": ops,
        "static_best_runtime_dataflow": best_static_for("rt"),
        "static_best_energy_dataflow": best_static_for("en"),
        "adaptive_runtime_reduction_pct_vs_best_static": rt_gain,
        "adaptive_energy_reduction_pct_vs_best_static": en_gain,
        "paper_claim": "37% runtime and 10% energy reduction",
        "note": "equal weight per operator type (early/late/pointwise/depthwise), one representative layer each",
    }
    detail["trend_comparison"] = comp
    with open(os.path.join(RESULTS, "dataflow_eval.json"), "w", encoding="utf-8") as fh:
        json.dump(detail, fh, indent=2)
    with open(os.path.join(RESULTS, "trend_comparison.json"), "w", encoding="utf-8") as fh:
        json.dump(comp, fh, indent=2)

    # ---------------- plots ----------------------------------------------
    df_colors = {"C-P": "#4C72B0", "X-P": "#DD8452", "YX-P": "#55A868", "YR-P": "#C44E52", "KC-P": "#8172B3"}
    lids_all = [l[0] for l in LAYERS]

    # reuse factors
    fig, axes = plt.subplots(2, len(lids_all), figsize=(4.2 * len(lids_all), 7.2), squeeze=False)
    for j, (lid, op, layer) in enumerate(LAYERS):
        for i, (metric, title) in enumerate((("activation_reuse", "Activation Reuse Factor"),
                                              ("filter_reuse", "Filter Reuse Factor"))):
            ax = axes[i][j]
            xs = np.arange(len(TABLE3_ORDER))
            ys = [vals(lid, n, metric) for n in TABLE3_ORDER]
            ax.bar(xs, ys, color=[df_colors[n] for n in TABLE3_ORDER])
            amax = detail["layers"][lid]["algorithmic_max_reuse"]["activation" if i == 0 else "filter"]
            ax.axhline(amax, ls="--", color="k", lw=1)
            ax.text(len(TABLE3_ORDER) - 0.5, amax, " A (algo max)", va="bottom", ha="right", fontsize=7)
            ax.set_yscale("log")
            ax.set_xticks(xs)
            ax.set_xticklabels(TABLE3_ORDER, fontsize=8)
            ax.set_title(f"{lid}\n{title}", fontsize=9)
            ax.grid(axis="y", alpha=0.3)
            if j == 0:
                ax.set_ylabel("local accesses per L2 fetch (log)")
    fig.suptitle("maestro_lite: reuse factors (256 PEs, 32 GBps, 16-bit) - compare paper Fig. 11", fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(os.path.join(RESULTS, "fig_reuse_factors.png"), dpi=130)
    plt.close(fig)

    # energy breakdown
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.0))
    comps = [("energy_mac_norm", "MAC", "#4C72B0"), ("energy_l1_rd_norm", "L1 Read", "#DD8452"),
             ("energy_l1_wr_norm", "L1 Write", "#55A868"), ("energy_l2_rd_norm", "L2 Read", "#C44E52"),
             ("energy_l2_wr_norm", "L2 Write", "#8172B3")]
    for ax, lid in zip(axes, ("early_vgg16_c1", "late_vgg16_c11")):
        xs = np.arange(len(TABLE3_ORDER))
        bottom = np.zeros(len(TABLE3_ORDER))
        for key, label, col in comps:
            ys = np.array([vals(lid, n, key) for n in TABLE3_ORDER])
            ax.bar(xs, ys, bottom=bottom, label=label, color=col)
            bottom += ys
        for k, n in enumerate(TABLE3_ORDER):
            ax.text(k, bottom[k], f"{bottom[k]:.1f}\n(paper~{PAPER_FIG12[lid][n]})",
                    ha="center", va="bottom", fontsize=7)
        ax.set_xticks(xs)
        ax.set_xticklabels(TABLE3_ORDER)
        ax.set_ylabel("Normalized Energy (x C-P MAC energy)")
        ax.set_title(f"{lid} (y-lim scaled to model; paper read-offs in labels)")
        ax.set_ylim(0, max(bottom) * 1.25)
        ax.grid(axis="y", alpha=0.3)
    axes[0].legend(fontsize=8, loc="upper left")
    fig.suptitle("maestro_lite: energy breakdown - compare paper Fig. 12", fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(os.path.join(RESULTS, "fig_energy_breakdown.png"), dpi=130)
    plt.close(fig)

    # runtime & energy comparison
    fig, axes = plt.subplots(2, len(lids_all), figsize=(4.2 * len(lids_all), 6.6), squeeze=False)
    for j, (lid, op, layer) in enumerate(LAYERS):
        xs = np.arange(len(TABLE3_ORDER))
        ax = axes[0][j]
        ax.bar(xs, [vals(lid, n, "runtime_cycles") for n in TABLE3_ORDER],
               color=[df_colors[n] for n in TABLE3_ORDER])
        ax.set_yscale("log")
        ax.set_xticks(xs); ax.set_xticklabels(TABLE3_ORDER, fontsize=8)
        ax.set_title(f"{lid}\nruntime (cycles, log)", fontsize=9)
        ax.grid(axis="y", alpha=0.3)
        if j == 0:
            ax.set_ylabel("cycles")
        ax = axes[1][j]
        ax.bar(xs, [vals(lid, n, "energy_total_norm") for n in TABLE3_ORDER],
               color=[df_colors[n] for n in TABLE3_ORDER])
        ax.set_xticks(xs); ax.set_xticklabels(TABLE3_ORDER, fontsize=8)
        ax.set_title("normalized energy", fontsize=9)
        ax.grid(axis="y", alpha=0.3)
        if j == 0:
            ax.set_ylabel("x C-P MAC energy")
    fig.suptitle("maestro_lite: runtime and normalized energy per operator type (256 PEs, 32 GBps)", fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(os.path.join(RESULTS, "fig_runtime_energy.png"), dpi=130)
    plt.close(fig)

    # ---------------- console summary -----------------------------------
    print(f"{'layer':16s} {'df':5s} {'inv':4s} {'act':>9s} {'filt':>9s} {'bw':>7s} {'rt':>11s} {'E_norm':>7s}")
    for r in rows:
        print(f"{r['layer']:16s} {r['dataflow']:5s} {str(r['macs_invariant_ok'])[0]:4s} "
              f"{r['activation_reuse']:9.2f} {r['filter_reuse']:9.1f} {r['noc_bw_req_gbps']:7.1f} "
              f"{r['runtime_cycles']:11.1f} {r['energy_total_norm']:7.2f}")
    print("\nTrend (a) early reuse ratios YR-P / KC-P vs paper 5.8x act, 15.17x filter:")
    for lid in ("early_r50c1", "early_vgg16_c1"):
        c = comp[f"a_{lid}"]
        print(f"  {lid}: act {c['act_ratio_YR_over_KC']:.2f}x, filter {c['filter_ratio_YR_over_KC']:.3f}x")
    c = comp["b_late_vgg16_c11"]
    print(f"Trend (b) late YR vs KC: act diff {c['act_rel_diff_pct']:+.1f}%, filter diff {c['filter_rel_diff_pct']:+.1f}% (paper <11%)")
    print("Trend (c) BW ranking high->low:")
    for lid in lids_all:
        print(f"  {lid}: {comp['c_bw_ranking'][lid]['ranking_high_to_low']}")
    print("Trend (d) energy:")
    for lid in ("early_vgg16_c1", "late_vgg16_c11"):
        e = comp["d_energy"][lid]
        print(f"  {lid}: C-P highest={e['C-P_is_highest']} lowest={e['lowest_energy']} "
              f"L2 shares: " + ", ".join(f"{n}={e['per_dataflow'][n]['l2_share']:.2f}" for n in TABLE3_ORDER))
    print(f"Adaptive vs best static (equal weight per op type): runtime -{rt_gain:.1f}% "
          f"(static {best_static_for('rt')}), energy -{en_gain:.1f}% (static {best_static_for('en')})")


if __name__ == "__main__":
    main()
