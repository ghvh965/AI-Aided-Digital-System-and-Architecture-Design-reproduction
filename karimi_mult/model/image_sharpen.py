"""Application-level experiment: image sharpening (Karimi et al., Sec. IV-B, Table 5).

Algorithm (paper eqs. 12-14):
    G = 5x5 Gaussian-like kernel, sum 273
    B(x,y) = (1/273) * sum_{i,j} G(i,j) * I(x-i, y-j)
    S = I + 1.5 * (I - B)
Each kernel-tap x pixel product is computed with an 8x8 multiplier: exact for
the reference, approximate for the evaluated design.

Assumptions (the paper does not specify these - see README):
  * images: the Local Image Sharpness Database could NOT be downloaded (no
    internet on this machine); 6 distinct standard color images from
    scikit-image (astronaut, coffee, chelsea, rocket, stereo_motorcycle
    left view, hubble_deep_field) are resized to 384x284 (W x H) with PIL
    Lanczos.  load_images() asserts that all 6 source arrays and all 6
    resized arrays are pairwise distinct by SHA-256 (skimage.data.cat() is
    byte-identical to skimage.data.chelsea(), so it is NOT used).  Absolute
    PSNR/SSIM therefore differ from Table 5; ordering and trends are compared.
  * border: 2-pixel edge replication padding.
  * channel-wise processing in 8-bit RGB.
  * blur numerator N accumulated exactly in integers from the multiplier
    outputs; B = clip(round_half_up(N/273), 0, 255) (8-bit).
  * S = clip(round_half_up(I + 1.5*(I - B)), 0, 255).
  * PSNR = 20 log10(255 / RMSE) over all pixels/channels vs the accurately
    sharpened image; SSIM = skimage.metrics.structural_similarity with
    channel_axis=2, data_range=255 (skimage defaults, win_size=7).
  * a sensitivity check with floor division / truncation is also computed.
"""
import csv
import hashlib
import json
import os
import sys

import numpy as np
from PIL import Image
import skimage.data as skdata
from skimage.metrics import peak_signal_noise_ratio, structural_similarity
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import mult_model as mm

G = np.array([[1, 4, 7, 4, 1],
              [4, 16, 26, 16, 4],
              [7, 26, 41, 26, 7],
              [4, 16, 26, 16, 4],
              [1, 4, 7, 4, 1]], dtype=np.int64)
assert G.sum() == 273
TAPS = sorted(set(G.reshape(-1).tolist()))
W, H = 384, 284
# 6 pairwise-distinct RGB images.  NOTE: skimage.data.cat() is byte-identical
# to skimage.data.chelsea(), therefore the left view of stereo_motorcycle
# (500x741x3 RGB photo) is used as the fifth image instead of "cat".
IMAGES = ["astronaut", "coffee", "chelsea", "rocket", "stereo_motorcycle", "hubble_deep_field"]


def _raw_image(name):
    arr = getattr(skdata, name)()
    if name == "stereo_motorcycle":
        arr = arr[0]                      # (left, right, disp) -> left RGB view
    if arr.ndim == 2:
        arr = np.stack([arr] * 3, axis=-1)
    assert arr.ndim == 3 and arr.shape[2] >= 3, (name, arr.shape)
    return np.ascontiguousarray(arr[..., :3].astype(np.uint8))


def load_images():
    imgs = {}
    raw_sha, res_sha = {}, {}
    for name in IMAGES:
        arr = _raw_image(name)
        assert arr.dtype == np.uint8 and arr.shape[2] == 3, (name, arr.dtype, arr.shape)
        raw_sha[name] = hashlib.sha256(arr.tobytes()).hexdigest()
        im = Image.fromarray(arr, "RGB").resize((W, H), Image.LANCZOS)
        res = np.asarray(im).astype(np.uint8)
        assert res.shape == (H, W, 3), (name, res.shape)
        imgs[name] = res
        res_sha[name] = hashlib.sha256(res.tobytes()).hexdigest()
    # Guard against duplicate sample images (e.g. cat == chelsea in skimage).
    assert len(set(raw_sha.values())) == len(IMAGES), f"duplicate source images: {raw_sha}"
    assert len(set(res_sha.values())) == len(IMAGES), f"duplicate resized images: {res_sha}"
    return imgs, raw_sha, res_sha


