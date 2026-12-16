# Independent Review — Karimi multiplier reproduction (`karimi_mult/`)

Reviewer: independent reviewer agent (not the generator).
Scope: `karimi_mult/` (README.md, run_all.py, Makefile, model/, rtl/, tb/, scripts/, results/), cross-checked against `papers/karimi_text.txt`, `research/karimi_digest.md`, `research/digest_check.md`, `research/karimi_golden_check.md`.
Rules followed: no `karimi_mult/` file was modified; no git commands were run; all executable checks were done on a copy in a temp directory. Only this file was written.

Verdict: **PASS WITH FIXES** (no BLOCKER; 2 MAJOR, 8 MINOR, 5 NOTE — see §8).

---

## 1. Reproducibility

### 1.1 `python run_all.py` on a temp copy
- First attempt (copy of `karimi_mult/` alone, outside the repo) **failed at step 0, rc=1**: `scripts/extract_figures.py` line 19 opens `../papers/karimi_approx_mult_arxiv2107.11881.pdf` (`FileNotFoundError`). This is expected when the folder is copied out of the repo, but it means `run_all.py` is **not self-contained** despite README §4.1 ("cd karimi_mult; python run_all.py", "无需节点").
- Second attempt (temp copy + `papers/karimi_approx_mult_arxiv2107.11881.pdf` placed in sibling `papers/`): **exit 0, all 10 steps OK, 37.0 s** — matches README "约 37 s". Step times: extract 0.49 s, compressor 0.04 s, gen_rtl 0.65 s, metrics 1.14 s, sweeps 1.12 s, image 13.41 s, bias 1.54 s, assignment 18.46 s, parse_synth 0.05 s, summary 0.05 s.

### 1.2 Regenerated vs committed outputs
Byte-identical (`cmp`) after regeneration in temp: `metrics_all.json`, `sweeps.json`, `sweeps_fig8.csv`, `sweeps_fig10.csv`, `image_metrics.json`, `image_metrics.csv`, `bias_analysis.json`, `bias_correction.csv`, `error_pattern_analysis.json`, `golden_gate_debug.json`, `synth_summary.csv`, `synth_summary.json`, `summary.json`, `ed_hist_d1_d2.csv`, `fig_structures.json`, `fig_vector_decode.json`, `rtl_sim/manifest.json`; `diff -rq rtl` and `diff -rq results/rtl_sim/golden` empty. No drift, no hidden hand-edited results.

### 1.3 README commands / paths
- Individual commands in README §4.1 are exactly the steps `run_all.py` runs with cwd=`karimi_mult`; all succeed.
- README §4.2 (node sim): `tb/run_sim.sh` header says it expects `rtl/`, `tb/tb_mult.v`, `golden/<variant>.txt`, `scripts/compare_golden.py` in the cwd. The README `scp` line copies `rtl/*.v rtl/generated/*.v tb/tb_mult.v tb/run_sim.sh scripts/compare_golden.py` but **omits the golden vectors** (`results/rtl_sim/golden/*.txt`); following README literally gives "golden missing" failures in `compare_golden.py`. (MINOR-8)
- `Makefile` targets match scripts; comment says "~1-2 min" vs README 37 s (NOTE).

### 1.4 RTL simulation evidence (`results/rtl_sim/`)
- `manifest.json`: 15 variants (Dadda, D1, D2, 6× f8a/b/c/e/f/g, 6× f10a/b/c/d/e/g) with metrics + golden SHA-256.
- `compare_xrun.json`: `all_pass: true`, **15/15 variants bit-exact, 65536 compared, 0 mismatches**, golden SHA == RTL dump SHA for each; `exact_product_mismatches`: D1 43879 (= 66.9540%×65536), D2 61896, Dadda 0.
- `compare_vcs.json`: `all_pass: true` for Dadda/D1/D2, same hashes.
- Logs: 15 `xrun_*.log` each contain `SIM_DONE VECTORS=65536 EXACT_MISMATCHES=...`; Dadda `EXACT_MISMATCHES=0 EXACT_PASS=1`; VCS compile log shows `Chronologic VCS Q-2020.03-SP2-7_Full64`, xrun log sources `/opt/eda/Cadence/XCELIUM2109/...`; 15 dumps / 15 golden / 3 VCS dumps all exactly 65536 lines; `logs/compare_xrun.txt` ends `ALL_BIT_EXACT_PASS`.
- `tb/tb_mult.v` correct: loops i (a) outer, j (b) inner, `#1`, writes `"%02x %02x %04x"`, computes `expected = i*j` for all variants (approx variants legitimately print `EXACT_CHECK FAIL`, Dadda `PASS`). Order matches `scripts/rtl_emit.py`/`gen_rtl.py` golden ordering. `scripts/compare_golden.py` compares hex strings and counts exact mismatches; logic is correct.
- `tb/run_sim.sh` is coherent; minor: does not check `xrun`/`vcs` return code directly (only checks dump exists) — acceptable.

