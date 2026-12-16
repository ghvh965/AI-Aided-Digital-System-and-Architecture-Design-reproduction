"""Exhaustive error metrics for the Karimi et al. multipliers (all 65536 pairs).

Outputs under results/:
  metrics_all.json      : full metric record per variant
  ed_hist_d1_d2.csv     : error-distance histogram for Design #1 / #2
  ed_map_<variant>.npy  : 256x256 |ED(a,b)| matrices for D1 / D2
  plots/fig_heatmap_ED_D1_D2.png, plots/fig_error_hist.png, plots/fig_operand_profile.png
"""
import json
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import mult_model as mm

MAX_ERR_DEN = 255 * 255  # 65025


def variant_netlists():
    out = {}
    out["mult_apx_d1"] = mm.build_design1()
    out["mult_apx_d2"] = mm.build_design2()
    for i, lab in enumerate("abcdefg"):
        if i == 3:
            continue
        out[f"mult_apx_f8{lab}"] = mm.build_fig8(i)
    for k in range(1, 8):
        if k == 6:
            continue
        out[f"mult_apx_f10{'abcdefg'[k-1]}"] = mm.build_fig10(k)
    return out


def _corr(x, y):
    if np.std(x) == 0 or np.std(y) == 0:
        return 0.0
    return float(np.corrcoef(x, y)[0, 1])


def compute_metrics(ed, a, b):
    """ed = exact - approx (signed), arrays length 65536."""
    absed = np.abs(ed)
    n = len(ed)
    A = a.astype(np.int64)
    B = b.astype(np.int64)
    prod = A * B
    rec = {
        "n_pairs": int(n),
        "MED": float(absed.mean()),
        "NED": float(absed.mean() / MAX_ERR_DEN),
        "ER_pct": float((ed != 0).mean() * 100.0),
        "MaxED": int(absed.max()),
        "mean_signed_error": float(ed.mean()),
        "min_signed_error": int(ed.min()),
        "max_signed_error": int(ed.max()),
        "n_negative": int((ed < 0).sum()),
        "n_positive": int((ed > 0).sum()),
        "n_zero": int((ed == 0).sum()),
        "fraction_negative_pct": float((ed < 0).mean() * 100.0),
        "fraction_underestimate_pct": float((ed > 0).mean() * 100.0),
        "fraction_overestimate_pct": float((ed < 0).mean() * 100.0),
        "std_signed_error": float(ed.std()),
        "rms_error": float(np.sqrt((ed.astype(np.float64) ** 2).mean())),
        "median_abs_error": float(np.median(absed)),
        "mean_abs_error_given_error": float(absed[ed != 0].mean()) if (ed != 0).any() else 0.0,
        # correlation between |ED| and operand magnitudes
        "corr_absED_A": _corr(absed, A),
        "corr_absED_B": _corr(absed, B),
        "corr_absED_product": _corr(absed, prod),
        "corr_absED_min": _corr(absed, np.minimum(A, B)),
        "corr_absED_max": _corr(absed, np.maximum(A, B)),
    }
    # operand-magnitude binned MED (8 bins of 32 values each), by max(A,B)
    maxab = np.maximum(A, B)
    bins = [(0, 31), (32, 63), (64, 95), (96, 127), (128, 159), (160, 191), (192, 223), (224, 255)]
    rec["MED_by_max_operand"] = {}
    rec["ER_by_max_operand"] = {}
    for lo, hi in bins:
        m = (maxab >= lo) & (maxab <= hi)
        rec["MED_by_max_operand"][f"{lo}-{hi}"] = float(absed[m].mean())
        rec["ER_by_max_operand"][f"{lo}-{hi}"] = float((ed[m] != 0).mean() * 100.0)
    # small-operand restricted metrics (Gaussian kernel taps are in 1..41)
    for lim in (15, 41, 63, 127):
        m = (A <= lim) & (B <= lim)
        rec[f"MED_small_0_{lim}"] = float(absed[m].mean())
        rec[f"ER_small_0_{lim}_pct"] = float((ed[m] != 0).mean() * 100.0)
        rec[f"MED_small_nonzero_1_{lim}"] = float(absed[m & (A > 0) & (B > 0)].mean())
    # kernel-weighted small-operand metric: taps G (25 entries, sum 273) x uniform pixel 0..255
    G = np.array([[1, 4, 7, 4, 1], [4, 16, 26, 16, 4], [7, 26, 41, 26, 7],
                  [4, 16, 26, 16, 4], [1, 4, 7, 4, 1]], dtype=np.float64)
    taps = G.reshape(-1)
    # |ED| matrix 256x256 indexed [a,b]
    M = absed.reshape(256, 256).T  # reshape index a|b<<8 -> [b,a] -> transpose to [a,b]
    edm = ed.reshape(256, 256).T
    kw = 0.0
    kw_er = 0.0
    for t in taps:
        ti = int(t)
        # |ED(t, pixel)| but taps > 41 still in 0..255; use tap as operand a, pixel as b
        row = M[ti, :]
        kw += t * row.mean()
        kw_er += t * (edm[ti, :] != 0).mean() * 100.0
    rec["kernel_weighted_MED"] = float(kw / taps.sum())
    rec["kernel_weighted_ER_pct"] = float(kw_er / taps.sum())
    # same but pixel only 0..255 asymmetric small operand in 1..41
    m_small = (A <= 41) & (B <= 41)
    rec["kernel_tap_only_MED"] = float(sum(t * M[int(t), :].mean() for t in taps) / taps.sum())
    return rec


