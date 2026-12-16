# Final independent repo audit — paper-review-repro (pre-push)

**Auditor:** independent final auditor (read-only; the only file written is this report).
**Date/time:** 2026-12-16, snapshot 23:15–23:20 local time.
**Target:** `C:\Users\DELL\Documents\Qoder\2026-12-16\paper-review-repro`
**Rules followed:** no repo file was modified; **no `git` command was run**; all executions were done on copies under `%TEMP%` (`C:\Users\DELL\AppData\Local\Temp\audit_61Tv` = repo minus `papers\` and `.git\`, and `audit_solo_O107` = `karimi_mult\` only).

> **Snapshot caveat:** the working tree was still being edited by another process while this audit ran: `slides/*` rebuilt 23:14–23:15, `verification/final_fix_verify.md` added 23:16, `README.md` and `docs/reproduction_method.md` touched 23:17. Everything below is verified against the 23:17–23:20 state; no file changed after 23:17:30 during the audit. `verification/_tmp_pptx_dump.txt` was visible in the very first file listing (23:14) and was gone from the next listing onward (see N6).

---

## Verdict

**PASS WITH FIXES** — no BLOCKER, no MAJOR. All reproduction commands replay cleanly, regenerated results are byte-identical to what is committed (timing fields aside), and every numeric claim in the READMEs matches the result files. The remaining items are documentation/hygiene MINORs and NOTEs (stale plan doc, one unindexed verification record, one local absolute path, one slightly over-broad bandwidth sentence, stale 3.41 s timing) that are cheap to fix before pushing and do not affect any number or any replay.

---

## 1. Grader simulation on a copy without `papers\`

Copy method: `tar --exclude=./papers --exclude=./.git --exclude='__pycache__' --exclude='*.pyc' --exclude='.pytest_cache'` into `%TEMP%\audit_61Tv` (so `../papers/karimi_approx_mult_arxiv2107.11881.pdf` does not exist, exactly as for a GitHub clone).

### 1.1 MAESTRO — `cd maestro_lite && python run_all.py`

| Check | Result |
|---|---|
| Exit code | **0** |
| Wall time | 3.6 s (committed `run_time_seconds.total` = 3.356 s; README says "约 3.4 秒", "约 3-4 秒") ✓ |
| Steps | Tier-0 Fig4/5/6 exit 0; dataflow eval exit 0; lab2 exit 0; unit tests exit 0 |
| Unit tests | 14 × `PASS`, last line `ALL TESTS PASSED` (README: "14 项单元测试") ✓ |
| Key numbers printed | `time steps = 4 | MACs = 72 | Fig 4(e) match = True`; Fig.5 A–F 24/24/24/24/12/12 steps, 72 MAC each; `Fig 6 MACs = 15552 | Fig 6(d) mismatches = 0 of 36 checks`; adaptive −13.0 % / −12.1 %; naive error −60.00 % … −5.26 %; Pareto 8; min ADP `P_OC3_TK2_OVL` 10.04 M vs TK9 14.26 M |
| Regenerated vs committed `results\` | 17/18 files **SHA-256 identical** (all CSV/JSON/PNG incl. all 5 plots); `summary.json` differs **only** in `run_time_seconds` (recursive diff: 5 value diffs, all under `run_time_seconds`; `key_numbers`, `result_files` bytes identical) |
| File list vs README §3.2 | README names `fig4_summary.json`, `fig5_reuse_table.csv`, `fig6_summary.json`, `dataflow_eval.csv/.json`, `trend_comparison.json`, `lab2_validation.csv/.json`, "5 张 PNG 图" — all present; `fig4_mapping.csv`, `fig5_mapping.csv`, `fig6_mapping.csv`, `adaptive_summary.csv` also in `summary.json`'s manifest |

### 1.2 Karimi — `cd karimi_mult && python run_all.py` (no sibling `papers\`)

| Check | Result |
|---|---|
| Exit code | **0** |
| Step 0 | Printed `[SKIP      ] PDF vector figure decode (Fig. 8/10)  -- paper PDF not found; using committed results/fig_vector_decode.json + fig_structures.json`; steps 1–9 all `[OK ...]`; last line `ALL LOCAL STEPS DONE in 28.1 s` |
| Wall time | **28.1 s** (repo-minus-papers copy) / **25.9 s** (`karimi_mult\`-only copy). README §3.3 says "约 30 秒，实测 28–37 s" → consistent (lower bound of range) |
| Standalone copy (item 5) | `karimi_mult\` copied alone to a temp dir: exit 0 in 25.9 s, `[SKIP ...]` as above; **228/228** regenerated result files SHA-256-identical to committed (incl. `summary.json`, plots, `.npy`, `rtl_sim/*`, `synth_summary.*`); **18/18** `rtl/*.v` + `rtl/generated/*.v` identical |
| `run_all.py` vs README wording | Matches: skip happens when the PDF is absent and the two decode JSONs exist; `extract_figures.py` is attempted only if PDF exists or decode JSONs are missing (matches README §3.1 line 39 and `docs/reproduction_method.md` line 142) |
| `make` target | **Not executable in this audit environment**: `which make` → `no make` (Windows Git Bash has no `make`). Makefile inspected: `all:` recipe is tab-indented `$(PYTHON) run_all.py`, identical to the documented command; `PYTHON ?= python`; other targets match the individual scripts. README wording `python run_all.py  # 或 make all` is fine for POSIX users. |

### 1.3 Summary of regeneration fidelity

- `maestro_lite/results/summary.json`: only `run_time_seconds` differs; every key number identical (Fig4 4/72, Fig6 15552/36 checks/0 mismatches/X'=2, lab2 rows, trends, tests.passed=true).
- `karimi_mult/results/summary.json`: **byte-identical** after full regeneration. Node evidence (`results/rtl_sim`, `results/synth`, `compare_*.json`) is untouched by local runs and preserved.

---

## 2. Root README.md numeric accuracy (vs `results/*.json` and sub-READMEs)

Every numeric claim checked against `maestro_lite/results/summary.json`, `dataflow_eval.csv`, `fig6_summary.json`, `karimi_mult/results/summary.json`, `golden_gate_debug.json`, `synth_summary.csv`:

| README claim | Source value | Match |
|---|---|---|
| Fig.4: 4 steps, 72 MAC, Fig.4(e) matches | `fig4_time_steps=4, fig4_macs=72, fig4e_match=true` | ✓ |
| Fig.5 A–F: 72 MAC each, steps 24/24/24/24/12/12, F = 2 clusters × 3 PE | `fig5_cases` A–F: 72 MAC, steps 24/24/24/24/12/12 | ✓ |
| Fig.6: 15552 MAC = 2·4·6·6·6·3·3; 36 checks all match (incl. Cluster 1 t=1 Output X'=2); loop-nest discrepancy noted | `fig6_macs=15552`, `fig6d_checks=36`, `fig6d_mismatches=0`, `O_PE3_t1=['{0}','{0,1}','{1}','{2}']`, `fig6d_note` present | ✓ |
| MAC invariant 5 layers × 5 dataflows | `all_mac_invariants_ok=true` (25 rows) | ✓ |
| lab2 white-box crosscheck (constructed, not independent prediction); naive under-prediction −5.26 %…−60.0 %, mean −30.6 % | `whitebox_derived=true`, `naive_underprediction_pct_range=[-60.0,-5.263]`, `naive_mean_abs_err_pct=30.576`, `analytic_*_err_pct=0.0` | ✓ |
| ADP: Pareto 8 (`P_OC2_TK2` dominated); min `P_OC3_TK2_OVL` 303 cyc / 33151 µm² / 10.04 M; `P_OC3_TK9` 150 cyc / 95090 µm² / 14.26 M / slack 0.000 ns | `10044862`, `33151.36`, `303`; `14263519.95`, `95090.13`, `150`, `slack_ns=0.0`; pareto list length 8, `P_OC2_TK2` `on_pareto_front=0` | ✓ |
| Trend a: act 2.0×; filter 0.028× / 0.012× | 2.0, 0.02778, 0.01176 | ✓ |
| Trend b: act +100 %, filter −91.7 % | 100.0, −91.667 | ✓ |
| Trend c: YX-P top-2 in 5 layers, highest in 3 (259.5 / 297.4, depthwise 281.1); YR-P never highest | rankings: early_r50c1 YX-P 1st (259.5), early_vgg16 YX-P 1st (297.4), late C-P 1st / YX-P 2nd, pointwise X-P 1st / YX-P 2nd (578.0), depthwise YX-P 1st (281.1) | ✓ |
| Trend c sub-clause "KC-P 不高于 C-P（两者持平）" | pointwise_1x1: KC-P `bw_req` 520.2 > C-P 514.2 GB/s (+1.2 %); equal in early_r50c1 / early_vgg16_c1 / depthwise; lower in late | **✗ slightly over-broad → MINOR-1** |
| Trend d: late C-P highest 17.40 (others 5.60–7.40), C-P L2 share 0.69; early C-P not highest (YX-P 7.18) | `energy_total_norm` late C-P 17.40, KC-P 5.87, X-P 5.60; `l2_share` C-P 0.6897; early max YX-P 7.18 | ✓ |
| Adaptive: runtime −13.0 % (vs X-P), energy −12.1 % (vs KC-P) | 12.954, 12.098 | ✓ |
| Karimi Table 1: 32 rows, 48/128, ED {2,4} = 44/128 & 4/128, MEDC 13/16, max 10, NEDC 13/160 | `compressor_table1` fields | ✓ |
| Table 6: 8 NEDC 0.08125 / 0.0555 / 0.03125 / 0.10156 / 0.07143 / 0.13542 / 0.1 / 0.0625 | `compressor_table6.all_match=true`, list identical | ✓ |
| Table 4: ER 66.954 / 94.446; MED 353.70 vs 297.9 (+18.7 %), 428.53 vs 409.7 (+4.6 %); NED 5.44e-3 / 6.59e-3; overestimates 0 | `multiplier_table4.ours_row_order_PP_assignment`, `status` | ✓ |
| "ER 跨度约 5–6 pp" (README:174, 198; karimi README:162) | D1 orientation masks 61.86–66.95 = 5.09 pp; 60 random D1 62.51–65.23 = 2.72 pp; independent check 61–67.6 | ≈ (approx wording; see NOTE-3) |
| RTL: 15 designs (14 approx + Dadda), 65536 vectors bit-exact, 0 mismatch; VCS Dadda/D1/D2; D1 exact mismatch 43879 | `compare_xrun.json all_pass=true`, 15 result entries, each `bit_exact_pass`; `compare_vcs.json all_pass=true`, 3 entries; `compare_xrun.txt` D1 43879, Dadda 0, `ALL_BIT_EXACT_PASS` | ✓ |
| Genus ratios vs Dadda: D1 −30.5/−11.4/−5.8; D2 −34.5/−45.1/−40.2; paper −32.5/−24.4/−35.8, −36.5/−52.7/−60.6 | `synthesis.ratios_vs_dadda_ours` / `_paper` | ✓ |
| Sweeps: PDAEP min at 4; 5th component MED 353.7→500.9 (+41.6 %), delay 1.121→0.914 ns; truncated MED strictly increasing 354.08→544.50; PDAP strictly decreasing | `sweeps.fig8_checks`, `fig10_checks` (ratios 1.4162, values match) | ✓ |
| Images: 6 pairwise-distinct images; D1 29.95 dB / 0.9686, D2 24.19 dB / 0.9273; paper 28.29/0.9469, 22.47/0.8929; no-hubble D1 27.92 / D2 23.36 | `image_sharpening`: n_images=6, `unique_images=6`, 6 distinct SHA-256; means 29.947/0.96858, 24.192/0.92728; recomputed no-hubble 27.92 / 23.36 | ✓ |
| Bias: 14 approx variants 100 % underestimate; D1 b=256 MED 353.7→319.7 (−9.6 %), ER 66.95→86.54 %; D2 b≈246–248 MED 428.5→321.6 (−25.0 %), ER 94.45→99.7 %; image no DC: D1 29.95→21.09 dB / 0.969→0.724, DC-compensated identical 29.95 | `bias_analysis`: 9.6047 %, 86.5448 %, 24.9599 %, grid_best_b 248, ER 99.728 / median-b 99.794; `image_bias_experiment` 21.087 dB / 0.72352 / 29.947 | ✓ |
| Correlations n=14: kernel-weighted −0.824 (p=0.0003), global MED/NED −0.675 (p=0.0081), ER −0.248 (p=0.392), MED_small −0.064, MaxED +0.586 | `error_pattern_vs_image_quality` | ✓ |
| D1/D2: global MED ratio 1.21, kernel-weighted 1.44 (165.4 vs 237.9), small-operand relative error 9.8 % vs 26.3 % | operand_profile D1 9.778 %, D2 26.285 %; ratio 428.53/353.70 = 1.212 | ✓ |
| PP sensitivity: 8192 masks D1 MED 280–354, ER 61.86–66.95 %; 1024 Cin configs; 60 random; stage-2; 140 singles + 9534 unique two-swaps; no assignment matches D1 MED 297.9 + ER 66.9; D2−D1 74.8–79.4 vs paper 111.8; 0.999 correlation | `golden_gate_debug.json` C/D/E/F/G blocks (G: 19460 ordered products → 9534 unique two-swap, 9675 incl. identity/singles, 2449 ER-matching, best 337.859, closest 297.840 @ 65.096 %, 0 matching both; F corr 0.99907, range 74.78–79.42) | ✓ |
| Slides: 10 pages, PDF 10 pages | python-pptx: 10 slides, 13.333 × 7.5 in; PyMuPDF: 10 pages, 960 × 540 pt; `render/` 10 PNGs | ✓ |

### 2.1 Stale-number grep (docs, READMEs, slides)

- Grep for `29.93 | 24.18 | 0.9663 | 0.9261 | -0.736 | -0.648 | -0.178 | 9870 | 337.9` outside `papers/` and result files: **only** in `verification/karimi_review.md` (frozen pre-fix audit record, lines 119–123, 155, 171) and `verification/final_fix_verify.md` (which quotes them as fixed). This is intentional and documented (`verification/README.md:90`: "两份评审报告是修复前版本的审计记录，保持原样未改动"). No stale value in `README.md`, `docs/reproduction_method.md`, `verification/README.md`, `docs/review_notes.md`, `slides/README.md`, `research/*`, or any `results/` file.
- PPTX text scan (all 10 slides, shapes + tables): zero hits for `29.93, 24.18, 0.9663, 0.9261, 0.736, 0.648, 0.178, 9870, 337.9, cat, 3.41, 37 s, 15 variants`; `chelsea` appears only in the 6-image list on slide 8. Key numbers appear on the expected slides (4: 72 MAC/15,552/36/X'=2; 5: 5.26/60.0/30.6/10.04/14.26/95,090/白盒/9/9/−13.0 %/−12.1 %; 7: 30.5/11.4/5.8/34.5/45.1/40.2/41.6/66.954/94.446/353.7/428.5/1.21; 8: 29.95/0.9686/24.19/0.9273/27.92/23.36/0.824/0.675/0.248/9534/280/9.8 %/26.3 %; 9/10: repeats).
- "15 个设计 / 15 个 RTL 设计" wording checked and legitimate everywhere (15 RTL designs = 14 approx + Dadda); no "15 个变体" claim in image/bias sections remains (all say 14 + Dadda reference).

### 2.2 References, links, review_notes, verification docs

- `docs/references.md`: DOIs `10.1145/3352460.3358252` and `10.1002/cta.3613` consistently match README, `related_work.md`, `verification_plan.md`; arXiv IDs `1805.02566` / `2107.11881`, arXiv page counts 15 / 21, IEEE Micro DOI `10.1109/MM.2020.2985963`, GitHub `maestro-project/maestro` + MIT license, project pages and the ACM/Wiley 403/anti-bot notes are internally consistent and plausible. URLs are well-formed (no broken markdown links found).
- `docs/related_work.md`: 24 unique URLs, all well-formed DOI/arXiv/GitHub/project links; citation counts/titles consistent with `references.md` (Crossref 296 / OpenAlex 400 / S2 381; MAESTRO Micro 206; Karimi 10/12/7).
- `docs/review_notes.md`: it is the written reading report; every quoted number matches the paper-side values stored in `maestro_lite/results/summary.json` (`paper.act 5.8 / filter 15.17`, `<11 %`, `37 % / 10 %`) and `karimi_mult/results/summary.json` (`paper_table5_means` 28.29/0.946871 and 22.47/0.892929; `multiplier_table4.paper` 297.9/409.7, 4.58e-3/6.30e-3, 66.9/94.5; `ratios_vs_dadda_paper` −32.5/−24.4/−35.8, −36.5/−52.7/−60.6; Dadda/D1/D2 absolute PPA 1.26/0.85/0.80 ns, 1040/786/492 µm², 582.33/373.9/229.31 µW). No reproduction-side claim conflicts with results.
- Verification reviews: `verification/maestro_review.md` (PASS WITH FIXES, 2 MAJOR, 6 MINOR) and `verification/karimi_review.md` (PASS WITH FIXES, 2 MAJOR, 8 MINOR, 5 NOTE) are present with dates, targets, evidence paths and reproduction commands. Their findings were checked against the current tree:
  - MAESTRO M1 (Fig.6(d) check) — fixed: `fig6d_num_checks=36`, `fig6d_mismatches={}`, `O_PE3_t1` last element `{2}`, `fig6d_note` discloses the loop-nest conflict; `fig6_mapping.csv` cluster-1 rows carry `{2}`; `test_fig6_row_stationary` exists.
  - MAESTRO M2 (lab2 white-box) — fixed: `whitebox_derived=true`, `cycle_model_kind`, `analytic_cycles`/`analytic_err_pct`, `lab2_crosscheck*` keys; README/sub-README framed as constructive cross-check, with naive under-estimate (−5.26…−60.0 %, mean 30.6 %) and ADP 10.04 M vs 14.26 M/Pareto 8 as the real results.
  - Karimi MAJOR-1 (duplicate `cat` ≡ `chelsea`) — fixed: 6 pairwise-distinct images, `image_sharpen.py:85-86` SHA-256 assertions, `unique_images=6`; numbers 29.95/0.9686 and 24.19/0.9273; no-hubble 27.92/23.36.
  - Karimi MAJOR-2 (unbacked 9870-double-swap claim) — fixed: `scripts/assignment_study.py` really computes the full two-swap neighbourhood (19460 ordered products → 9534 unique, 9675 incl. identity/singles); regenerated `golden_gate_debug.json` is byte-identical; "no asymmetric port-swap search" is stated; no "9870/337.9" text remains.
  - Karimi MINORs — fixed in current docs: `cat`/`stereo_motorcycle` explanation (karimi README:225), "14 approx + Dadda ref" (karimi README:237, 245, 251-252), ER range 62.51–65.23 (karimi README:162), heatmap "较暗/较低" wording (line 238), "PDAP overall not faster" wording (line 199 and `model/sweeps.py:126`), "paper 1 V DC" wording (line 217), golden `scp` line now present (README:94), stale `run_d1/genus.log` recovered (tail now `POWER_REPORT_OK` / `SYNTH_DONE` / `Normal exit.`), `run_all.py` no longer hard-depends on `../papers` PDF.

---

## 3. Repository hygiene (file level)

| Item | Finding |
|---|---|
| `papers/` | Contains `karimi_approx_mult_arxiv2107.11881.pdf`, `karimi_text.txt`, `maestro_micro2019_arxiv1805.02566.pdf`, `maestro_text.txt`. `.gitignore:2-3` excludes `papers/*.pdf` and `papers/*.txt`; no PDF/text was copied elsewhere (only PNG page renders in `karimi_mult/results/pdf_pages/`, 4.9 MB, which are derived evidence). Nothing from `papers/` would be committed. (Wording nit: `.gitignore` does not ignore the `papers/` directory itself, only the two patterns — see NOTE-6.) |
| `__pycache__` / `.pyc` / `.pytest_cache` | Present in the working tree (`karimi_mult/model/__pycache__`, `karimi_mult/scripts/__pycache__`, `maestro_lite/maestro_lite/__pycache__`, `maestro_lite/tests/__pycache__`, `slides/__pycache__`, `maestro_lite/.pytest_cache`) but covered by `.gitignore:4-6` (`__pycache__/`, `*.pyc`, `.pytest_cache/`). Must not be force-added. |
| `*.history` logs | `karimi_mult/results/rtl_sim/logs/*.history` (16 files) match `.gitignore` `*.history` (line 15) → will not be committed; they are optional evidence only (the `.log` files, which are not ignored, carry the same data). |
| Temp / patch files | `slides/_patch_tmp.py` **does not exist**; no `*tmp*`, `*patch*`, `*.bak`, `*.orig`, `*~` files anywhere outside `.git`/`papers` at 23:20. `verification/_tmp_pptx_dump.txt` existed at 23:14 and is **absent** in the final state — if it reappears before commit, delete exactly `C:\Users\DELL\Documents\Qoder\2026-12-16\paper-review-repro\verification\_tmp_pptx_dump.txt` (see NOTE-6). |
| Secrets | None found: grep for `password/passwd/secret/api_key/token/PRIVATE KEY/ghp_/AKIA` across md/py/sh/tcl/ps1/json → 0 hits. |
| Absolute local paths | **Found** in `maestro_lite/data/lab2_2_configs.csv:2`, `maestro_lite/README.md:45` (`C:/Users/DELL/Documents/Qoder/2026-12-16/347c81ab/...`) and in the frozen review `verification/maestro_review.md:5,9,102` (acceptable as a historical record). See MINOR-2. |
| Sizes | Total ≈ 43 MB excluding `papers/`; largest single files: `karimi_mult/results/plots/fig_image_sharpening_samples.png` 1.73 MB, `fig_heatmap_ED_D1_D2.png` 1.01 MB, `slides/Review_team12.pdf` 0.93 MB, `slides/Review_team12.pptx` 0.61 MB; nothing > 2 MB. `karimi_mult/results/rtl_sim` is 23 MB (15 golden + 15 dumps × ~720 KB); `pdf_pages` 4.9 MB; `synth` 2.4 MB; `slides` 5.2 MB total (PDF+PPTX ~1.5 MB + 10 PNG renders). Reasonable for a course repo, but note the RTL dump bulk if a size limit applies. |
| Directory structure vs README §2 table | Matches for `README.md`, `docs/` (5 md), `research/` (4 md), `maestro_lite/` (`maestro_lite/`, `examples/`, `tests/`, `data/`, `results/`), `karimi_mult/` (`model/`, `rtl/`, `tb/`, `scripts/`, `results/`), `slides/` (pptx+pdf+render). Discrepancies: (a) two **empty directories not tracked by git**: `docs/frames/` (empty, leftover; not in README table) and root `scripts/` (empty; not in README table); (b) `verification/` now holds `final_fix_verify.md` in addition to README + 2 reviews, not listed in the README:27 table. See NOTE-4 and MINOR-4. |
| `verification/` contents | `README.md`, `maestro_review.md`, `karimi_review.md`, `final_fix_verify.md`, plus this report `final_repo_audit.md`. |

---

## 4. Command accuracy and node-step evidence

- **`karimi_mult/tb/run_sim.sh`** — header matches README: expects `rtl/`, `tb/tb_mult.v`, `golden/<variant>.txt`, `scripts/compare_golden.py`; `ORDER` has exactly 15 designs (Dadda, D1, D2, f8 a/b/c/e/f/g, f10 a/b/c/d/e/g); VCS loop runs Dadda/D1/D2; `compare_golden.py golden dumps compare_xrun.json` and `... dumps_vcs compare_vcs.json mult_dadda_exact_8 mult_apx_d1 mult_apx_d2` match README §3.4; final prints `SIM_DRIVER_DONE failed=$FAILED`. README scp block now includes the golden vectors line (README:94), the mkdir covers `rtl/generated`, `tb`, `scripts`, `golden`, and the single-variant `xrun` command matches the `COMMON` + `TOP[mult_apx_d1]` file list verbatim.
- **`scripts/synth_genus.tcl`** — reads env `TOP, RTL_FILES, LIB, OUTDIR, CLK_PERIOD` exactly as the README one-liner sets them; `run_synth_all.sh` sets `TOP RTL_FILES LIB OUTDIR CLK_PERIOD=10.0` and loops 16 modules (`dadda_exact, d1, d2, f8 a/b/c/e/f/g, f10 a/b/c/d/e/g, cell_comp332`) and echoes `ALL_SYNTH_DONE`. Runtime in committed `synth_all.log` is consistent with "约 2 分钟" (timestamps 14:34→14:35).
- **Evidence the node steps actually ran** (all present, none regenerated locally):
  - `results/rtl_sim/compare_xrun.json`: `all_pass: true`, 15 variants, each `bit_exact_pass`, 0 mismatches; `compare_vcs.json`: `all_pass: true`, 3 variants; `logs/compare_xrun.txt` ends `ALL_BIT_EXACT_PASS`; `logs/xrun_*.log` (15) contain `SIM_DONE VECTORS=65536 EXACT_MISMATCHES=...` (D1 43879, D2 61896, Dadda `EXACT_MISMATCHES=0 ... EXACT_PASS=1`), Xcelium banner paths `/opt/eda/Cadence/XCELIUM2109/...`; VCS compile logs show `Chronologic VCS (TM)`; 15 golden / 15 dumps / 3 dumps_vcs / 40 log files; 15 + 3 RTL `.v` generated files.
  - `results/synth/`: 16 `run_*/` dirs each with `area.rpt, timing.rpt, power.rpt, gates.rpt, qor.rpt, check_design.rpt, stdout.log, genus.log`; `qor.rpt` for D1: `Genus(TM) Synthesis Solution 19.17-s144_1`, `Generated on: Dec 16 2026 02:35:36 pm`; all 16 `stdout.log` end with `POWER_REPORT_OK activity=0` + `SYNTH_DONE TOP=...`; `synth_all.log` (2532 bytes) ends `ALL_SYNTH_DONE`; `synth_summary.csv` parses all 16 rows and matches `summary.json` (D1 193 cells / 392.907 µm² / 1.121 ns / 25.44 µW; D2 108 / 243.35 / 1.056 / 16.17; Dadda 136 / 443.369 / 1.613 / 27.02; ratios −30.50/−11.38/−5.84 and −34.53/−45.11/−40.16).
- **Doc/command nits** (see NOTEs): README:131 expects a `synth_all.log` that `run_synth_all.sh` itself does not create (stdout only); README:85 one-liner assumes `logs/` exists (created by the driver's `mkdir -p`).

---

## 5. Issue list

### BLOCKER
None.

### MAJOR
None.

### MINOR

1. **`README.md:164` — bandwidth comparison slightly over-broad.**
   Text: "KC-P 不高于 C-P（两者持平）". In `maestro_lite/results/dataflow_eval.csv` pointwise_1x1 has KC-P `noc_bw_req_gbps` = 520.2 vs C-P 514.2 (+1.2 %); they are equal only in early_r50c1 (153.1), early_vgg16_c1 (191.2) and depthwise_3x3 (230.7), and KC-P is lower in late_vgg16_c11 (203.6 vs 1024.1). The judgment ("部分一致", KC-P never highest) is unaffected. Suggested wording: "KC-P 从不最高（早层/depthwise 与 C-P 持平，pointwise 高 1.2 %，晚层远低于 C-P）". `karimi_mult` README does not make this claim.

2. **Local absolute path + out-of-repo evidence references (D5 "无本机绝对路径").**
   - `maestro_lite/data/lab2_2_configs.csv:2` — `# Provenance: C:/Users/DELL/Documents/Qoder/2026-12-16/347c81ab/results/lab2_2/dse_<cfg>/summary.json`
   - `maestro_lite/README.md:45` — same absolute path.
   - Relative-to-session but out-of-repo citations `347c81ab/report/notes/lab22_cycle_model.md` / `lab22_dse_analysis.md` in `maestro_lite/README.md:224,229,263,283`, `maestro_lite/examples/validate_lab2.py:11-12,76,88`, `maestro_lite/maestro_lite/lab2.py:7,14`, and in the generated artifacts `maestro_lite/results/lab2_validation.json:20,40` and `maestro_lite/results/summary.json:624,644`.
   Not a secret and not a reproduction blocker (the CSV header already states the layer/RTL semantics), but the absolute path should be sanitized to a repo-relative description ("lab2_2 DSE archive snapshot; see data/lab2_2_configs.csv header") before publishing; changing the embedded notes strings requires editing the source and re-running `validate_lab2.py`/`run_all.py`.

3. **Stale precise timing attributed to `summary.json`.**
   `docs/reproduction_method.md:141` states "实测总耗时 3.41 秒（`fig4_fig5` 0.09 s、`dataflow_eval` 2.31 s、`lab2_validation` 0.91 s、`tests` 0.11 s，见 `maestro_lite/results/summary.json` 的 `run_time_seconds`）" and `verification/README.md:33` states "`run_time_seconds.total` = 3.41 s". The committed `maestro_lite/results/summary.json` actually has `total = 3.3556 s` with components 0.082 / 2.263 / 0.892 / 0.115. Timing is allowed to vary, but these two lines quote a precise value "from summary.json" that is not the value in the committed file; change to "约 3.4 秒" or to the committed figures.

4. **`verification/final_fix_verify.md` (created 23:16) is not indexed and breaks the stated layout.**
   - `README.md:27` lists `verification/` as `README.md` + `maestro_review.md` + `karimi_review.md`.
   - `verification/README.md:9-11` table lists only those three; `verification/README.md:13` says other records use `G_*.md` / `R1_*.md` / `R2_*.md` / `SIGNOFF.md` (per `docs/verification_plan.md:78`).
   Either add a row for `final_fix_verify.md` in `verification/README.md` §1 (and mention it in `README.md:27`) or rename/move it to the `R2_*.md` convention; leaving an unreferenced 14.6 KB record in `verification/` alongside an explicit "本目录文件" table is a traceability gap, not a numeric error.

5. **`docs/verification_plan.md` is still a pre-implementation plan and its paths do not match the final tree.**
   - `:3` baseline: "`maestro_lite/` 为空待生成；`karimi_mult/` 已有 `model/`…`verification/` 待建立" — false in final state.
   - `:9` `docs/spec_*.json`, `docs/vplan_*.md` (do not exist); `:12,:13,:72,:78` `verification/R*-*.md`, `verification/SIGNOFF.md`, `G_*.md` (do not exist; actual reviews are `maestro_review.md` / `karimi_review.md`).
   - Evidence column references `results/fig10-11*` (`:34`), `results/validation*` (`:35`), `results/table1*`, `results/table6*`, `results/table4*` (`:44-46`), `results/sweep*` (`:47`), `results/sharpening*` (`:50`) — none of these paths exist (actual: `results/dataflow_eval.*`, `results/lab2_validation.*`, `karimi_mult/results/summary.json`, `results/sweeps.*`, `results/image_metrics.*`).
   The plan is explicitly referenced from the README (`README.md:140`, `:207`) so a grader will read it; add a short "final layout" note or align the evidence paths.

### NOTE

1. **`make all` not runnable here.** `make` is not installed in the audit environment (Windows Git Bash), so `make all` could not be executed. The Makefile was inspected: recipes are tab-indented, `all: $(PYTHON) run_all.py`, `PYTHON ?= python`; it is equivalent to the verified `python run_all.py` and is documented only as an alternative in README:63 and `karimi_mult/README.md:88`.

2. **`README.md:131` + `scripts/run_synth_all.sh`.** README says "预期输出：`synth_all.log` 末尾为 `ALL_SYNTH_DONE`", but `run_synth_all.sh` prints the `=== SYNTH ... ===` blocks and `ALL_SYNTH_DONE` to stdout; it does not itself write `synth_all.log` (the committed file was captured with redirection). Suggest adding `| tee synth_all.log` (or "重定向到 synth_all.log") to the documented command.

3. **`README.md:174,198` / `karimi_mult/README.md:162` "ER 跨度约 5–6 pp".** Committed evidence: D1 across the 8192 orientation masks 61.86–66.95 % (5.09 pp); across 60 random D1 permutations 62.51–65.23 % (2.72 pp); D2 random 95.12–95.92 % (0.80 pp). `research/karimi_golden_check.md` reports 61–67.6 % (~6.6 pp). "约 5–6 pp" is a fair approximation for D1 masks/independent search but the repo's own 60-sample range is smaller; no numeric conflict with `golden_gate_debug.json`, which states "~6 pp across masks".

4. **Empty directories not tracked by git:** `docs/frames/` (empty, mtime 21:49; leftover from an earlier figure-extraction step) and root `scripts/` (empty, mtime 21:49). Neither is in the README §2 structure table; git will not push them, but they will show up if the deliverable is zipped. Removing them is optional.

5. **`README.md:85` single-variant command** writes `-l logs/xrun_mult_apx_d1.log`; `logs/` is only created by `run_sim.sh`'s `mkdir -p ... logs ...`, so the one-liner works after the driver has run once or after `mkdir -p logs dumps dumps_vcs`. Cosmetic.

6. **`.gitignore` / `papers/` wording and the transient temp file.** `README.md:221` says "`papers/` … 已被 `.gitignore` 排除", but `.gitignore:2-3` only ignores `papers/*.pdf` and `papers/*.txt` (not `papers/` itself). Nothing else is in `papers/`, so no PDF/text can leak; adding a `papers/` line would match the prose. Separately, `verification/_tmp_pptx_dump.txt` was present in the initial 23:14 listing and disappeared during the audit; the final scan at 23:20 found no temp/patch files. If it is re-created by the slide build, delete `C:\Users\DELL\Documents\Qoder\2026-12-16\paper-review-repro\verification\_tmp_pptx_dump.txt`; `slides/_patch_tmp.py` does not exist.

7. **`verification/README.md` status column** still shows D1/D2 "待复审" (`:61-62`) and D3/D7 "待签核" (`:63,:67`). This is honest (no sign-off was fabricated), but it predates the 23:15 slide rebuild and `final_fix_verify.md`; a one-line status refresh (or leaving it to the sign-off record) is optional.

8. **Ignored-but-present caches.** `__pycache__` dirs (5) and `maestro_lite/.pytest_cache/` exist on disk; all match `.gitignore` rules. `results/rtl_sim/logs/*.history` (16 files) match `*.history` and will be omitted from the commit; the corresponding `.log` files are present.

9. **Size.** ~43 MB outside `papers/`; `karimi_mult/results/rtl_sim` is 23 MB of golden/dump text (720 KB × 33 files) and `pdf_pages` 4.9 MB of derived page renders. No single file exceeds 2 MB. Acceptable for GitHub; mention only if a repo-size cap applies.

10. **No LICENSE file**, disclosed in `README.md:222`. Repo URL in `README.md:5-6,233` points to the intended GitHub destination (could not be verified without network/git).

---

## 6. What was verified as clean (for the record)

- Grader replay from a `papers/`-free copy: MAESTRO exit 0 (3.6 s, 14/14 tests, `ALL TESTS PASSED`, results reproducible byte-for-byte except timing); Karimi exit 0 (28.1 s with step 0 auto-skipped; 25.9 s as a standalone `karimi_mult/` copy; all 228 result files and 18 RTL files byte-identical to committed).
- Every numeric claim in `README.md` §5–§6, `maestro_lite/README.md`, `karimi_mult/README.md`, `docs/reproduction_method.md`, `verification/README.md` and the 10-slide PPTX agrees with `results/` (only MINOR-1/MINOR-3/NOTE-3 noted).
- Reviews are present, their MAJOR items are demonstrably fixed in code + results + docs, and their residual MINOR items are addressed; stale pre-fix numbers survive only inside the frozen review reports by design.
- Node evidence: `compare_xrun.json` (`all_pass: true`, 15 designs, 0 mismatches), `compare_vcs.json` (`all_pass: true`, 3 designs), Xcelium/VCS/Genus logs with tool banners and timestamps, 16 Genus report sets and `synth_summary.csv` matching `summary.json`.
- No secrets; no PDF/text outside ignored `papers/`; no temp files or patch scripts at audit close; no `__pycache__`/`.pyc` that would escape `.gitignore`.
