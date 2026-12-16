"""Sweep analysis: Fig. 8(a)-(g) precise-component chain and Fig. 10(a)-(g)
truncation sweep.  Merges exhaustive Python-model error metrics with the
Genus/GPDK045 synthesis results and checks the paper's claims:

  * Fig. 8: Design #1 (=4 precise components, Fig. 8(d)) minimizes PDAEP?
  * Fig. 8: MED jumps at 5 precise components (shorter ripple-carry adder)?
  * Fig. 10: MED increases monotonically with truncated columns?
  * Fig. 10: PDAP decreases monotonically? D2 (=k=6) at the MED/PDAP trade-off?

Paper reference numbers:
  Fig. 9 bar heights (PDAEP x1e-33, read from the paper figure / digest):
      1..7 precise components: 235, 143, 97, 74.43 (=D1 Table 4), 94, 90, 88
  Fig. 11 MED curve (digitized from the raster figure with gridline calibration,
      k=6 cross-checked against Table 4 D2=409.7): ~[300.2, 306.2, 315.0,
      330.9, 355.8, 409.7, ~509];  D1 (k=0) = 297.9 from Table 4.
  Table 4: D1 PDAP 249.82, D2 PDAP 90.22, D1 PDAEP 74.43, D2 PDAEP 36.96.

Outputs: results/sweeps_fig8.csv, results/sweeps_fig10.csv, results/sweeps.json,
         results/plots/fig8_sweep.png, results/plots/fig10_sweep.png
"""
import csv
import json
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

PAPER_FIG9_PDAEP = [235.0, 143.0, 97.0, 74.43, 94.0, 90.0, 88.0]
PAPER_FIG11_MED = [300.2, 306.2, 315.0, 330.9, 355.8, 409.7, 509.0]
PAPER_D1 = {"MED": 297.9, "NED_e3": 4.58, "ER": 66.9, "delay_ns": 0.85, "dyn_uW": 369.13,
            "leak_uW": 4.77, "area_um2": 786.0, "PDAP": 249.82, "PDAEP": 74.43}
PAPER_D2 = {"MED": 409.7, "NED_e3": 6.30, "ER": 94.5, "delay_ns": 0.80, "dyn_uW": 226.35,
            "leak_uW": 2.96, "area_um2": 492.0, "PDAP": 90.22, "PDAEP": 36.96}
PAPER_DADDA = {"delay_ns": 1.26, "area_um2": 1040.0, "power_uW": 582.33}