def main():
    a, b, Ab, Bb = mm.build_inputs()
    exact = a.astype(np.int64) * b.astype(np.int64)
    variants = variant_netlists()
    allrec = {}
    ed_arrays = {}
    for name, nl in variants.items():
        F = mm.simulate(nl, Ab, Bb)
        approx = mm.outputs_to_array(F).astype(np.int64)
        ed = exact - approx
        ed_arrays[name] = ed
        rec = compute_metrics(ed, a, b)
        allrec[name] = rec
    # Dadda exact reference
    ed0 = np.zeros(65536, dtype=np.int64)
    allrec["mult_dadda_exact_8"] = compute_metrics(ed0, a, b)

    results = os.path.join(ROOT, "results")
    plots = os.path.join(results, "plots")
    os.makedirs(plots, exist_ok=True)
    json.dump(allrec, open(os.path.join(results, "metrics_all.json"), "w"), indent=2)

    print(f"{'variant':16s} {'MED':>8s} {'NED e-3':>8s} {'ER%':>7s} {'MaxED':>6s} {'neg%':>6s} {'kW-MED':>7s} {'MED<=41':>8s} {'corr|ED|*A':>10s}")
    for name in ["mult_apx_d1", "mult_apx_d2"] + [k for k in variants if k not in ("mult_apx_d1", "mult_apx_d2")]:
        r = allrec[name]
        print(f"{name:16s} {r['MED']:8.2f} {r['NED']*1e3:8.3f} {r['ER_pct']:7.2f} {r['MaxED']:6d} "
              f"{r['fraction_negative_pct']:6.1f} {r['kernel_weighted_MED']:7.2f} {r['MED_small_0_41']:8.2f} {r['corr_absED_A']:10.3f}")

    # 256x256 ED matrices for D1 / D2
    for name in ["mult_apx_d1", "mult_apx_d2"]:
        M = np.abs(ed_arrays[name]).reshape(256, 256).T.astype(np.int32)
        np.save(os.path.join(results, f"ed_map_{name}.npy"), M)

    # histogram CSV
    with open(os.path.join(results, "ed_hist_d1_d2.csv"), "w", encoding="utf-8") as fh:
        fh.write("ED,count_d1,count_d2\n")
        allvals = sorted(set(np.unique(ed_arrays["mult_apx_d1"]).tolist()) | set(np.unique(ed_arrays["mult_apx_d2"]).tolist()))
        c1 = dict(zip(*np.unique(ed_arrays["mult_apx_d1"], return_counts=True)))
        c2 = dict(zip(*np.unique(ed_arrays["mult_apx_d2"], return_counts=True)))
        for v in allvals:
            fh.write(f"{v},{int(c1.get(v, 0))},{int(c2.get(v, 0))}\n")

    # ---------- plots ----------
    # 1) ED heatmaps 256x256 (D1, D2) with shared log-ish scale
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.6))
    for ax, name, title in [(axes[0], "mult_apx_d1", "(a) Design #1 |ED(a,b)|"),
                            (axes[1], "mult_apx_d2", "(b) Design #2 |ED(a,b)|")]:
        M = np.abs(ed_arrays[name]).reshape(256, 256).T
        im = ax.imshow(M, origin="lower", aspect="auto", cmap="inferno", vmin=0, vmax=1500)
        ax.set_xlabel("operand a (0..255)"); ax.set_ylabel("operand b (0..255)")
        ax.set_title(title)
        plt.colorbar(im, ax=ax, fraction=0.046, label="|ED| (clipped at 1500)")
    fig.suptitle("Karimi et al. 256x256 error-distance maps (small operands at left/bottom borders)")
    fig.tight_layout()
    fig.savefig(os.path.join(plots, "fig_heatmap_ED_D1_D2.png"), dpi=130)
    plt.close(fig)

    # 2) error histogram (signed ED, nonzero, up to 99th percentile)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for name, lab in [("mult_apx_d1", "Design #1"), ("mult_apx_d2", "Design #2")]:
        ed = ed_arrays[name]
        e = ed[ed != 0]
        ax.hist(e, bins=120, alpha=0.55, label=f"{lab} (all ED<=0, mean={ed.mean():.1f})", density=True)
    ax.set_xlabel("signed ED = exact - approx (product LSBs)")
    ax.set_ylabel("density")
    ax.set_title("Signed error-distance distribution (all errors are underestimates)")
    ax.legend(); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(plots, "fig_error_hist.png"), dpi=130); plt.close(fig)

    # 3) operand-magnitude profile: MED vs max(A,B) bin for D1/D2 (+ f8a, f10g)
    fig, ax = plt.subplots(figsize=(9, 4.5))
    labels = [k for k in allrec["mult_apx_d1"]["MED_by_max_operand"].keys()]
    x = np.arange(len(labels))
    for name, mk in [("mult_apx_d1", "o-"), ("mult_apx_d2", "s-"), ("mult_apx_f8a", "^--"), ("mult_apx_f10a", "v--")]:
        vals = [allrec[name]["MED_by_max_operand"][k] for k in labels]
        ax.plot(x, vals, mk, label=name)
    ax.set_xticks(x); ax.set_xticklabels(labels, rotation=30)
    ax.set_xlabel("max(a,b) bin"); ax.set_ylabel("MED within bin")
    ax.set_title("MED vs operand magnitude")
    ax.legend(); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(plots, "fig_operand_profile.png"), dpi=130); plt.close(fig)
    print("metrics.py done")


if __name__ == "__main__":
    main()