### 1.5 Synthesis evidence (`results/synth/`)
- 16 run dirs (`dadda_exact, d1, d2, f8a..g, f10a..g, cell_comp332`), each with `area.rpt, timing.rpt, power.rpt, gates.rpt, qor.rpt, check_design.rpt, stdout.log, genus.log`; `synth_all.log` ends `ALL_SYNTH_DONE`; all 16 `stdout.log` contain `POWER_REPORT_OK activity=0` and `SYNTH_DONE`.
- Spot checks report vs `synth_summary.csv`:
  - Dadda: area 136 cells / 443.369 µm², Data Path 1613 ps, Subtotal 1.82538e-08+1.13942e-05+1.56278e-05 = 2.70402e-05 W → CSV 443.369 / 1.613 / 27.022 µW / 0.0183 µW. Match.
  - D1: 193 / 392.907, Data Path 1121 ps, 2.54602e-05 W → CSV 392.907 / 1.121 / 25.4424 µW. Match; area breakdown lists 7× `comp_3_3_2`-family boxes, `comp_1_3_2`, 2×`comp_3_2_2_nocin`, `comp_1_2_2_nocin` — consistent with the Fig. 8(d) netlist.
  - D2: 108 / 243.350, 1056 ps, 1.61806e-05 W → CSV 243.35 / 1.056 / 16.1697 µW. Match.
  - f8e (192 / 391.505 / 914 ps / 2.49201e-05) and f10g (77 / 193.016 / 980 ps / 1.25186e-05) also match CSV.
- `gates.rpt` cell mixes are plausible (Dadda: 48 ADDF, 8 ADDH, 64 NOR2, 16 INV = 136; D1: 12 ADDF, 2 ADDH, 64 NOR2, XOR/XNOR/OAI gates = 193).
- `synth_genus.tcl` in repo matches the tcl echoed in the successful `stdout.log` (including failed `set_switching_activity` attempt and `report_power`); Genus banner `19.17-s144_1`; QoR timestamps 02:35:28–02:35:44 pm. **But** `run_d1/genus.log` (mtime 22:34:14) is a stale transcript of an earlier failed attempt and ends with `SYNTH_FAILED: invalid command name "set_activity_ok"`, while the reports and `stdout.log` (22:35:36–38) are from the successful rerun. Evidence-hygiene defect only, numbers unaffected. (MINOR-9)

---

## 2. Code correctness spot-check

### 2.1 Compressor model vs Fig. 2(b)
- `model/compressor_model.py` `approx_comp` and `model/mult_model.py` `simulate()` ("comp" op) and `rtl/comp_3x3_2.v` / `rtl/approx_comp_derived.v` all implement `s_a = XOR(a)`, `c_a = maj(a)`, `s_b = XOR(b)` / `c_b = maj(b)`; with Cin: `Sum = s_a^Cin`, `Carry = s_b|c_a|(s_a&Cin)`, `Cout = c_b`; without Cin: `Sum = s_a`, `Carry = s_b|c_a`. Matches Fig. 2(b) structure (FA(b)+FA(a)+HA(Cin)+OR3) and the module headers/docstrings.
- **Independent re-implementation** (temp script `indep_check.py`, not the repo code) of the Fig. 2(b) cell reproduces:
  - Table 1 (3,3:2): 32 grouped rows, **48/128 wrong (3/8)**, |ED| ∈ {2,4} with counts 44/4, MEDC = 13/16 = 0.8125, max error 10, NEDC = 13/160 = 0.08125; all errors are underestimates (exact−inexact ∈ {0,2,4}); paper's printed ED is inexact−exact (−2/−4), as README states.
  - Table 6: all eight NEDC values exactly: 13/160 (0.08125), 1/18 (0.055556 = printed 0.0555), 1/32 (0.03125), 13/128 (0.101562 = 0.10156), 1/14 (0.071429), 13/96 (0.135417), 1/10, 1/16; wrong counts 48/128, 16/64, 4/32, 24/64, 8/32, 12/32, 4/16, 1/8; max errors 10, 9, 8, 8, 7, 6, 5, 4; all one-sided underestimates. `results/logs/compressor_model.log` prints `ALL TABLE 6 MATCH: True`.

