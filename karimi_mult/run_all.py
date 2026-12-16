#!/usr/bin/env python3
"""Regenerate ALL local Python results without node access.

Runs, in order:
  0. scripts/extract_figures.py -> results/fig_vector_decode.json, fig_structures.json
  1. model/compressor_model.py  -> Table 1 / Table 6 truth-table verification
  2. scripts/gen_rtl.py         -> rtl/*.v, rtl/generated/*.v, golden vectors
  3. model/metrics.py           -> exhaustive error metrics, ED maps, heatmaps
  4. model/sweeps.py            -> Fig. 8 / Fig. 10 sweep CSV/JSON/plots
  5. model/image_sharpen.py     -> image sharpening PSNR/SSIM + sample images
  6. model/bias_analysis.py     -> bias correction + error-pattern analysis
  7. scripts/assignment_study.py-> golden-gate debug / PP assignment study
  8. scripts/parse_synth.py     -> parse Genus reports (already copied to results/synth)
  9. scripts/make_summary.py    -> results/summary.json

Node-dependent steps (not run here; evidence already collected under results/):
  * RTL simulation : bash tb/run_sim.sh        (Xcelium + VCS on the XLAB node)
  * Synthesis      : bash scripts/run_synth_all.sh (Cadence Genus on the XLAB node)
"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))


def run(name, script, args=None):
    cmd = [sys.executable, os.path.join(ROOT, script)] + (args or [])
    t0 = time.time()
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    dt = time.time() - t0
    logdir = os.path.join(ROOT, "results", "logs")
    os.makedirs(logdir, exist_ok=True)
    logpath = os.path.join(logdir, os.path.basename(script).replace(".py", "") + ".log")
    with open(logpath, "w", encoding="utf-8") as fh:
        fh.write("$ " + " ".join(cmd) + "\n\n" + p.stdout + "\n[stderr]\n" + p.stderr)
    status = "OK" if p.returncode == 0 else f"FAILED rc={p.returncode}"
    print(f"[{status:10s}] {name:42s} {dt:6.2f} s  (log: results/logs/{os.path.basename(logpath)})")
    if p.returncode != 0:
        print(p.stdout[-2000:])
        print(p.stderr[-2000:])
        sys.exit(p.returncode)


def main():
    t0 = time.time()
    pdf = os.path.join(os.path.dirname(ROOT), "papers", "karimi_approx_mult_arxiv2107.11881.pdf")
    have_decode = all(os.path.exists(os.path.join(ROOT, "results", f))
                      for f in ("fig_vector_decode.json", "fig_structures.json"))
    if os.path.exists(pdf):
        run("PDF vector figure decode (Fig. 8/10)", "scripts/extract_figures.py")
    elif have_decode:
        print("[SKIP      ] PDF vector figure decode (Fig. 8/10)  -- paper PDF not found; "
              "using committed results/fig_vector_decode.json + fig_structures.json")
    else:
        run("PDF vector figure decode (Fig. 8/10)", "scripts/extract_figures.py")
    run("compressor truth tables (Table 1/6)", "model/compressor_model.py")
    run("RTL emission + golden vectors", "scripts/gen_rtl.py")
    run("exhaustive metrics + ED maps + plots", "model/metrics.py")
    run("Fig. 8 / Fig. 10 sweeps + plots", "model/sweeps.py")
    run("image sharpening application", "model/image_sharpen.py")
    run("bias + error-pattern analysis", "model/bias_analysis.py")
    run("PP-assignment / golden-gate study", "scripts/assignment_study.py")
    run("parse Genus synthesis reports", "scripts/parse_synth.py")
    run("summary manifest", "scripts/make_summary.py")
    print(f"ALL LOCAL STEPS DONE in {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()