def pad_reflect_edge(img, p=2):
    return np.pad(img, ((p, p), (p, p), (0, 0)), mode="edge")


def blur_numerator_exact(Ipad):
    Hh, Ww, _ = Ipad.shape
    N = np.zeros((Hh - 4, Ww - 4, 3), dtype=np.int64)
    for i in range(5):
        for j in range(5):
            N += int(G[i, j]) * Ipad[i:i + Hh - 4, j:j + Ww - 4, :].astype(np.int64)
    return N


def blur_numerator_approx(Ipad, lut):
    """lut[tap] -> array of 256 approximate products (tap * pixel)."""
    Hh, Ww, _ = Ipad.shape
    N = np.zeros((Hh - 4, Ww - 4, 3), dtype=np.int64)
    for i in range(5):
        for j in range(5):
            t = int(G[i, j])
            N += lut[t][Ipad[i:i + Hh - 4, j:j + Ww - 4, :]].astype(np.int64)
    return N


def round_half_up_div273(N):
    # nonnegative integer division rounding half up
    return (N + 136) // 273


def sharpen(I, N, mode="round"):
    if mode == "round":
        B = np.clip((N + 136) // 273, 0, 255).astype(np.int64)
        S = I.astype(np.int64) + (3 * (I.astype(np.int64) - B)) // 2
        # 1.5*(I-B) exact for even diff; for odd diff use round-half-up on float value
        diff = I.astype(np.int64) - B
        S = I.astype(np.int64) + np.floor(1.5 * diff + 0.5).astype(np.int64)
        S = np.clip(S, 0, 255).astype(np.uint8)
    else:  # 'floor' sensitivity variant
        B = np.clip(N // 273, 0, 255).astype(np.int64)
        S = np.clip(I.astype(np.int64) + (3 * (I.astype(np.int64) - B)) // 2, 0, 255).astype(np.uint8)
    return S


def psnr_ssim(ref, test):
    mse = float(np.mean((ref.astype(np.float64) - test.astype(np.float64)) ** 2))
    psnr = float(peak_signal_noise_ratio(ref, test, data_range=255))
    ssim = float(structural_similarity(ref, test, channel_axis=2, data_range=255))
    return psnr, ssim, mse


def build_luts():
    """Return dict variant -> lut[tap] (len 256 approx product arrays) and med etc."""
    a, b, Ab, Bb = mm.build_inputs()
    exact = a.astype(np.int64) * b.astype(np.int64)
    specs = [("mult_apx_d1", mm.build_design1), ("mult_apx_d2", mm.build_design2)]
    for i, lab in enumerate("abcdefg"):
        if i != 3:
            specs.append((f"mult_apx_f8{lab}", (lambda i=i: mm.build_fig8(i))))
    for k in range(1, 8):
        if k != 6:
            specs.append((f"mult_apx_f10{'abcdefg'[k-1]}", (lambda k=k: mm.build_fig10(k))))
    luts = {}
    eds = {}
    for name, fn in specs:
        nl = fn()
        F = mm.simulate(nl, Ab, Bb)
        approx = mm.outputs_to_array(F).astype(np.int64)  # index a | b<<8
        ed = exact - approx
        eds[name] = ed
        lut = {}
        for t in TAPS:
            lut[t] = approx[t | (np.arange(256, dtype=np.int64) << 8)].copy()
        luts[name] = lut
    return luts, eds


def kernel_weighted_med(ed, taps=G.reshape(-1).tolist()):
    M = np.abs(ed).reshape(256, 256).T.astype(np.float64)
    return float(sum(t * M[int(t), :].mean() for t in taps) / sum(taps))


def main():
    results = os.path.join(ROOT, "results")
    img_dir = os.path.join(results, "images")
    plots = os.path.join(results, "plots")
    os.makedirs(img_dir, exist_ok=True)
    os.makedirs(plots, exist_ok=True)

    imgs, raw_sha, res_sha = load_images()
    print("images:", {k: v.shape for k, v in imgs.items()})
    print("unique source images:", len(set(raw_sha.values())), "/", len(IMAGES),
          {k: v[:12] for k, v in raw_sha.items()})

    # exact reference sharpened images
    exact_out = {}
    for name, I in imgs.items():
        Ipad = pad_reflect_edge(I)
        N = blur_numerator_exact(Ipad)
        exact_out[name] = sharpen(I, N, "round")

    luts, eds = build_luts()
    names_order = ["mult_apx_d1", "mult_apx_d2"] + sorted([k for k in luts if k not in ("mult_apx_d1", "mult_apx_d2")])

    rows = []
    summary = {}
    all_out = {}
    for name in names_order:
        lut = luts[name]
        per_img = {}
        all_out[name] = {}
        for iname, I in imgs.items():
            Ipad = pad_reflect_edge(I)
            N = blur_numerator_approx(Ipad, lut)
            S = sharpen(I, N, "round")
            all_out[name][iname] = S
            psnr, ssim, mse = psnr_ssim(exact_out[iname], S)
            per_img[iname] = {"PSNR": psnr, "SSIM": ssim, "MSE": mse}
            rows.append({"variant": name, "image": iname, "PSNR_dB": psnr, "SSIM": ssim, "MSE": mse})
        summary[name] = {
            "PSNR_mean": float(np.mean([v["PSNR"] for v in per_img.values()])),
            "SSIM_mean": float(np.mean([v["SSIM"] for v in per_img.values()])),
            "PSNR_min": float(np.min([v["PSNR"] for v in per_img.values()])),
            "PSNR_max": float(np.max([v["PSNR"] for v in per_img.values()])),
            "SSIM_min": float(np.min([v["SSIM"] for v in per_img.values()])),
            "SSIM_max": float(np.max([v["SSIM"] for v in per_img.values()])),
            "per_image": per_img,
        }

    # sensitivity check: floor variant on D1 / D2
    sens = {}
    for name in ["mult_apx_d1", "mult_apx_d2"]:
        lut = luts[name]
        ps, ss = [], []
        for iname, I in imgs.items():
            N = blur_numerator_approx(pad_reflect_edge(I), lut)
            S = sharpen(I, N, "floor")
            p, s, _ = psnr_ssim(exact_out[iname], S)
            ps.append(p); ss.append(s)
        sens[name] = {"PSNR_mean_floor": float(np.mean(ps)), "SSIM_mean_floor": float(np.mean(ss))}
    # exact output sanity: exact sharpened vs itself -> infinite PSNR, SSIM 1
    # also check floor variant for exact pipeline
    ps, ss = [], []
    for iname, I in imgs.items():
        N = blur_numerator_exact(pad_reflect_edge(I))
        S = sharpen(I, N, "floor")
        p, s, _ = psnr_ssim(exact_out[iname], S)
        ps.append(p); ss.append(s)
    sens["exact_pipeline_floor_vs_round"] = {"PSNR_mean": float(np.mean(ps)), "SSIM_mean": float(np.mean(ss))}

    # bias-corrected D1/D2: add constant b to each approximate product
    bias_res = {}
    for name in ["mult_apx_d1", "mult_apx_d2"]:
        ed = eds[name]
        absed = np.abs(ed)
        best = None
        for bconst in range(0, 513, 16):
            edc = ed - bconst
            med = float(np.abs(edc).mean())
            er = float((edc != 0).mean() * 100.0)
            if best is None or med < best[1]:
                best = (bconst, med, er)
        # evaluate image quality at b=best and b=256
        for bconst in sorted(set([0, best[0], 256])):
            lut = {t: np.minimum(luts[name][t] + bconst, 65535) for t in TAPS}
            ps, ss = [], []
            for iname, I in imgs.items():
                N = blur_numerator_approx(pad_reflect_edge(I), lut)
                S = sharpen(I, N, "round")
                p, s, _ = psnr_ssim(exact_out[iname], S)
                ps.append(p); ss.append(s)
            # DC-compensated variant: subtract b*25 from numerator before /273
            ps2, ss2 = [], []
            for iname, I in imgs.items():
                N = blur_numerator_approx(pad_reflect_edge(I), lut) - 25 * bconst
                S = sharpen(I, np.maximum(N, 0), "round")
                p, s, _ = psnr_ssim(exact_out[iname], S)
                ps2.append(p); ss2.append(s)
            bias_res[f"{name}_b{bconst}"] = {
                "b": bconst,
                "MED": float(np.abs(ed - bconst).mean()),
                "ER_pct": float(((ed - bconst) != 0).mean() * 100.0),
                "mean_signed_error": float((ed - bconst).mean()),
                "PSNR_mean_no_compensation": float(np.mean(ps)),
                "SSIM_mean_no_compensation": float(np.mean(ss)),
                "PSNR_mean_dc_compensated": float(np.mean(ps2)),
                "SSIM_mean_dc_compensated": float(np.mean(ss2)),
            }

    # save CSV
    with open(os.path.join(results, "image_metrics.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["variant", "image", "PSNR_dB", "SSIM", "MSE"])
        w.writeheader()
        for r in rows:
            w.writerow(r)
    out_json = {
        "images": IMAGES,
        "n_images": len(IMAGES),
        "unique_images": len(set(raw_sha.values())),
        "image_source_sha256": raw_sha,
        "image_resized_sha256": res_sha,
        "size": [W, H],
        "pipeline": "edge-replicate pad 2; per-channel; B=clip(round_half_up(N/273),0,255); S=clip(round_half_up(I+1.5*(I-B)),0,255)",
        "summary": summary, "sensitivity": sens, "bias_corrected": bias_res,
    }
    json.dump(out_json, open(os.path.join(results, "image_metrics.json"), "w"), indent=2)

    # sample images and error heatmaps (first image = astronaut)
    samp = "astronaut"
    I0 = imgs[samp]
    ex = exact_out[samp]
    d1 = all_out["mult_apx_d1"][samp]
    d2 = all_out["mult_apx_d2"][samp]
    Image.fromarray(I0).save(os.path.join(img_dir, f"{samp}_0_original.png"))
    Image.fromarray(ex).save(os.path.join(img_dir, f"{samp}_1_exact_sharpened.png"))
    Image.fromarray(d1).save(os.path.join(img_dir, f"{samp}_2_design1_sharpened.png"))
    Image.fromarray(d2).save(os.path.join(img_dir, f"{samp}_3_design2_sharpened.png"))
    fig, axes = plt.subplots(2, 4, figsize=(18, 6.4))
    panels = [("original", I0), ("exact-sharpened (ref)", ex), ("Design #1 sharpened", d1), ("Design #2 sharpened", d2)]
    for ax, (t, im) in zip(axes[0], panels):
        ax.imshow(im); ax.set_title(t); ax.axis("off")
    for ax, (t, apr) in zip(axes[1], [("exact", ex), ("Design #1", d1), ("Design #2", d2)]):
        err = np.abs(ex.astype(np.int32) - apr.astype(np.int32)).sum(axis=2)
        im = ax.imshow(err, cmap="inferno", vmin=0, vmax=80)
        ax.set_title(f"|ref - {t}| (sum RGB, clipped 80)"); ax.axis("off")
        plt.colorbar(im, ax=ax, fraction=0.046)
    axes[1, 3].axis("off")
    fig.suptitle(f"Image sharpening sample ({samp}, 384x284); D1 PSNR={summary['mult_apx_d1']['per_image'][samp]['PSNR']:.2f} dB, "
                 f"D2 PSNR={summary['mult_apx_d2']['per_image'][samp]['PSNR']:.2f} dB")
    fig.tight_layout()
    fig.savefig(os.path.join(plots, "fig_image_sharpening_samples.png"), dpi=120)
    plt.close(fig)
    for name in ["mult_apx_d1", "mult_apx_d2"]:
        err = np.abs(ex.astype(np.int32) - all_out[name][samp].astype(np.int32)).sum(axis=2)
        plt.figure(figsize=(6.4, 4.8))
        plt.imshow(err, cmap="inferno", vmin=0, vmax=120)
        plt.colorbar(label="sum RGB |diff| (clipped 120)")
        plt.title(f"{samp}: difference vs exact sharpening ({name})")
        plt.tight_layout()
        plt.savefig(os.path.join(img_dir, f"{samp}_diff_{name}.png"), dpi=120)
        plt.close()

    # PSNR/SSIM bar plots: all variants + paper Table 5 reference
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    ordered = ["mult_apx_d1", "mult_apx_d2"] + [n for n in names_order if n not in ("mult_apx_d1", "mult_apx_d2")]
    x = np.arange(len(ordered))
    axes[0].bar(x, [summary[n]["PSNR_mean"] for n in ordered], color=["tab:red", "tab:orange"] + ["tab:blue"] * (len(ordered) - 2))
    axes[0].set_xticks(x); axes[0].set_xticklabels([n.replace("mult_apx_", "") for n in ordered], rotation=45, ha="right")
    axes[0].set_ylabel("PSNR (dB) vs exact sharpening"); axes[0].grid(axis="y", alpha=0.3)
    axes[0].set_title("Mean PSNR over 6 substitute images (384x284)")
    axes[1].bar(x, [summary[n]["SSIM_mean"] for n in ordered], color=["tab:red", "tab:orange"] + ["tab:blue"] * (len(ordered) - 2))
    axes[1].set_xticks(x); axes[1].set_xticklabels([n.replace("mult_apx_", "") for n in ordered], rotation=45, ha="right")
    axes[1].set_ylabel("SSIM vs exact sharpening"); axes[1].grid(axis="y", alpha=0.3)
    axes[1].set_title("Mean SSIM over 6 substitute images (384x284)")
    fig.tight_layout(); fig.savefig(os.path.join(plots, "fig_image_psnr_ssim.png"), dpi=130); plt.close(fig)

    print(f"{'variant':16s} {'PSNR mean':>9s} {'SSIM mean':>9s} {'kW-MED':>8s}")
    for n in names_order:
        print(f"{n:16s} {summary[n]['PSNR_mean']:9.2f} {summary[n]['SSIM_mean']:9.4f} {kernel_weighted_med(eds[n]):8.2f}")
    print("sensitivity:", json.dumps(sens, indent=1))
    print("bias:", json.dumps({k: {kk: round(vv, 3) for kk, vv in v.items()} for k, v in bias_res.items()}, indent=1))
    print("D1 per-image PSNR:", {k: round(v['PSNR'], 2) for k, v in summary['mult_apx_d1']['per_image'].items()})
    print("D1 per-image SSIM:", {k: round(v['SSIM'], 4) for k, v in summary['mult_apx_d1']['per_image'].items()})
    print("D2 per-image PSNR:", {k: round(v['PSNR'], 2) for k, v in summary['mult_apx_d2']['per_image'].items()})
    print("D2 per-image SSIM:", {k: round(v['SSIM'], 4) for k, v in summary['mult_apx_d2']['per_image'].items()})
    print("image_sharpen.py done")


if __name__ == "__main__":
    main()