### 2.2 D1/D2 netlists vs digest and independent simulation
- Line-by-line comparison of `build_design1()`/`build_design2()` with `research/karimi_digest.md` §4.4/§4.5: stage-1 boxes (I1..I7 shapes/column pairs/rows/Cin cascade E5→I7→I6→I5→E10; I4→I3→I2), exact chain (4:2@10 ← I5.Cout, 4:2@11, 4:2(3PP)@12, FA@13), pass-through accounting (uses all 64 PPs, per-column counts asserted 1,2,3,3,3,3,3,3,3,2,2,2,2,2,2), stage-2 boxes S1(3,2:2@(2,1))→S2(4,3)→S3(6,5)→S4(8,7) cascade + RCA cols 9..14, F0 pass. D2: kept PPs F0..F6 (row 7−c), FA@7 on col7 r5–7, I4'@(9,8) Cin=FA7.C, I3'@(8,7) Cin=0, I2'@(10,9) Cin=I3'.Cout, I1'@(8,7) no Cin, exact chain @10..13 Cin=I4'.Cout, S4' 3,3:2 (Cin 0) @(8,7), RCA 9..14. All match the digest and fig decode.
- **Independent Python implementation** (temp script, separate code written from digest spec, canonical PP map pp(c,k)=A_i&B_j, i ascending): D1 **MED 353.7031, NED 5.4395e-3, ER 66.9540%, MaxED 4240, 0 overestimates, 43879 errors**; D2 **MED 428.5312, NED 6.5903e-3, ER 94.4458%, MaxED 4226, 0 overestimates, 61896 errors**; matches `results/rtl_sim/golden/mult_apx_d{1,2}.txt` **65536/65536**. Matches `research/karimi_golden_check.md` §3 exactly (canonical rows) and `metrics_all.json` / README §5.2.
- `rtl/mult_apx_d1.v`, `mult_apx_d2.v`, `rtl/generated/*.v` are regenerated from the same netlists and bit-identical to committed; RTL ↔ Python verified by Xcelium/VCS (above). No wiring bug found relative to the decoded figures/digest.
- Dadda: `scripts/gen_rtl.py` `build_dadda_exact()` builds 8→6→4→3→2 tree + RCA and asserts Python result == exact for all 65536; RTL `EXACT_MISMATCHES=0`, golden SHA match. `metrics.py` uses `ed0=zeros` as Dadda reference, backed by this assertion. OK.
- Exact 4:2 in model/RTL: `Cout=maj(x1,x2,x3)` (Cin-independent), `Sum=s3^x4^cin`, `Carry=maj(s3,x4,cin)`, satisfies x1+x2+x3+x4+cin = Sum+2·Carry+2·Cout (model asserts); matches digest's value-conservation requirement (digest snippet bug flagged in `karimi_golden_check.md` §5.3 was correctly avoided).

### 2.3 README §5.2 numbers vs `metrics_all.json`
- D1 353.7031 / 5.4395e-3 / 66.9540% / MaxED 4240 / std 500.56 / mean signed 353.70; D2 428.5312 / 6.5903e-3 / 94.4458% / MaxED 4226 / std 502.17 — all match README table and text.
- Deviations vs paper Table 4 (297.9 / 4.58e-3 / 66.9; 409.7 / 6.30e-3 / 94.5): +18.7% / +18.7% / +0.05 pp and +4.6% / +4.6% / −0.05 pp; arithmetic correct. Paper Table 4 values confirmed in `papers/karimi_text.txt` lines 1312–1326. Mismatch is explicitly disclosed in README §5.2, §10, §11 and `summary.json` (`exact_match: false`, status MISMATCH). Honest.

---

## 3. Golden-gate analysis

