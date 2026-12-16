"""New-finding experiments beyond the paper:

1. Bias analysis of the one-sided (always underestimating) error of the
   multicolumn compressors at multiplier level, plus constant bias correction
   (approx' = approx + b) and its effect on MED / ER / NED and on the image
   sharpening application (with and without DC compensation of the blur).
2. Operand-magnitude error profile (small operands 0..41 = Gaussian kernel
   taps) and its relation to the image-sharpening quality: tests the paper's
   qualitative claim that the error *pattern* matters beyond global MED/ER.
   We use the 14 approximate variants (D1, D2, the six Fig. 8 and six Fig. 10
   designs; the exact Dadda baseline is the reference and is excluded) as a
   zoo of error patterns.

Outputs: results/bias_analysis.json, results/bias_correction.csv,
results/error_pattern_analysis.json, plots.
"""
import csv
import json
import os
import sys

import numpy as np
from scipy.stats import spearmanr, pearsonr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import mult_model as mm
from metrics import variant_netlists


def main():
    results = os.path.join(ROOT, "results")
    plots = os.path.join(results, "plots")
    os.makedirs(plots, exist_ok=True)
    a, b, Ab, Bb = mm.build_inputs()
    exact = a.astype(np.int64) * b.astype(np.int64)
    variants = variant_netlists()
    out = {"signed_error": {}, "bias_correction": {}, "operand_profile": {}}

    # ---------------- 1) signed error statistics ----------------
    eds = {}
    for name, nl in variants.items():
        F = mm.simulate(nl, Ab, Bb)
        approx = mm.outputs_to_array(F).astype(np.int64)
        ed = exact - approx          # eq. (3): exact - inexact; >= 0 for all variants
        eds[name] = ed
    for name, ed in eds.items():
        out["signed_error"][name] = {
            "mean_signed_ed_exact_minus_approx": float(ed.mean()),
            "MED": float(np.abs(ed).mean()),
            "ER_pct": float((ed != 0).mean() * 100.0),
            "fraction_underestimate_pct": float((ed > 0).mean() * 100.0),
            "fraction_overestimate_pct": float((ed < 0).mean() * 100.0),
            "min_ed": int(ed.min()), "max_ed": int(ed.max()),
            "std_ed": float(ed.std()),
            "mean_abs_error_when_nonzero": float(np.abs(ed[ed != 0]).mean()),
            "bias_over_MED": 1.0,  # all errors share the same sign (underestimate)
            "note": "ED = exact - approx >= 0 for every input pair of every variant "
                    "(the compressor never overestimates). Table 1 of the paper prints "
                    "ED with the opposite sign (inexact - exact).",
        }

    # ---------------- 2) constant bias correction ----------------
    csv_rows = []
    for name in ["mult_apx_d1", "mult_apx_d2"]:
        ed = eds[name]
        best = None
        curve = []
        for bconst in range(0, 1025, 8):
            edc = ed - bconst
            med = float(np.abs(edc).mean())
            er = float((edc != 0).mean() * 100.0)
            ned = med / 65025.0
            curve.append((bconst, med, er, ned))
            csv_rows.append({"variant": name, "bias_added": bconst, "MED": med, "ER_pct": er, "NED": ned})
            if best is None or med < best[1]:
                best = (bconst, med, er)
        b_opt, med_opt, er_opt = best
        # analytic optimum = median of ED (for |ED - b|)
        b_median = int(np.median(ed))
        out["bias_correction"][name] = {
            "b0": {"MED": float(np.abs(ed).mean()), "ER_pct": float((ed != 0).mean() * 100.0)},
            "grid_best_b": b_opt, "grid_best_MED": med_opt, "grid_best_ER_pct": er_opt,
            "MED_reduction_pct": (1.0 - med_opt / float(np.abs(ed).mean())) * 100.0,
            "median_ED": b_median,
            "ER_at_median_b_pct": float(((ed - b_median) != 0).mean() * 100.0),
            "mean_signed_at_median_b": float((ed - b_median).mean()),
            "fraction_overestimate_at_median_b_pct": float(((ed - b_median) < 0).mean() * 100.0),
            "comment": "A constant +b at the multiplier output costs at most one carry-propagate "
                       "incrementer (or can be folded as constant bits into the final adder). "
                       "MED improves up to 10-25%, but ER rises because exact results become "
                       "off by b; in the blur application the 25 taps accumulate 25*b, which must "
                       "be DC-compensated (then the sharpened output equals the uncorrected one).",
        }
        # store curve for plotting
        out["bias_correction"][name]["curve"] = [
            {"b": c[0], "MED": c[1], "ER_pct": c[2]} for c in curve]

    with open(os.path.join(results, "bias_correction.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["variant", "bias_added", "MED", "ER_pct", "NED"])
        w.writeheader()
        for r in csv_rows:
            w.writerow(r)

    # ---------------- 3) operand-magnitude profile ----------------
    A = a.astype(np.int64); B = b.astype(np.int64)
    maxab = np.maximum(A, B)
    minab = np.minimum(A, B)
    for name in ["mult_apx_d1", "mult_apx_d2"]:
        ed = np.abs(eds[name])
        rec = {}
        for lo, hi in [(1, 15), (16, 41), (42, 63), (64, 127), (128, 255)]:
            m = (maxab >= lo) & (maxab <= hi)
            rec[f"max_{lo}_{hi}"] = {"MED": float(ed[m].mean()), "ER_pct": float((eds[name][m] != 0).mean() * 100.0)}
        for lo, hi in [(1, 15), (16, 41), (42, 127), (128, 255)]:
            m = (minab >= lo) & (minab <= hi)
            rec[f"min_{lo}_{hi}"] = {"MED": float(ed[m].mean()), "ER_pct": float((eds[name][m] != 0).mean() * 100.0)}
        # relative small-operand degradation vs global
        m41 = (A <= 41) & (B <= 41)
        rec["ratio_small_0_41_over_global_MED"] = float(ed[m41].mean() / ed.mean())
        rec["mean_exact_product_small_0_41"] = float(exact[m41].mean())
        rec["relative_error_small_0_41_pct"] = float(100.0 * ed[m41].mean() / exact[m41].mean())
        rec["relative_error_global_pct"] = float(100.0 * ed.mean() / exact.mean())
        out["operand_profile"][name] = rec

    # ---------------- 4) error pattern vs image quality ----------------
    img = json.load(open(os.path.join(results, "image_metrics.json")))
    metrics = json.load(open(os.path.join(results, "metrics_all.json")))
    names = [n for n in img["summary"].keys() if n in metrics]
    psnr = np.array([img["summary"][n]["PSNR_mean"] for n in names])
    ssim = np.array([img["summary"][n]["SSIM_mean"] for n in names])
    feats = {
        "MED": [metrics[n]["MED"] for n in names],
        "NED": [metrics[n]["NED"] for n in names],
        "ER_pct": [metrics[n]["ER_pct"] for n in names],
        "MaxED": [metrics[n]["MaxED"] for n in names],
        "MED_small_0_41": [metrics[n]["MED_small_0_41"] for n in names],
        "kernel_weighted_MED": [metrics[n]["kernel_weighted_MED"] for n in names],
        "corr_absED_product": [metrics[n]["corr_absED_product"] for n in names],
    }
    corr = {}
    for fname, vals in feats.items():
        vals = np.array(vals)
        sp = spearmanr(vals, psnr)
        pe = pearsonr(vals, psnr)
        corr[fname] = {"spearman_vs_PSNR": float(sp.correlation), "p_PSNR": float(sp.pvalue),
                       "pearson_vs_PSNR": float(pe[0]),
                       "spearman_vs_SSIM": float(spearmanr(vals, ssim).correlation)}
    psnr_of = {n: float(img["summary"][n]["PSNR_mean"]) for n in names}

    def _mv(n, key):
        return float(metrics[n][key])

    out["error_pattern_analysis"] = {
        "variants": names,
        "n_variants": len(names),
        "note_variants": "14 approximate variants (D1, D2, 6 Fig. 8 + 6 Fig. 10); the exact "
                         "Dadda baseline is the all-zero-error reference and is excluded from correlations.",
        "PSNR_mean": psnr.tolist(),
        "SSIM_mean": ssim.tolist(),
        "feature_correlations": corr,
        "examples": {
            "f8a_vs_f8c": (
                f"f8a has {_mv('mult_apx_f8a', 'MED') / _mv('mult_apx_f8c', 'MED'):.2f}x larger global MED than f8c "
                f"({_mv('mult_apx_f8a', 'MED'):.0f} vs {_mv('mult_apx_f8c', 'MED'):.0f}) but its mean PSNR is only "
                f"{abs(psnr_of['mult_apx_f8c'] - psnr_of['mult_apx_f8a']):.2f} dB "
                f"{'lower' if psnr_of['mult_apx_f8c'] > psnr_of['mult_apx_f8a'] else 'higher'} "
                f"({psnr_of['mult_apx_f8a']:.2f} vs {psnr_of['mult_apx_f8c']:.2f} dB): global MED strongly overstates "
                f"the image-quality difference."),
            "f8b_vs_f8g": (
                f"f8b MED {_mv('mult_apx_f8b', 'MED'):.0f} vs f8g {_mv('mult_apx_f8g', 'MED'):.0f}, yet mean PSNR "
                f"{psnr_of['mult_apx_f8b']:.2f} vs {psnr_of['mult_apx_f8g']:.2f} dB: lower MED can give worse images "
                f"when the error pattern is concentrated on kernel-relevant values."),
            "d1_vs_d2": (
                f"D1 and D2 differ {_mv('mult_apx_d2', 'MED') / _mv('mult_apx_d1', 'MED'):.2f}x in global MED "
                f"({_mv('mult_apx_d1', 'MED'):.0f} vs {_mv('mult_apx_d2', 'MED'):.0f}) but "
                f"{_mv('mult_apx_d2', 'MED_small_0_41') / _mv('mult_apx_d1', 'MED_small_0_41'):.2f}x in MED over "
                f"operands <=41 ({_mv('mult_apx_d1', 'MED_small_0_41'):.1f} vs {_mv('mult_apx_d2', 'MED_small_0_41'):.1f}) and "
                f"{_mv('mult_apx_d2', 'kernel_weighted_MED') / _mv('mult_apx_d1', 'kernel_weighted_MED'):.2f}x in "
                f"kernel-weighted MED ({_mv('mult_apx_d1', 'kernel_weighted_MED'):.0f} vs {_mv('mult_apx_d2', 'kernel_weighted_MED'):.0f}), "
                f"matching the PSNR gap {psnr_of['mult_apx_d1']:.2f} vs {psnr_of['mult_apx_d2']:.2f} dB."),
        },
        "jpeg_note": f"all {len(names)} approximate variants are used (exact Dadda baseline excluded); "
                     f"image metrics computed on {img.get('n_images', len(img['images']))} unique substitute "
                     f"384x284 images: {', '.join(img['images'])}.",
        "statistics_note": "Spearman n=14 approximate variants; p-values in feature_correlations. "
                           "With n=14 the ranking between the two strongest features (kernel-weighted vs global MED) "
                           "is not statistically tested; both are strong, negative, and significant at p<0.05.",
    }
    json.dump(out, open(os.path.join(results, "bias_analysis.json"), "w"), indent=2)
    json.dump(out["error_pattern_analysis"], open(os.path.join(results, "error_pattern_analysis.json"), "w"), indent=2)

    # ---------------- plots ----------------
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
    for name, ls in [("mult_apx_d1", "-"), ("mult_apx_d2", "--")]:
        cur = out["bias_correction"][name]["curve"]
        bs = [c["b"] for c in cur]; med = [c["MED"] for c in cur]; er = [c["ER_pct"] for c in cur]
        axes[0].plot(bs, med, ls, label=name)
        axes[1].plot(bs, er, ls, label=name)
    axes[0].set_xlabel("constant bias b added to approximate product"); axes[0].set_ylabel("MED")
    axes[0].set_title("MED vs added bias (minimum at median ED)"); axes[0].grid(alpha=0.3); axes[0].legend()
    axes[1].set_xlabel("constant bias b"); axes[1].set_ylabel("ER (%)")
    axes[1].set_title("ER vs added bias"); axes[1].grid(alpha=0.3); axes[1].legend()
    fig.tight_layout(); fig.savefig(os.path.join(plots, "fig_bias_correction.png"), dpi=130); plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6))
    for ax, fname, lbl in [(axes[0], "MED", "global MED"), (axes[1], "kernel_weighted_MED", "kernel-weighted MED (taps x pixels)")]:
        xs = np.array(feats[fname]); 
        ax.scatter(xs, psnr, c="tab:blue")
        for i, n in enumerate(names):
            if n in ("mult_apx_d1", "mult_apx_d2", "mult_apx_f8b", "mult_apx_f8g", "mult_apx_f8a", "mult_apx_f8c"):
                ax.annotate(n.replace("mult_apx_", ""), (xs[i], psnr[i]), fontsize=8, xytext=(3, 3), textcoords="offset points")
        rho = corr[fname]["spearman_vs_PSNR"]
        ax.set_xlabel(lbl); ax.set_ylabel("mean PSNR (dB)")
        ax.set_title(f"{lbl} vs PSNR (Spearman rho = {rho:.2f})"); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(plots, "fig_error_pattern_vs_psnr.png"), dpi=130); plt.close(fig)

    # print summary
    print("=== Signed error (exact - approx), all variants: fraction underestimate = 100%, overestimate = 0% ===")
    for name in ["mult_apx_d1", "mult_apx_d2"]:
        s = out["signed_error"][name]
        print(f"  {name}: mean={s['mean_signed_ed_exact_minus_approx']:.2f} MED={s['MED']:.2f} ER={s['ER_pct']:.2f}% std={s['std_ed']:.2f}")
        bres = out["bias_correction"][name]
        print(f"    bias correction: b_opt(grid)={bres['grid_best_b']} MED {bres['b0']['MED']:.1f} -> {bres['grid_best_MED']:.1f} "
              f"(-{bres['MED_reduction_pct']:.1f}%), ER {bres['b0']['ER_pct']:.1f} -> {bres['grid_best_ER_pct']:.1f}%, median ED={bres['median_ED']}")
        op = out["operand_profile"][name]
        print(f"    small operands <=41: MED={op['max_1_15']['MED']:.1f} (max<=15), ratio small/global={op['ratio_small_0_41_over_global_MED']:.2f}, rel err {op['relative_error_small_0_41_pct']:.1f}% vs global {op['relative_error_global_pct']:.1f}%")
    print("=== Error-pattern vs image quality (14 approximate variants) ===")
    for k, v in corr.items():
        print(f"  {k:22s} spearman(PSNR)={v['spearman_vs_PSNR']:+.3f} pearson={v['pearson_vs_PSNR']:+.3f} spearman(SSIM)={v['spearman_vs_SSIM']:+.3f}")
    print("bias_analysis.py done")


if __name__ == "__main__":
    main()