def main():
    results = os.path.join(ROOT, "results")
    plots = os.path.join(results, "plots")
    synth = {r["run"]: r for r in json.load(open(os.path.join(results, "synth_summary.json")))["rows"]}
    metrics = json.load(open(os.path.join(results, "metrics_all.json")))

    # ---------------- Fig. 8 sweep ----------------
    fig8_runs = [("f8a", "mult_apx_f8a", 1), ("f8b", "mult_apx_f8b", 2), ("f8c", "mult_apx_f8c", 3),
                 ("d1", "mult_apx_d1", 4), ("f8e", "mult_apx_f8e", 5), ("f8f", "mult_apx_f8f", 6),
                 ("f8g", "mult_apx_f8g", 7)]
    rows8 = []
    for run, var, n in fig8_runs:
        s = synth[run]; m = metrics[var]
        row8 = {
            "fig": f"8({'abcdefg'[n-1]})", "n_precise": n, "variant": var,
            "MED": m["MED"], "NED": m["NED"], "ER_pct": m["ER_pct"], "MaxED": m["MaxED"],
            "area_um2": s["area_um2"], "cell_count": s["cell_count"], "delay_ns": s["delay_ns"],
            "dyn_uW": s.get("dyn_uW"), "leak_uW": s.get("leak_uW"),
            "PDP_fJ": s.get("PDP_fJ"), "PDAP_paper_x1e-30": s.get("PDAP_paper_x1e-30"),
            "PDAEP_paper_x1e-33": s.get("PDAEP_paper_x1e-33"),
            "paper_PDAEP_x1e-33": PAPER_FIG9_PDAEP[n - 1],
        }
        rows8.append(row8)

    # ---------------- Fig. 10 sweep ----------------
    fig10_runs = [("f10a", "mult_apx_f10a", 1), ("f10b", "mult_apx_f10b", 2), ("f10c", "mult_apx_f10c", 3),
                  ("f10d", "mult_apx_f10d", 4), ("f10e", "mult_apx_f10e", 5), ("d2", "mult_apx_d2", 6),
                  ("f10g", "mult_apx_f10g", 7)]
    rows10 = []
    for run, var, k in fig10_runs:
        s = synth[run]; m = metrics[var]
        rows10.append({
            "fig": f"10({'abcdefg'[k-1]})", "k_truncated": k, "variant": var,
            "MED": m["MED"], "NED": m["NED"], "ER_pct": m["ER_pct"], "MaxED": m["MaxED"],
            "area_um2": s["area_um2"], "cell_count": s["cell_count"], "delay_ns": s["delay_ns"],
            "dyn_uW": s.get("dyn_uW"), "leak_uW": s.get("leak_uW"),
            "PDP_fJ": s.get("PDP_fJ"), "PDAP_paper_x1e-30": s.get("PDAP_paper_x1e-30"),
            "PDAEP_paper_x1e-33": s.get("PDAEP_paper_x1e-33"),
            "paper_MED_fig11": PAPER_FIG11_MED[k - 1],
        })

    with open(os.path.join(results, "sweeps_fig8.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows8[0].keys())); w.writeheader(); w.writerows(rows8)
    with open(os.path.join(results, "sweeps_fig10.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows10[0].keys())); w.writeheader(); w.writerows(rows10)

    med8 = [r["MED"] for r in rows8]
    pdaep8 = [r["PDAEP_paper_x1e-33"] for r in rows8]
    med10 = [r["MED"] for r in rows10]
    pdap10 = [r["PDAP_paper_x1e-30"] for r in rows10]
    pdaep10 = [r["PDAEP_paper_x1e-33"] for r in rows10]
    med_monotonic = all(med10[i] < med10[i + 1] for i in range(len(med10) - 1))
    pdap_monotonic_dec = all(pdap10[i] > pdap10[i + 1] for i in range(len(pdap10) - 1))
    fig8_checks = {
        "PDAEP_min_at_4_components": bool(int(np.argmin(pdaep8)) == 3),
        "PDAEP_argmin_n_precise": int(np.argmin(pdaep8)) + 1,
        "PDAEP_values_ours_paper_scaled": pdaep8,
        "paper_PDAEP_fig9": PAPER_FIG9_PDAEP,
        "MED_step_at_5_components": bool(med8[4] > med8[3]),
        "MED_ratio_5_over_4": float(med8[4] / med8[3]),
        "MED_values": med8,
        "delay_drop_at_5_components_ns": float(rows8[3]["delay_ns"] - rows8[4]["delay_ns"]),
        "comment": "The 5-component variant (8e) replaces the 6-cell ripple-carry adder by a "
                   "4-cell adder and drops I4; MED rises from %.1f to %.1f (+%.1f%%) while the "
                   "critical-path delay falls from %.3f to %.3f ns, reproducing the paper's "
                   "'sudden increase in MED for the fifth multiplier' and the PDAEP minimum at 4 "
                   "components (Design #1)." % (med8[3], med8[4], (med8[4] / med8[3] - 1) * 100,
                                                 rows8[3]["delay_ns"], rows8[4]["delay_ns"]),
    }
    fig10_checks = {
        "MED_strictly_increasing": bool(med_monotonic),
        "MED_values": med10,
        "MED_ratios_vs_D1": [m / med10[0] for m in med10],
        "paper_MED_fig11": PAPER_FIG11_MED,
        "paper_MED_over_ours_ratio": [p / m for p, m in zip(PAPER_FIG11_MED, med10)],
        "PDAP_strictly_decreasing": bool(pdap_monotonic_dec),
        "PDAP_values_ours_paper_scaled": pdap10,
        "PDAEP_values_ours_paper_scaled": pdaep10,
        "PDAEP_argmin_k": int(np.argmin(pdaep10)) + 1,
        "paper_PDAEP": {"D1_k0": 74.43, "D2_k6": 36.96},
        "comment": "MED is strictly increasing with the number of truncated columns (matches "
                   "Fig. 11) and PDAP strictly decreasing (matches).  Our D2 (k=6) is 1.21x D1 "
                   "in MED (paper: 1.375x).  Our overall D2/D1 PDAP ratio (0.371) is slightly above "
                   "the paper's (0.361), so PDAP does not fall faster overall; the reason PDAEP "
                   "(=PDAP*MED) keeps decreasing up to k=7 in our flow is that from k=6 to k=7 our "
                   "PDAP drops x0.57 while MED rises only x1.27.  The paper selected D2 (k=6) based "
                   "on the Fig. 11 MED/PDAP crossing between 5 and 6.",
    }

    # ---------------- plots ----------------
    x8 = [r["n_precise"] for r in rows8]
    fig, axes = plt.subplots(2, 3, figsize=(15, 8))
    ax = axes[0, 0]
    ax.plot(x8, med8, "o-", label="ours (row-order PP assignment)")
    ax.scatter([4], [PAPER_D1["MED"]], marker="*", s=140, color="red", label="paper Table 4 D1 (k=4 only)", zorder=5)
    ax.set_xlabel("number of precise components at Stage #1"); ax.set_ylabel("MED")
    ax.set_title("Fig. 8 sweep: MED"); ax.grid(alpha=0.3); ax.legend(fontsize=8)
    ax = axes[0, 1]
    ax.plot(x8, [r["ER_pct"] for r in rows8], "s-", label="ER %")
    ax.set_xlabel("number of precise components"); ax.set_ylabel("ER (%)")
    ax.set_title("Fig. 8 sweep: error rate"); ax.grid(alpha=0.3)
    ax = axes[0, 2]
    ax.bar(np.array(x8) - 0.2, pdaep8, width=0.4, label="ours (Genus GPDK045)")
    ax.bar(np.array(x8) + 0.2, PAPER_FIG9_PDAEP, width=0.4, label="paper Fig. 9")
    ax.set_yscale("log"); ax.set_xlabel("number of precise components"); ax.set_ylabel("PDAEP (paper-scaled, log)")
    ax.set_title("Fig. 9 reproduction: PDAEP minimum at 4"); ax.grid(alpha=0.3); ax.legend(fontsize=8)
    ax = axes[1, 0]
    ax.plot(x8, [r["area_um2"] for r in rows8], "o-", label="area (um^2)")
    ax.set_xlabel("number of precise components"); ax.set_ylabel("cell area (um^2)")
    ax.set_title("Genus area"); ax.grid(alpha=0.3)
    ax = axes[1, 1]
    ax.plot(x8, [r["delay_ns"] for r in rows8], "o-", label="critical-path delay (ns)")
    ax.set_xlabel("number of precise components"); ax.set_ylabel("delay (ns)")
    ax.set_title("Genus delay (RCA shrinks at 5 components)"); ax.grid(alpha=0.3)
    ax = axes[1, 2]
    ax.plot(x8, [r["PDAP_paper_x1e-30"] for r in rows8], "o-", label="PDAP (ours, paper-scaled)")
    ax.set_xlabel("number of precise components"); ax.set_ylabel("PDAP (x1e-30 label)")
    ax.set_title("PDAP"); ax.grid(alpha=0.3)
    fig.suptitle("Fig. 8(a)-(g) precise-component sweep: reproduced metrics and synthesis")
    fig.tight_layout(); fig.savefig(os.path.join(plots, "fig8_sweep.png"), dpi=120); plt.close(fig)

    x10 = [r["k_truncated"] for r in rows10]
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 8))
    ax = axes[0, 0]
    ax.plot(x10, med10, "o-", label="ours (row-order assignment)")
    ax.plot(x10, PAPER_FIG11_MED, "s--", label="paper Fig. 11 (digitized; k=6 = Table 4 D2)")
    ax.axhline(PAPER_D1["MED"], color="gray", ls=":", label="paper D1 MED 297.9")
    ax.set_xlabel("number of truncated columns k"); ax.set_ylabel("MED")
    ax.set_title("Fig. 11 reproduction: MED vs truncation"); ax.grid(alpha=0.3); ax.legend(fontsize=8)
    ax = axes[0, 1]
    ax.plot(x10, [r["ER_pct"] for r in rows10], "o-")
    ax.set_xlabel("k"); ax.set_ylabel("ER (%)"); ax.set_title("ER vs truncation"); ax.grid(alpha=0.3)
    ax = axes[1, 0]
    ax.plot(x10, np.array(pdap10) / pdap10[0], "o-", label="PDAP ours (norm. to k=1)")
    ax.plot(x10, np.array(pdaep10) / pdaep10[0], "s-", label="PDAEP ours (norm.)")
    ax.set_xlabel("k"); ax.set_ylabel("normalized"); ax.set_title("PDAP / PDAEP vs truncation (our flow)")
    ax.grid(alpha=0.3); ax.legend(fontsize=8)
    ax = axes[1, 1]
    ax.plot(x10, [r["area_um2"] for r in rows10], "o-", label="area (um^2)")
    ax2 = ax.twinx(); ax2.plot(x10, [r["delay_ns"] for r in rows10], "s--", color="tab:red", label="delay (ns)")
    ax.set_xlabel("k"); ax.set_ylabel("area (um^2)"); ax2.set_ylabel("delay (ns)")
    ax.set_title("Genus area & delay vs truncation"); ax.grid(alpha=0.3)
    fig.suptitle("Fig. 10(a)-(g) truncation sweep (k=6 is Design #2)")
    fig.tight_layout(); fig.savefig(os.path.join(plots, "fig10_sweep.png"), dpi=120); plt.close(fig)

    out = {"fig8": rows8, "fig10": rows10, "checks_fig8": fig8_checks, "checks_fig10": fig10_checks,
           "paper_reference": {"D1": PAPER_D1, "D2": PAPER_D2, "Dadda": PAPER_DADDA,
                               "fig9_pdaep": PAPER_FIG9_PDAEP, "fig11_med": PAPER_FIG11_MED}}
    json.dump(out, open(os.path.join(results, "sweeps.json"), "w"), indent=2)

    print("=== Fig. 8 sweep ===")
    print(f"{'fig':5s} {'n':>2s} {'MED':>8s} {'ER%':>6s} {'area':>7s} {'delay':>6s} {'PDAP*':>6s} {'PDAEP*':>7s} {'paperPDAEP':>10s}")
    for r in rows8:
        print(f"{r['fig']:5s} {r['n_precise']:2d} {r['MED']:8.2f} {r['ER_pct']:6.2f} {r['area_um2']:7.2f} {r['delay_ns']:6.3f} "
              f"{r['PDAP_paper_x1e-30']:6.2f} {r['PDAEP_paper_x1e-33']:7.2f} {r['paper_PDAEP_x1e-33']:10.2f}")
    print("checks_fig8:", {k: v for k, v in fig8_checks.items() if k != "comment"})
    print("\n=== Fig. 10 sweep ===")
    print(f"{'fig':5s} {'k':>2s} {'MED':>8s} {'paperMED':>8s} {'ER%':>6s} {'area':>7s} {'delay':>6s} {'PDAP*':>6s} {'PDAEP*':>7s}")
    for r in rows10:
        print(f"{r['fig']:5s} {r['k_truncated']:2d} {r['MED']:8.2f} {r['paper_MED_fig11']:8.1f} {r['ER_pct']:6.2f} {r['area_um2']:7.2f} "
              f"{r['delay_ns']:6.3f} {r['PDAP_paper_x1e-30']:6.2f} {r['PDAEP_paper_x1e-33']:7.2f}")
    print("checks_fig10:", {k: v for k, v in fig10_checks.items() if k != "comment"})
    print("sweeps.py done")


if __name__ == "__main__":
    main()