- `results/golden_gate_debug.json` exists and contains:
  - A row-order: D1 353.703125 / 66.95404 / 0 over; D2 428.53125 / 94.44580 / 0 over.
  - B uniform reversal: identical (A↔B transpose; mathematically exact).
  - C 8192 per-column orientation masks: MED 280.367–353.703, ER at MED-min 61.96, ER at MED-max 66.954; 128 masks with ER within 0.06 of 66.9 have MED 353.625–353.703 (i.e. none near 297.9).
  - D 1024 Cin-cascade toggles: 0 configs match; closest ER = all-links-on (353.70/66.954).
  - E stage-2 cascade off: 372.816 / 74.413 (matches independent checker's "Cins tied 0, R9 still from S4.Cout" 372.8164 / 74.4125 exactly).
  - F 60 random permutations: D1 MED 281.34–360.20, ER 62.51–65.23; D2 MED 358.25–439.17, ER 95.12–95.92; corr(D1MED,D2MED)=0.99907; D2−D1 gap 74.78–79.42 vs paper 111.8.
  - G 140 single swaps: 69 with ER within 0.06 of 66.9, min MED among them 341.703; three min-MED single swaps listed.
- `scripts/assignment_study.py` genuinely computes A–G (single swaps). It does **not** compute the 9870 double swaps, and nothing in the repo computes "asymmetric box port swaps" (`非对称盒端口互换`): `golden_gate_debug.json` only carries a hard-coded string `"double_swaps_note": "... (see session log): best MED ... 337.9"`, and `summary.json`/`make_summary.py` line 79 hard-code "140 single + 9870 double swaps". No session log is in the repo. (MAJOR-2)
- README §5.2(2) "随机分配下 ER 62–65.7": the committed 60-sample JSON gives 62.51–65.23; 65.7 is not traceable (independent 20k random gives 61.65–66.77). (MINOR-4)
- Soundness of the explanation: **sound overall**. `research/karimi_golden_check.md` (independent, exhaustive over 20k random, 20,736 contiguous blocks, all 506,880 block×mask combos, all 8192 Cin subsets, and SA) finds: D1 MED≈297.9 always comes with ER ≤ ~65% (SA max 64.89%), ER≈66.9 only with MED ≥ ~337 (generator single-swap 341.70, double-swap note 337.9); no D1 pair match; D2−D1 gap ~75–80 for all explored assignments. `research/digest_check.md` independently confirms the digest's "assignment doesn't matter" claim is wrong and the Table 4 pair is not reproduced from the netlists alone. So the generator's row-order assignment is a legitimate figure-faithful choice, not a wiring bug, and the conclusion "no explored assignment/structure matches D1 MED=297.9 with ER=66.9" holds.
- Nuances to state more carefully:
  - `karimi_golden_check.md` §4 found a specific non-canonical PP wiring that reproduces **D2's** Table 4 triple exactly (MED 409.6719, NED 6.3002e-3, ER 94.4885%; D1 under that wiring = 332.07 / 64.35%). So D2's triple alone is attainable (by an arbitrary wiring); only the joint D1+D2 Table 4 pair is not. README §5.2(5) says "Table 4 的 D1/D2 MED/NED ... 与其图面网表+统一 PP 分配存在不一致" — compatible, but it could cite this explicitly. (NOTE)
  - "超出任何单一公共 PP 分配可达范围" is proven only over explored families, not all permutations; soften "任何" → "所有已探索". (NOTE)
  - Because ER varies ~61–67.6% across legal assignments (independent check), the row-order ER match (66.954 vs 66.9) is weaker evidence than MED would be; README does label ER "不敏感", but the paper's ER values are inside the range of other assignments too, so ER match should not be presented as validation of the assignment. (NOTE/MINOR-4)
  - `karimi_golden_check.md` and my independent implementation both match the generator's D1/D2 canonical numbers exactly; `digest_check.md` B22 reports slightly different "natural ordering" numbers (D1 351.20 / 66.58) — a convention difference in that checker, not a generator error.

---

## 4. Synthesis ratio table (README §6.3) vs `synth_summary.csv`

| Item | CSV | README | OK |
|---|---|---|---|
| Dadda cells/area/delay/Pdyn/Pleak/PDP/PDAP | 136 / 443.369 / 1.613 / 27.022 / 0.0183 / 43.616 / 19.338 | 136 / 443.37 / 1.613 / 27.02 / 0.018 / 43.6 / 19.3 | ✔ |
| D1 | 193 / 392.907 / 1.121 / 25.442 / 0.0178 / 28.541 / 11.214 / MED 353.703 / PDAEP 3.966 | 193 / 392.91 / 1.121 / 25.44 / 0.018 / 28.5 / 11.2 / 353.7 / 3.97 | ✔ |
| D2 | 108 / 243.350 / 1.056 / 16.170 / 0.0109 / 17.087 / 4.158 / MED 428.531 / PDAEP 1.782 | 108 / 243.35 / 1.056 / 16.17 / 0.011 / 17.1 / 4.16 / 428.5 / 1.78 | ✔ |
| comp_3_3_2 | 11 / 24.983 / 0.302 / 1.712 / 0.0012 / 0.517 | 11 / 24.98 / 0.302 / 1.71 / 0.001 / 0.5 | ✔ |
| D1 ratios vs Dadda | delay −30.502%, area −11.381%, power −5.843% | −30.5% / −5.8% / −11.4% (order 延迟/功耗/面积) | ✔ |
| D2 ratios vs Dadda | delay −34.532%, area −45.113%, power −40.161% | −34.5% / −40.2% / −45.1% | ✔ |
| Paper ratios (recomputed) | D1: 0.85/1.26−1=−32.54%, 373.90/582.33−1=−35.79%, 786/1040−1=−24.42%; D2: 0.80/1.26−1=−36.51%, 229.31/582.33−1=−60.62%, 492/1040−1=−52.69% | −32.5/−35.8/−24.4; −36.5/−60.6/−52.7 | ✔ |

(Note the two rows order the ratios differently: "本复现" row is 延迟/功耗/面积, "论文" row is 延迟/功耗/面积 as well — consistent; §11 uses 延迟/面积/功耗 — also consistent with its own numbers.)
- Ordering claim (D2 < D1 < Dadda for delay/area/power/PDP/PDAP) holds numerically in CSV.
- Power methodology caveat: disclosed in README §6.3 ("Genus 无向量默认活动度模型"), §9.6, §10, `results/README.md`, `summary.json.synthesis.flow.power_metric`. Logs confirm `ACTIVITY_CMD_FAILED: invalid command name "set_switching_activity"` and `POWER_REPORT_OK activity=0` for all 16 runs, and `power.rpt` totals match CSV. Caveat is adequately disclosed.
- Wording bug: §6.3 line 207 says "论文未给切换率/1 V 电压条件"; the paper **does** state a 1 V supply (`digest_check.md` B26; README §9.6 itself says "论文 1 V DC"); only toggle rate/frequency/wireload are unstated. (MINOR-7)

---

## 5. Sweeps (README §6.1/§6.2) vs `sweeps.json`/CSVs

- Fig. 8: all 7 rows (MED, ER, area, delay, PDAP*, PDAEP*) and paper Fig. 9 PDAEP column match `sweeps_fig8.csv`. `PDAEP_min_at_4_components: true` (values 12.89, 8.19, 5.21, **3.97**, 4.47, 4.15, 4.02; argmin n=4). `MED_step_at_5_components: true` (353.70→500.90, ratio 1.41615 = +41.6%). Delay drop 1.121→0.914 ns (−18.5%) matches CSV; ramp from 6-cell RCA to 4-cell RCA is visible in CSV (`finish_box_chain` f_low shifts 9→11).
- Fig. 10: all 7 rows match `sweeps_fig10.csv`; `MED_strictly_increasing: true` (354.08, 355.30, 358.77, 366.73, 385.95, 428.53, 544.50), `PDAP_strictly_decreasing: true` (10.77, 10.08, 8.86, 7.45, 5.96, 4.16, 2.37), `PDAEP_argmin_k: 7`. Paper digitized MED column (300.2…509.0) is a hard-coded read-off in `sweeps.py`; consistent with digest's approximate read-offs (~298…~520) within read-off error.
- "k=1→7 放大 1.70× vs 本实现 1.54×" (509/300.2 = 1.695; 544.5/354.08 = 1.538) ✔. "绝对 MED 偏高 5–19%" (4.6–17.9%) ✔. "D2/D1 MED 1.21 vs 1.375" ✔. "PDAP 比 0.361 vs 0.371" ✔.
- Inconsistency: §6.2 bullet says "本流程 PDAP 下降更快" (and `sweeps.py` comment "our PDAP falls faster than the paper's") while the same section's D2/D1 PDAP ratio is 0.371 vs paper 0.361 (ours slightly *slower* overall). The real driver of PDAEP_min at k=7 is our k=6→7 PDAP drop (4.16→2.37, ×0.57) vs MED rise (×1.27). Fix wording. (MINOR-6)
- Caveat (not an error): synthesis numbers used for PDAP/PDAEP inherit the vectorless default-activity power; README §6.3 discloses this, §6.1/§6.2 tables are marked `*`.

---

## 6. Image experiment (README §7/§8)

- Pipeline matches paper eqs. (12)–(14): G matrix row sums 17/66/107/66/17 = 273; `B=round_half_up(Σ G·I /273)` clipped; `S=clip(round_half_up(I+1.5(I−B)),0,255)`; per-channel 8-bit; 2-px edge replicate; PSNR/SSIM vs exact-sharpened reference with skimage defaults (`channel_axis=2, data_range=255`, win_size 7). Floor/truncation sensitivity computed. Code is correct (`bias_analysis` DC compensation subtracts `25*b` from numerator because 25 tap multipliers each add b, while G sums to 273 — correct).
- `image_metrics.json` values match README: D1 mean **29.931 dB / 0.9663**, D2 **24.183 dB / 0.9261** (vs paper Table 5 D1 28.29 / 0.946871, D2 22.47 / 0.892929 — values confirmed in paper text lines 1747–1774). Per-image PSNR/SSIM, 5-entry no-hubble means (27.91 / 23.35), floor sensitivity (D1 29.72/0.9658, D2 24.06/0.9251) all match JSON.
- **Defect**: `skimage.data.cat()` is byte-identical to `skimage.data.chelsea()` (verified: same shape 300×451, `np.array_equal == True`, docstring "Chelsea the cat"). The "6 substitute images (astronaut, coffee, chelsea, rocket, cat, hubble_deep_field)" are therefore **5 unique images with one duplicated**; `image_metrics.json`/`image_metrics.csv` list chelsea and cat with identical numbers (D1 27.4576/0.9589, D2 22.9653/0.9429). The 6-entry means (29.93/24.18) double-weight that image; deduplicated 5-image means are 30.43 dB/0.9678 (D1) and 24.43 dB/0.9227 (D2); the "去掉 hubble 后 5 图均值" is effectively 4 unique images (28.01/23.45 dB). Absolute conclusions (ordering, magnitude, paper comparison) survive, but the "6 张图" claim is false and the reported means are for a 5-unique-image sample. Substitute-image caveat itself is honestly disclosed. (MAJOR-1)
- **"15 个变体" overstatement**: README §7 ("全部 15 个变体的 PSNR/SSIM 已计算并用于第 8 节相关性分析"), §8.1 ("全部 15 个变体 ... 100% 只低估"), §8.2 ("用 15 个变体作为误差图样库") are wrong: `image_metrics.json["summary"]` and `bias_analysis.json["signed_error"]` contain **14 approximate variants** (D1, D2, 6 f8, 6 f10); the 15th RTL variant is the exact Dadda reference (PSNR ∞, ED=0, not in the correlation). Verified correlation is computed on 14 points. (MINOR-3)
- Bias analysis numbers supported by `bias_analysis.json` / `image_metrics.json`: all 14 approx variants have 0 overestimates; D1 mean signed 353.70, std 500.56; D2 428.53, std 502.17. D1 b=256: MED 353.70→319.73 (−9.60%), ER 66.954→86.545%; D2 b=248 (grid best; median ED 246): MED 428.53→321.57 (−24.96%), ER 94.446→99.73% (grid step 8; median-b ER 99.79%). Image: D1 b=256 no DC compensation PSNR 20.979 / SSIM 0.729; DC-compensated 29.931 / 0.966 (identical to baseline). All match README text.
- Error-pattern correlations (`bias_analysis.json`, recomputed independently with scipy on the 14 points): kernel-weighted MED Spearman −0.7363 (p=0.0027), global MED/NED −0.6484 (p=0.0121), ER −0.1780 (p=0.543), MED_small_0_41 −0.062 (p=0.834), corr(|ED|,product) +0.429 (p=0.126). README numbers correct. Caveat: with n=14 the −0.736 vs −0.648 difference is untested and almost certainly not significant; "最佳预测" should carry p-values/n and "supporting" wording rather than ranking claim. (NOTE-11)
- Operand profile claims: ≤41 MED 41.09 vs 110.46 (2.69×), kernel-weighted 165.42 vs 237.89 (1.44×), relative error 9.78% vs 26.29%; examples f8a (MED 1130.24, PSNR 27.08) vs f8c (459.34, 26.65), f8b (727.97, 27.12) vs f8g (451.56, 24.34) — all confirmed.
- README §7 heat-map description "小操作数（左/下边界）区域在 D1/D2 均较亮" is wrong for the plotted |ED| map: corner [0:16,0:16] mean is 11.2 (D1) / 52.5 (D2) vs overall 353.7 / 428.5, i.e. the small-operand corner is **darker** (lower absolute error); what is higher there is relative error (and D2 is much worse than D1). (MINOR-5)

---

## 7. README traceability summary

Traced and correct: all compressor Table 1/Table 6 numbers; D1/D2 MED/NED/ER/MaxED/std/signed mean; RTL PASS claims and 43879 mismatch; synthesis table and ratios; sweeps tables and all four assertions; image means/per-image/floor sensitivity; bias-correction numbers and DC-compensation result; correlation coefficients; operand-profile numbers; paper values (Table 4/5, ratios, Fig. 9/11 read-offs).

Not traceable / inaccurate in README:
- "9870 双交换 → 337.9" and "非对称盒端口互换" (MAJOR-2);
- `cat` = `chelsea` duplicate → "6 张替代图" means (MAJOR-1);
- "15 个变体" in §7/§8 (MINOR-3);
- "随机分配下 ER 62–65.7" (MINOR-4);
- heatmap "较亮" (MINOR-5);
- "本流程 PDAP 下降更快" (MINOR-6);
- "论文未给切换率/1 V 电压条件" (MINOR-7);
- scp line missing golden vectors (MINOR-8);
- `run_all.py` depends on `../papers/*.pdf` (MINOR-10 / NOTE);
- stale `run_d1/genus.log` (MINOR-9).

Inputs/assumptions/limitations in §9/§10 are otherwise candid and match the artifacts; no fabricated results detected.

---

## 8. Issues list

### BLOCKER
None.

### MAJOR
1. **Duplicate substitute image (`cat` ≡ `chelsea`)** — `model/image_sharpen.py` line 52 (`IMAGES = [..., "chelsea", ..., "cat", ...]`), `results/image_metrics.{json,csv}`, README §7/§9.7/§11. `skimage.data.cat()` and `skimage.data.chelsea()` are the same 300×451 photo; "6 images" = 5 unique, and the reported means double-count one image (6-entry D1 29.93/0.9663, D2 24.18/0.9261 vs 5-unique 30.43/0.9678 and 24.43/0.9227; no-hubble "5-image" mean is really 4 unique).
   Fix: replace `cat` with a distinct scikit-image color image (e.g., crop of `data.stereo_motorcycle` or `data.eagle`/`data.rocket` variant), rerun `image_sharpen.py`/`bias_analysis.py`, update README/§11/summary.json numbers and the "6 images" wording.
2. **Golden-gate search claims not backed by committed code/results** — README §5.2(4) ("140 单交换 + 9870 双交换 ... 最优（双交换）MED 仅 337.9", "非对称盒端口互换"), `scripts/make_summary.py` line 79, `results/summary.json`, `results/README.md` line 19. `scripts/assignment_study.py` computes only 140 single swaps; `results/golden_gate_debug.json` carries a hard-coded `"double_swaps_note" ... "(see session log)"` with no session log, and no port-swap experiment exists anywhere. Conclusion itself is corroborated by `research/karimi_golden_check.md` (exhaustive + SA) and by the single-swap result (341.70), so this is a traceability defect, not a wrong conclusion.
   Fix: implement double-swap enumeration (and either implement or delete the port-swap claim) in `assignment_study.py` and store real fields in `golden_gate_debug.json`/`summary.json` (auto-generated, not string-literal); or remove the 9870/337.9/port-swap claims from README and cite `karimi_golden_check.md` instead.

### MINOR
3. "15 个变体" in image/bias analysis — README §7 line 227, §8.1 line 235, §8.2 line 241, §11 line 278. Only 14 approximate variants are in `image_metrics.json`/`bias_analysis.json`; Dadda is the exact reference. Fix wording ("14 个近似变体 + 精确 Dadda 参照").
4. Untraceable ER range / ER sensitivity wording — README §5.2(2) "随机分配下 ER 62–65.7"; committed 60-sample JSON = 62.51–65.23 (independent 20k random 61.65–66.77; contiguous blocks 60.71–67.59). Also "ER 不敏感" understates that ER spans ~6 pp and that paper ER values fall inside many assignments' ranges. Fix: quote the JSON range, quantify ER range across C/F, and avoid using ER match as validation.
5. Heat-map description wrong — README §7 line 228: small-operand (left/bottom) area is **darker**, not 较亮 (corner |ED| 11.2/52.5 vs global 353.7/428.5); only relative error is higher. Fix wording.
6. "PDAP 下降更快" inconsistency — README §6.2 line 189 and `model/sweeps.py` line 127 comment contradict the section's own D2/D1 PDAP ratio (ours 0.371 vs paper 0.361). Fix: state the actual reason (our k=6→7 PDAP drops ×0.57 vs MED ×1.27, so PDAEP keeps falling to k=7).
7. "论文未给切换率/1 V 电压条件" — README §6.3 line 207. Paper does state 1 V supply (`digest_check.md` B26; README §9.6 agrees); only frequency/toggle rate/wireload are unstated. Fix wording.
8. Node-sim instructions incomplete — README §4.2 scp line omits `results/rtl_sim/golden/*.txt`, which `tb/run_sim.sh`/`compare_golden.py` require in cwd. Add the golden copy (and target layout) to the example.
9. Stale failed Genus transcript — `results/synth/run_d1/genus.log` ends `SYNTH_FAILED: invalid command name "set_activity_ok"` (older tcl, mtime 22:34:14) while `run_d1/stdout.log` and all reports are from the successful rerun (22:35:36–38). Replace with the successful transcript or delete; otherwise it looks like D1 synthesis failed.
10. `run_all.py` not self-contained — `scripts/extract_figures.py` line 19 reads `../papers/karimi_approx_mult_arxiv2107.11881.pdf`; copying `karimi_mult/` alone (as the audit did) gives rc=1 at step 0. README says "全部内容均在 karimi_mult/ 下从零实现" and "无需节点". Fix: document the `../papers` requirement (or skip figure decode when PDF absent / cache `fig_*.json`).

### NOTE
11. Spearman comparison n=14: kernel-weighted MED −0.736 (p=0.0027) vs global MED −0.648 (p=0.012); the ordering between the two is not statistically tested. README should give n and p-values and soften "最佳预测".
12. "D2−D1 = 111.8 超出任何单一公共 PP 分配可达范围" — supported only over explored families (60 random in repo; 20k random + 506,880 exhaustive blocks + SA in `karimi_golden_check.md`); soften "任何" → "所有已探索". Also cite that `karimi_golden_check.md` found a D2-only witness wiring (409.67 / 6.3002e-3 / 94.4885%, D1 under it = 332.07 / 64.35%) — the generator's statement stays compatible but is more precise if it says the joint D1+D2 pair is unattainable.
13. ER rounding nuance: D1 66.954 rounds to 67.0 (paper prints 66.9, i.e. truncation/rounding interval [66.85, 66.95)); D2 94.446 is 0.004 below the 94.45 rounding threshold. "Match ≤0.06 pp" is defensible; mention paper prints 1 decimal.
14. `Makefile` header says "~1-2 min" vs measured 37.0 s / README "~37 s".
15. Fig. 11 and Fig. 9 paper reference curves are hard-coded read-offs (`model/sweeps.py` lines 34–35) with no calibration script in repo (only `pdf_pages/fig11_stitched.png`); acceptable as labelled approximations, but note they are not regenerated. `results/synth/run_*/mapped.v` (written by tcl line 44) was not copied back; tcl was exercised as shown by stdout logs.

---

## 9. Verdict

**PASS WITH FIXES.** Core technical work is correct and reproducible: `run_all.py` exit 0 in 37.0 s with byte-identical regeneration of all local artifacts; compressor Table 1/Table 6 and D1/D2 bit-level netlists verified by an independent implementation; Dadda exact; RTL evidence complete (15/15 Xcelium, 3/3 VCS, 65536 vectors, bit-exact, real tool logs); synthesis reports match parsed CSV and ratio arithmetic; sweeps and image/bias numbers trace to JSON; Table 4 mismatch is honestly disclosed and the golden-gate explanation is sound and independently corroborated by `research/karimi_golden_check.md`. Fixes required for the duplicate image (`cat` ≡ `chelsea`), the non-reproducible double-swap/port-swap search claims in README, and the listed wording/count inaccuracies before the claims are fully clean.
