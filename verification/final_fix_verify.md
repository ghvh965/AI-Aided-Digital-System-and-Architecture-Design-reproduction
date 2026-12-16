# Final verification of review fixes — 2026-12-16

Scope: read-only verification of `maestro_lite/`, `karimi_mult/`, root `README.md`,
`docs/reproduction_method.md`, `verification/README.md` after the fixes for
`verification/maestro_review.md` and `verification/karimi_review.md`.
No repo file was modified; no git command was run. Executable checks were run with
`python -B` from the working tree or on a temp copy of `karimi_mult/`.

Overall: all MAJOR and MINOR items listed in the two reviews are FIXED. Only three
cosmetic residual observations remain (see "Residual observations", all MINOR/NOTE).

---

## 1. MAESTRO review items

### M1 — Fig. 6(d) check and disclosure — FIXED
- `maestro_lite/results/fig6_summary.json`: `fig6d_num_checks = 36`, 36 entries in
  `fig6d_checks`/`fig6d_expected` covering Input/Weight/Output × PE0–PE5 × t=0/1;
  `fig6d_mismatches = {}`; `fig6d_checks["O_PE3_t1"] = ["{0}","{0,1}","{1}","{2}"]`.
  `fig6d_note` discloses that the printed Cluster 1 t=1 Output X'=2 disagrees with
  the Fig. 6(a) loop nest `x'=x-s` (which gives X'=1) and states the enumerator follows
  the printed table.
- `maestro_lite/results/fig6_mapping.csv` rows 11–13 (cluster 1, t=1, PE3–5) now have
  `O_X_set = {2}`.
- `maestro_lite/results/summary.json` (`key_numbers.tier0`): `fig6d_checks=36`,
  `fig6d_mismatches=0`, `fig6d_paper_table_matched=true`,
  `fig6d_cluster1_t1_output_X="{2}"`, plus the same `fig6d_note`.
- `maestro_lite/examples/run_fig4_fig5.py` lines 238–284: explicit `PE_O_X` table
  (Cluster 0: 0/1, Cluster 1: 0/2), 36-item check loop, mismatches computed from the
  full expected dict (no cherry-picking), plus `fig6d_num_checks`.
- `maestro_lite/maestro_lite/model.py` `fig6_output_coords()` implements
  `x' = (x_start - s_start) * (cluster + 1)` with docstring citing the printed table and
  the loop-nest discrepancy. Independent snippet run (no file writes):
  `O_PE3_t1 = (1, 2)`, `O_PE0_t1 = (0, 1)`, `O_PE3_t0 = (1, 0)`; MAC total 15552 and
  all other 35 cells unchanged.
- `maestro_lite/tests/test_model.py::test_fig6_row_stationary` checks all four
  (cluster,t) output coordinate pairs and explicitly asserts
  `fig6_output_coords(st1[6].pe_chunks[0], 1) == (1, 2)`.
- `maestro_lite/README.md` §3.1 (lines 160–164) states the 36-item full-table check,
  "全表 0 处不一致", includes X'=2, and discloses the paper-internal loop-nest
  inconsistency and that the implementation follows the printed table; §2.1 line 78 and
  §4.6 (line 282) repeat the note. `run_all.py`/tests pass (14 × PASS, ALL TESTS PASSED).

### M2 — lab2 framing as white-box closed-form cross-check — FIXED
- `maestro_lite/results/summary.json`: key is now `lab2_crosscheck` (not `lab2_validation`)
  with `lab2_crosscheck_rows`; fields `whitebox_derived: true`, `cycle_model_kind`
  ("...NOT an independent MAESTRO directive-driven prediction"), `cycle_model_source`
  (cites `lab22_cycle_model.md §1.3/§1.5`), `analytic_cycles_note` (0% deviation is
  constructive), `naive_underprediction_pct_range: [-60.0, -5.2632]`,
  `naive_mean_abs_err_pct: 30.576`, `pareto_front_matches_lab2_2_report_front_of_8:
  true` (8 configs), `adp_area_x_cycles` OVL 10,044,862 vs TK9 14,263,520,
  `pareto_adp_recompute_note` ("consistency check... not a new finding").
- `maestro_lite/results/lab2_validation.csv`: header uses `analytic_cycles`,
  `analytic_abs_err`, `analytic_err_pct`, `whitebox_derived` (all `True`); no
  `model_cycles`/`predicted_cycles` remains (grep across maestro_lite clean).
- `maestro_lite/results/lab2_validation.json`: same `summary` fields
  (`whitebox_derived: true`, `cycle_model_kind`, `analytic_*`).
- `maestro_lite/maestro_lite/lab2.py`: module/function docstrings explicitly state
  white-box recomputation, algebraic identity with the lab2_2 note, constructive 0%.
- `maestro_lite/examples/validate_lab2.py`: module docstring (lines 1–24) and output
  labels use "closed-form recomputation / cross-check", "constructive 0%", "NOT an
  independent MAESTRO directive-driven prediction"; printed range/means match JSON.
- `maestro_lite/README.md`: §3.3 (lines 221–271) fully reframed (blockquote warning,
  naive −5.26%…−60.00% mean 30.6%, 9/9 decomposition, attribution to
  `lab22_dse_analysis.md §4` as "复算核对，不是本仓库的新发现", OVL 10.04M vs TK9
  14.26M, front of 8); §4.7 and §6 changelog consistent; §1/§3.3 table references use
  "交叉核对...非独立预测". No stale "independent prediction"/tautology claims found.
- `maestro_lite/run_all.py` docstring updated; test_model.py asserts
  `whitebox_derived is True` and `analytic_*` keys. Tests pass.

### MINORs — all FIXED
- m1 slack list: `maestro_lite/README.md` line 270–271 lists positive slack for
  P_OC1/2/3, P_OC3_TK2, P_OC3_TK2_OVL, plus P_OC3_TK3 (0.002 ns) and P_OC2_TK2
  (0.005 ns); matches `lab2_validation.csv`.
- m2 `bw_used` wording: README line 205 now says YR-P lowest in all 5 layers, C-P highest
  only in late layer (15.7 GB/s), X-P highest in the other 4; consistent with
  `summary.json`/`dataflow_eval.csv`.
- m3 typo: README line 162 fixed to "Y=0 / Y=1、X=0–2"; matches `fig6_mapping.csv`.
- m4 Table-1 lookup disclaimer: README line 159 says `table1_lookup` is printed for
  teaching reference only and NOT asserted against the classifier; explains paper-side
  1D wording mismatch. Code/CSV unchanged as lookup only.
- m5/m6 attribution: README lines 262–267 + §4.7 state ADP/Pareto is a recomputation
  check of `lab22_dse_analysis.md §4` ("不是本仓库的新发现"), cites the notes, adds
  TK3 second-lowest ADP (+6.4%, slack 0.002 ns).
- (NOTE n4 also resolved: `run_all.py` docstring no longer advertises `--no-plots`.)

---

## 2. Karimi review items

### MAJOR 1 — duplicate `cat` ≡ `chelsea` image — FIXED
- `karimi_mult/model/image_sharpen.py`: `IMAGES = ["astronaut", "coffee", "chelsea",
  "rocket", "stereo_motorcycle", "hubble_deep_field"]`; `stereo_motorcycle` uses left
  view `[0]`; `load_images()` asserts pairwise-distinct SHA-256 for both source and
  resized arrays. No `cat`.
- `karimi_mult/results/image_metrics.json`: `n_images=6`, `unique_images=6`,
  `images` list has no `cat`; `image_source_sha256` and `image_resized_sha256` each have
  6 distinct hashes; `summary` has 14 approximate variants (no Dadda in summary);
  D1 mean 29.9470 dB / 0.96858, D2 mean 24.1918 dB / 0.92728; floor sensitivity
  D1 29.737/0.96799, D2 24.072/0.92627; bias-corrected D1 b=256 no-DC 21.087/0.7235.
  `results/image_metrics.csv` written with 14 rows × 6 images.
- `karimi_mult/README.md` §7 (lines 225–238): lists 6 distinct images, explains cat≡chelsea
  exclusion and the SHA assert; table D1 29.95/0.9686, D2 24.19/0.9273; per-image PSNR
  and 5-image no-hubble means 27.92 / 23.36 dB match JSON; floor sensitivity 29.74/0.9680
  and 24.07/0.9263 match JSON; §8/§11 and limitations updated; no remaining `cat` as an
  image entry.
- `karimi_mult/results/summary.json` `image_sharpening`: D1 29.947/0.96858,
  D2 24.1918/0.92728, `n_approximate_variants_in_image_metrics=14`, `n_images=6`,
  `unique_images=6`, SHAs present, substitution note says cat is NOT used.
- `karimi_mult/results/README.md` lines 47–48 updated (14 variants × 6 distinct images,
  new means). Plots regenerated by temp `run_all.py` (output byte-identical for
  `image_metrics.json/csv`, `bias_analysis.json`, `error_pattern_analysis.json`).

### MAJOR 2 — assignment study double-swap search / port-swap claim — FIXED
- `karimi_mult/scripts/assignment_study.py` G.2 genuinely implements the two-swap
  neighbourhood: all ordered products `s2 o s1` of distinct single swaps (140×139 =
  19460), deduplicated via perm key (9534 unique two-swap assignments; 9675 unique total
  incl. identity + 140 singles); reports `n_with_ER_within_0.06_of_66.9`,
  `min_MED_among_ER_matching`, `closest_to_paper_MED_297.9`,
  `assignments_within_8_of_paper_MED`, `n_matching_paper_MED_and_ER`. Docstring states
  "No asymmetric box port-swap search is implemented and no claim relies on one."
- `karimi_mult/results/golden_gate_debug.json` `G_swaps.two_swap` contains generated
  fields (no hard-coded "session log" string): 19460 / 9534 / 9675, 2449 ER-matching,
  min MED among ER-matching 337.859375, closest MED 297.83984 with ER 65.09552%,
  124 within ±8 of 297.9 (ER 64.413–65.979), 0 both-match; `min_MED_overall` 290.81.
- `karimi_mult/README.md` §5.2(4) matches JSON value-for-value (+13.4% vs 297.9,
  2449, 124, 64.41–65.98%, 0 both-match) and explicitly says the asymmetric box
  port-swap search is NOT implemented and the old claim was removed. §5.2(5)/§10 use
  softened "所有已探索族中" and cite the D2-only witness wiring.
- `karimi_mult/scripts/make_summary.py` derives all counts/values from the JSON
  (`debug_summary`, `checks[].port_swap_search_implemented = False`), no literal
  9870/337.9. `karimi_mult/results/summary.json` matches (9534, 9675, 337.859,
  297.840/65.096%, `port_swap_search_implemented: false`).
- Reproduced by rerunning `run_all.py` on a temp copy: regenerated
  `golden_gate_debug.json` and `summary.json` are byte-identical to committed files
  (assignment step 8.02 s, exit 0).

### MINORs — all FIXED
- MINOR 3 ("15 variants"): README §7/§8.2/§11, results/README, summary.json now say
  14 approximate variants + exact Dadda reference (not in correlations); JSON
  `n_variants=14`, `note_variants` states Dadda excluded. `results/README.md` line 40/47
  consistent.
- MINOR 4 (ER range): README §5.2(2) now quotes 60-random D1 ER 62.51–65.23 (JSON
  62.5076–65.2344), 8192 masks ER 61.86–66.95 (JSON 61.8637–66.9540), D2 ER 95.12–95.92;
  explicitly states ER spans ~5–6 pp and ER match is NOT strong evidence for the
  assignment. Root README/docs echo this. "65.7" no longer appears.
- MINOR 5 (heatmap wording): README §7 last bullet now says small-operand corner is
  darker/lower |ED| (D1 corner ~11 vs global 353.7, D2 52.5 vs 428.5) but higher relative
  error; matches plot/data intent. No "较亮" left.
- MINOR 6 (PDAP wording): README §6.2 bullet now says D2/D1 PDAP ratio 0.371 slightly
  above paper 0.361, so overall not faster; explains PDAEP k=7 via k=6→7 PDAP ×0.57 vs
  MED ×1.27. `results/sweeps.json` comment (line 355) and `model/sweeps.py` note match.
- MINOR 7 (1 V): README §6.3 now says paper states 1 V DC supply but not toggle
  rate/frequency/wireload; our library is GPDK045 typical 1.2 V. summary.json
  `synthesis.flow.power_metric` matches.
- MINOR 8 (scp): README §4.2 now includes
  `scp -P 11136 results/rtl_sim/golden/*.txt <node>:karimi_repro/sim_work/golden/` and
  `mkdir .../{rtl/generated,tb,scripts,golden}`; matches `tb/run_sim.sh` header.
- MINOR 9 (stale genus.log): `karimi_mult/results/synth/run_d1/genus.log` is now the
  successful transcript (identical size/content to `stdout.log`, ends
  `POWER_REPORT_OK activity=0`, `SYNTH_DONE TOP=mult_apx_d1`, `Normal exit.`; the only
  `SYNTH_FAILED` occurrence is the echoed tcl catch-block source line 77). Timeline and
  numbers unchanged. `results/README.md` line 34 documents the restoration.
- MINOR 10 (run_all not self-contained): `karimi_mult/run_all.py` now checks for
  `../papers/karimi_approx_mult_arxiv2107.11881.pdf`; if absent and committed decode JSON
  exists it prints `[SKIP ...]` and continues. Tested on temp copy of `karimi_mult/`
  with no sibling `papers/`: **exit code 0, 28 s** (all 9 runnable steps `[OK]`,
  `ALL LOCAL STEPS DONE in 28.0 s`); regenerated `golden_gate_debug.json`,
  `image_metrics.json/csv`, `bias_analysis.json`, `error_pattern_analysis.json`,
  `summary.json`, `metrics_all.json`, `sweeps.json`, `synth_summary.json`,
  `rtl_sim/manifest.json` are byte-identical to committed files. README §4.1 wording
  matches this behavior.
- (NOTEs addressed as well: n=14/p-values and softened "最强" wording in README §8.2 +
  `statistics_note` in `bias_analysis.json`; D2-only witness wiring and "所有已探索"
  wording in README §5.2(5)/§10; Makefile header now "~30 s".)

---

## 3. Root docs consistency — FIXED (with tiny residual doc nits)
- Root `README.md` §5.1 (lines 150–156) and §6 summarize: Fig.6(d) 36 checks match printed
  table incl. X'=2 with loop-nest discrepancy disclosed; lab2 as white-box constructive
  cross-check (`lab2_crosscheck`/`analytic_cycles`/`whitebox_derived: true`), naive
  −5.26%…−60.0% mean −30.6%, ADP OVL 10.04M vs TK9 14.26M front of 8; §5.2 Karimi
  Table 4 ER-not-strong-evidence, 14 approx variants, new image means 29.95/0.9686 and
  24.19/0.9273, 6 distinct images incl. stereo_motorcycle, two-swap neighbourhood 9534,
  no "9870/337.9/port-swap". §3.3/§3.4 note the run_all skip-PDF behavior and the
  golden copy requirement.
- `docs/reproduction_method.md` lines 20, 123–124, 132–136, 150 updated with the fixed
  facts (36 checks/loop-nest note, white-box lab2, 6 distinct images, 14 approx variants,
  two-swap neighbourhood, 1 V vs 1.2 V, restoration note).
- `verification/README.md` lines 10–11, 38, 53–54, 75, 88 updated to the fixed facts and
  correctly describe the review reports as pre-fix audit records.
- No stale "1 处已披露差异", "0.000%" framed as prediction, old image numbers
  (29.93/0.9663/24.18/0.9261), "cat" as an image, or "9870/337.9" claims were found in
  these three files (grep-verified).

---

## 4. Residual observations (non-blocking, no review item left open)

1. **MINOR (doc timing):** root `README.md` line 59 and `docs/reproduction_method.md`
   lines 38 & 142 still say `karimi_mult/run_all.py` "约 37 秒", inherited from the
   pre-fix review run; measured now is 28 s without the PDF (karimi README and Makefile
   say "约 30 s"). Cosmetic inconsistency only.
2. **NOTE (wording):** root `README.md` line 39 and `docs/reproduction_method.md`
   line 141 say "脚本无随机数"; `scripts/assignment_study.py` uses a fixed seed
   `random.Random(4242)` for the 60 random permutations, so runs are deterministic but
   a seeded PRNG is present. Pre-existing phrasing, not a result change.
3. **NOTE (labeling):** `verification/README.md` row M6 lists `lab2_crosscheck` next to
   `results/lab2_validation.csv/.json`, while that key lives in `results/summary.json`
   (the validation files carry the same `whitebox_derived`/`analytic_*` fields). Minor
   index imprecision.

No BLOCKER or MAJOR issues remain; no new numerical or reproducibility errors were
introduced by the fixes (maestro tests 14/14 pass; karimi temp rerun exit 0 in 28 s and
byte-identical outputs).
