# Independent review — `maestro_lite` (MAESTRO MICRO-2019 reproduction)

**Reviewer role:** independent verifier (not the generator).
**Date:** 2026-12-16.
**Target:** `C:\Users\DELL\Documents\Qoder\2026-12-16\paper-review-repro\maestro_lite\`
(`README.md`, `run_all.py`, `maestro_lite\` package, `examples\`, `tests\`, `data\`, `results\`).
**References:** `papers\maestro_text.txt`, `papers\maestro_micro2019_arxiv1805.02566.pdf` (rendered pp. 7–8 for Table 1 and Fig. 6(d)),
`research\maestro_digest.md`, `research\digest_check.md`.
**lab2_2 data (read-only):** `C:\Users\DELL\Documents\Qoder\2026-12-16\347c81ab\results\lab2_2\` (plus its explanatory notes in
`347c81ab\report\notes\lab22_cycle_model.md`, `lab22_dse_analysis.md`, `audit_variants.md` for cross-checking claims).
**Constraints respected:** only this file was written; `maestro_lite` was copied to an OS temp dir for execution; no git commands were run.

**Verdict: PASS WITH FIXES** (no BLOCKER; 2 MAJOR honesty/accuracy issues + 6 MINOR README/documentation items; all code/results reproduce bit-for-bit).

---

## 1. Reproducibility — PASS

* Copied `maestro_lite\` to `/tmp/tmp.bg7nRRmAQq/m` and ran `python run_all.py` (Python 3.14.4, Windows): **exit 0**, total 3.4–3.5 s (README says ~4 s — accurate).
  * 3 example scripts exit 0; `tests/test_model.py` prints 14 × `PASS` + `ALL TESTS PASSED`; `python -m pytest tests -q` → `14 passed`.
  * `python examples/run_fig4_fig5.py`, `examples/run_dataflow_eval.py`, `examples/validate_lab2.py`, `tests/test_model.py` also all exit 0 when run individually from the copied `maestro_lite` root. README commands are correct.
* **Determinism:** compared every file in the temp `results\` (19 files including all 5 PNGs) and `data\` with the committed ones: **18/19 result files + data CSV are byte-identical** (CSV/JSON/mapping tables and all 5 PNGs). Only `summary.json` differs, and only in `run_time_seconds` and `result_files[*].bytes`; stripping `run_time_seconds`/`result_files` makes it JSON-equal. No randomness, no network.
* README file list matches the actual `results\` contents (19 files + `summary.json`).
* Small doc nit: `run_all.py:5` docstring advertises `python run_all.py --no-plots`, but there is no argument parsing (plots are always produced, as the same comment admits). Not referenced in README.

---

## 2. Code correctness spot-check — mostly PASS, one MAJOR accuracy defect (Fig. 6(d))

### 2.1 Directive semantics / folding / offset-overlap
* `directives.py` parses `SpatialMap/TemporalMap(size, offset) dim`, `Cluster(k)`, comments, `Sz(...)` arithmetic (digit/operator whitelist before `eval`), canonicalises `X'`/`Y'` → `X`/`Y`, rejects `offset > size`. All consistent with the README §2.1 stated semantics (paper Sec. 3.1 gives prose only; the formal semantics are explicitly labelled as assumptions).
* `enumerate_mapping`: odometer order outer→inner, PE-level `SpatialMap` folded over time when tiles exceed PEs (`n_fold = ceil(nt/k)`), cluster-level `SpatialMap` dealt round-robin over `num_pes // k` slots; `offset < size` gives halo overlap (`SpatialMap(3,1) Y`, `TemporalMap(3,1) X` in Fig. 6). No crash; test assertions on chunks/skew pass.
* `reuse_classification()` works on the toy cases, but contains dead/tautological code (`model.py:367` `if a["I"] != b["I"] or True:`; mixed `and/or` at `model.py:371`). See NOTE n1.

### 2.2 Fig. 4 — PASS (hand-verified)
`X'=12, S=6, 3 PEs, SpatialMap(2,2) X' ; TemporalMap(3,3) S`.
* Per PE per step: `x'` window 2 × `s` window 3 = **6 partial sums**.
* `X'` spatial tiles: 12/2 = 6 tiles over 3 PEs → **fold = ceil(6/3) = 2 passes** (x'=0..5 then 6..11), matching the omitted `TemporalMap(6,6) X'` of Fig. 4(c) and its loop `x'2 < 2`.
* `S` temporal: 6/3 = **2 steps** (`s`={0,1,2}, {3,4,5}), matching `s1 < 2` in Fig. 4(c).
* **Why 4 time steps:** 2 X'-fold passes × 2 S-steps = 4. Total MACs = 4 × 3 PEs × 6 = **72 = 12×6** = `X'·S`. Consistent with Fig. 4(c)'s global `x'2` outer / `s1` inner loops.
* `fig4_mapping.csv` time step 0/1 match Fig. 4(e) as printed (PE0/1/2 `x'={0,1}/{2,3}/{4,5}`, `s={0,1,2}` then `{3,4,5}`); steps 2–3 repeat for `x'=6..11`. `fig4_summary.json` assertion flag is computed against an explicit expected dict (not tautological). Correct.

### 2.3 Fig. 5 A–F + Table 1/2 — PASS on classification/transcription; lookup presentation issue (MINOR m4)
* Directive lists in `directives.py:287-306` match the paper's Fig. 5 exactly (A `SpatialMap(1,1) X' / TemporalMap(1,1) S`; B swapped; C/D on `S`; E `SpatialMap(2,2) S / TemporalMap(1,1) X'`; F `TemporalMap(3,3) S / SpatialMap(1,1) X' / Cluster(3) / SpatialMap(1,1) S / TemporalMap(1,1) X'`, 6 PEs = 2×3).
* `fig5_reuse_table.csv` vs paper Fig. 5 notes:
  * A: T output reduction; S weight multicast ✓ (paper: "Temporal reduction of outputs; Spatial multicast of filter weights").
  * B: T weight multicast; S weight multicast ✓.
  * C: T output reduction; S output reduction ✓.
  * D: T weight multicast; S output reduction ✓.
  * E: T weight multicast + partial input multicast (verified: PE1 uses input X={2,3} at t=0 and {3,4} at t=1 → X=3 reused, matching the paper's "X=3 is used by PE1 over t=0 and 1"); S output reduction ✓.
  * F: T weight multicast; S output reduction; 12 steps per cluster slot; cluster slot 0 gets X'=0,2,4,… and PEs split S within cluster ✓.
  * All six give MACs = 72; step counts 24/24/24/24/12/12 are consistent with 72/(3 PEs·1 per step) or 12 for E/F.
* **Table 1/Table 2:** rendered paper p.7 and compared cell-by-cell with `TABLE1_REUSE` (4 spatial rows + 12 combined rows) and `TABLE2_HW_IMPL`: **exact match**. (The digest's transcription is also faithful.)
* **Issue (m4):** `run_fig5`'s `table1_lookup` column is computed as `table1_reuse(spatial_dim, innermost_temporal_dim)` and merely formatted — there is **no comparison/assertion against the classifier** in `run_fig4_fig5.py:135-158` or tests, and the lookup strings disagree with the Fig. 5 reuse labels/classifier for all 6 cases (e.g., A: `spatial=X, temporal=S -> I:Multicast (coupled F,O)` vs Fig. 5A "Spatial multicast of filter weights"). README:159 says "逐条打印并与分类器结果核对", which is not what the code does. This stems from the paper's Table 1 combined entries not matching Fig. 5's 1D reuse text under this pairing, not from a transcription error; fix the README wording and don't sell the lookup as a cross-check.

### 2.4 Table 3 dataflow directives — PASS
Compared `TABLE3_TEXTS` with the paper's Table 3 (text lines 1936–1972) line-by-line:
* C-P ✓ (`TemporalMap(1,1) K; TemporalMap(Sz(R),1) Y; TemporalMap(Sz(S),1) X; TemporalMap(Sz(R),Sz(R)) R; TemporalMap(Sz(S),Sz(S)) S; SpatialMap(1,1) C`).
* X-P ✓ (`TemporalMap(1,1) K; TemporalMap(1,1) C; TM Sz(R)/Sz(S) on R/S; TemporalMap(Sz(R),1) Y; SpatialMap(Sz(S),1) X`).
* YX-P ✓ (incl. `TemporalMap(8+Sz(S)-1,8) X`, `Cluster(8)`, `SpatialMap(Sz(S),1) X`).
* YR-P ✓ (incl. `TemporalMap(2,2) C`, `TemporalMap(2,2) K`, `Cluster(Sz(R))`, `SpatialMap(1,1) Y`, `SpatialMap(1,1) R`).
* KC-P ✓ (incl. `SpatialMap(1,1) K`, `TemporalMap(64,64) C`, `Cluster(64)`, `SpatialMap(1,1) C`).
* `Sz(R)`/`Sz(S)` resolved to R/S per layer (`instantiate_dims`), which matches the digest's reading; flagged in README as an assumption (paper does not define `Sz`).
* Evaluator assumptions (`model.py` docstring + README §2.2) are explicitly labelled ASSUMED. MAC invariant `N·K·C·Y'·X'·R·S`: **all 25 rows in `dataflow_eval.csv` satisfy `macs == macs_formula` exactly** (max relative deviation 0.0); unit test checks `<1e-9`. I did not re-derive the full reuse/runtime formulas against official MAESTRO (impossible — formulas not in paper), but they are documented assumptions and internally consistent.

### 2.5 Fig. 6 mapping vs paper Fig. 6(d) — **MAJOR M1**
* `fig6_directives()` matches paper Fig. 6(b) (14 directives; `Cluster(3, L)` → `Cluster(3)`, second arg unexplained in paper and labelled as such).
* `fig6_summary.json`: MACs = **15552 = 2·4·6·6·6·3·3**; I independently re-derived this from the enumerator: 864 odometer steps per cluster slot × 3 PEs × 3 unique MACs/PE-step = 7776 per slot × 2 slots = 15552. Invariant genuinely holds.
* Input and weight tables: match paper Fig. 6(d) (PE0–2 Y=0,1,2; PE3–5 Y=1,2,3; X=0–2 at t=0 and 1–3 at t=1; K=0–1, C=0–2, R=0/1/2 per PE, S=0–2). Output: t=0 matches (Cluster 0 Y'=0, X'=0; Cluster 1 Y'=1, X'=0); t=1 Cluster 0 matches (X'=1).
* **Defect:** Paper Fig. 6(d) (rendered PDF p.8, high-res crop) prints Output at **Time step 1: Cluster 1 (PE3–PE5) `X' = 2`** (text dump lines 1545–1568 show three `Y'=1, X'=2` rows). The code outputs **`O_X_set = {1}`** (`results/fig6_mapping.csv` lines 11–13: `X_set={1,2,3}, S_set={0,1,2}` → `1-0=1`) — i.e. the code follows the **digest's table (which has the X'=1 typo flagged in `digest_check.md` C1)** / the printed loop nest (`x' = stride·x1 + x0 − s = x1`, uniform over clusters), not the printed figure.
* **The verification harness hides this:** `run_fig4_fig5.py:254-265` expected dict checks `O_PE0_t0`, `O_PE3_t0`, `O_PE0_t1` but **omits `O_PE3_t1`**; there is no assert (it builds a `mismatches` dict), so `fig6_summary.json` reports `"fig6d_mismatches": {}`, `summary.json` reports `fig6d_mismatches: 0`, and `README.md:163` claims "与 Fig. 6(d) 打印表 0 处不一致（脚本内断言）". Relative to the printed figure there is **1 mismatch**; neither results nor README mention the divergence, the digest typo, or that `{1}` is the loop-nest-consistent value. This is an overstatement of "exact structural reproduction" and a cherry-picked check.
* Fix: add `"O_PE3_t1": ("{0,1}", "{1}", "{2}")` to `expected` (and to `checks`), let the mismatch be reported, and state in README/§3.1 and `summary.json`: 1 known mismatch — paper prints X'=2 for Cluster 1 t=1, while the printed loop nest, Fig. 6(a) index arithmetic and the digest's table give X'=1; the enumerator follows the loop nest. Also test it in `tests/test_model.py::test_fig6_row_stationary`.

---

## 3. Honesty / comparison with the paper — good overall, with framing issues

**Claims that match exactly (verified against paper text/figures and results):**
* Fig. 4: X'=12, S=6, 3 PEs, 4 time steps, 72 MACs, Fig. 4(e) mapping, per-PE 6 partial sums/step.
* Fig. 5 A–F: six directive lists, informal names, temporal/spatial reuse categories, E's partial input multicast example (X=3 reused by PE1 across t=0,1), F's 2×3 clustering, 72 MACs each.
* Fig. 6: directives, input/weight/output tables except the single M1 cell, 15552 MAC invariant, reuse directions (skewed input across clusters, weight stationary per PE across time, output reduction within cluster).
* Table 1/2/3 transcriptions (see §2.3–2.4).
* MAC invariant `N·K·C·Y'·X'·R·S` (and depthwise `N·C·Y'·X'·R·S`) across 5 dataflows × 5 layers.
* Fig. 12 energy trend for **late layer**: C-P highest (17.40 vs 5.60–7.40), L2 dominates (C-P L2 share 0.69; others 0.41–0.50) — matches paper read-offs (C-P≈910 highest; L2 dominates).
* Adaptive beats best static (direction): runtime −12.95% (paper 37%), energy −12.10% (paper 10%); "energy −10%" is close, runtime reduction is smaller — disclosed as "一致方向".

**Claims that diverge (all disclosed in README §3.2 table with 判定 and §4.5):**
* (a) Early YR-P vs KC-P: act 2.0× (paper 5.8×, same direction), filter 0.028× / 0.012× (paper 15.17×, **opposite direction**).
* (b) Late YR-P vs KC-P: act +100%, filter −91.7% (paper: difference <11%).
* (c) BW ordering: `bw_req` partial (YX-P top-2 in all layers, highest in 3/5; point-wise YX-P 578 GB/s high; YR-P never highest) but KC-P is **not** highest (equals C-P 153.1 early; late C-P 1024 highest); `bw_used` ordering differs completely.
* (d) Early-layer energy ordering differs (model: YX-P highest, YR-P lowest; paper early read-off: C-P highest ≈91, KC-P lowest ≈47).
* Root cause analysis (README §3.2, lines 210–218, 259): missing formulas, undefined `Sz(R)/Sz(S)` tile sizes, L2 fetch accounting, cross-cluster multicast assumption; shows the cluster-count arithmetic (late YR-P: 256//3 = 85 clusters, only 12 active → filter reuse 12; KC-P/X-P reuse 144; early YR-P 36 clusters → 348 = 12544/36). Honest and not fudged ("如实报告差异而不硬凑数值"). Limitations §4 explicitly says Tier-1/2 trends are only partially consistent and Fig. 10/12 absolute numbers are not claimed.
* One root cause is under-discussed (NOTE n5): the adjacent-odometer-step cache means any reuse across steps separated by an inner-loop reset is lost (e.g., late C-P activation/filter reuse = 1.0 because every Y/X step alternates the innermost `C_fold` loop and resets C, vs paper read-off ≈2–2.5). Only mentioned obliquely in §4.1 ("只保留上一步窗口").
* Assumed constants/latency/clock/layer shapes are clearly labelled **假设/ASSUMED** in README §2.2–2.4, in `energy.py` docstring/note, in `HwConfig`, and in `run_dataflow_eval.py` comments/JSON (`energy_constants.note`). Paper Fig. 11/12 values are labelled plot read-offs (`PAPER_FIG11/PAPER_FIG12`, JSON `paper_readoff_gbps`/`paper_readoff_total`); I checked them against the digest's read-offs — consistent.
* README table §3.2: all 25 rows checked programmatically against `dataflow_eval.csv` — match to the printed precision (the 7 apparent `bw_used` differences are 1-decimal rounding of 0.55/0.56/0.36/0.96/0.52/0.33/0.37). Trend numbers (2.0×, 0.0278×, 0.0118×, +100%, −91.7%, BW rankings, energy rankings, −13.0%/−12.1%) all match `trend_comparison.json` / `summary.json`. No fabricated numbers found in the dataflow/Fig. 4/5/6 sections.

---

## 4. lab2_2 validation — data genuine, but "0.000% error" is tautological (MAJOR M2)

### 4.1 Snapshot vs raw lab2_2 data — PASS
`data/lab2_2_configs.csv` vs `347c81ab\results\lab2_2\dse_<cfg>\summary.json` (`cell_area_um2`, `worst_slack_ns`, `cell_count`, `timing_met`) and `frame_cycles.txt` (`[FRAME]` C09/C10 counts + `average`): **all 9 configs match exactly**:

| config | frames C09/C10 | avg | area (µm²) | slack (ns) | cells |
|---|---|---:|---:|---:|---:|
| P_OC1 | 1710×3 | 1710 | 14198.258 | 2.467 | 3896 |
| P_OC2 | 1170×3 | 1170 | 16009.644 | 2.441 | 4610 |
| P_OC3 | 630×3 | 630 | 18146.982 | 2.273 | 5488 |
| P_OC3_TK2 | 390×3 | 390 | 30123.360 | 0.521 | 9827 |
| P_OC3_TK3 | 270×3 | 270 | 39591.946 | 0.002 | 13788 |
| P_OC3_TK5 | 210×3 | 210 | 58228.074 | 0.000 | 21674 |
| P_OC3_TK9 | 150×3 | 150 | 95090.133 | 0.000 | 37150 |
| P_OC2_TK2 | 690×3 | 690 | 25149.483 | 0.005 | 7995 |
| P_OC3_TK2_OVL | 303×3 | 303 | 33151.360 | 0.023 | 11000 |

All `timing_met = true`; CSV provenance header is accurate. `results/lab2_validation.csv` reproduces these exactly (verified numbers vs README table: all rows match).

### 4.2 Hand recomputation of `model_cycles` (fixed layer: IN 5×6×2, OUT_C=3, 3×3, stride 1, pad 1 → OUT 5×6, 30 pixels, 90 outputs, 1620 MACs)
`predict_iteration_cases`: `G=ceil(3/P_OC)`, `active=[min(P_OC,3−g·P_OC)]`, `CALC=IN_C·ceil(9/P_K)=2·ceil(9/P_K)`; non-OVL `cycles = 30·(G·CALC + Σactive)`; OVL `cycles = 30·G·CALC + active_last`.
* **P_OC1** (1,1,no OVL): G=3, active=[1,1,1], CALC=18 → 30·(3·18+3)=30·57=**1710** = measured. Naive `ceil(1620/1)=1620`, err −5.26%.
* **P_OC2** (2,1): G=2, active=[2,1], CALC=18 → 30·(2·18+3)=30·39=**1170** = measured. Naive `ceil(1620/2)=810`, −30.77%.
* **P_OC3_TK2** (3,2): G=1, active=[3], CALC=2·ceil(9/2)=10 (last tap masked still costs a cycle) → 30·(10+3)=**390** = measured. Naive `ceil(1620/6)=270`, −30.77%.
* **P_OC3_TK2_OVL** (3,2,OVL): 30·(1·10)+3=**303** = measured. Naive 270, −10.89%.
* Remaining configs: TK3 30·(6+3)=270 ✓; TK5 30·(4+3)=210 ✓; TK9 30·(2+3)=150 ✓; P_OC2_TK2 30·(2·10+3)=690 ✓.
* All 9 model errors = 0.000% — arithmetic is correct and the predictions are computed from `(P_OC, P_K, OVL)` + layer dims, **not** read from `measured_cycles` (so not a lookup-table fake).
* Naive error range: **−5.26% (P_OC1) to −60.00% (TK9)**, mean |err| 30.58%; genuine.
* ADP = area × cycles: P_OC1 24.279M, P_OC2 18.731M, P_OC3 11.433M, TK2 11.748M, TK3 10.690M, TK5 12.228M, TK9 14.264M, P_OC2_TK2 17.353M, OVL 10.045M. Minimum = **P_OC3_TK2_OVL 10.045M** (TK9 is 42.0% higher at 14.264M). Pareto front on (area, cycles) = **8 configs**, dominated = P_OC2_TK2 (by P_OC3: 18146.982 < 25149.483 and 630 < 690). All match the CSV/README.

### 4.3 Critical assessment: is "0.000% error" meaningful?
**It is genuine arithmetic but tautological as "validation".**
* `maestro_lite/lab2.py` imports nothing from `directives.py`/`model.py`; `predict_iteration_cases` is a direct closed-form of the RTL FSM: `pixels·(G·IN_C·ceil(NTAPS/P_K) + Σactive)` / OVL `pixels·G·CALC + active_last`. This is **algebraically identical** to the lab2_2 notes' own master formulas: `347c81ab\report\notes\lab22_cycle_model.md` §1.3 (`T_ideal = S·[G·IN_C·ceil(K_H·K_W/P_K) + OUT_C]`), §1.5 (`T_OVL = NGROUPS·Cg + active_last = 30·10+3`), and `audit_variants.md:233` (`Σ_pixels Σ_groups (IN_C*ceil(NTAPS/P_K)+active_c)`, `30*10+3`). The 9 config deltas in the lab2_2 notes are also all exactly 0.
* Therefore the model was reverse-engineered from the same RTL (or copied from the lab2_2 closed-form note), not derived from MAESTRO directives/mapping; it cannot fail on this dataset. `tests/test_model.py:316` asserting `<1e-9` is an identity check on the formula, not predictive evidence. Calling it "occupancy+drain-aware 预测", "验证", "全部精确命中", and concluding it "印证了 MAESTRO 式迭代 case/occupancy 感知建模的必要性" overstates the evidence. The "naive" baseline is a trivial peak-MAC lower bound that ignores EMIT/drain by definition — useful as illustration, not as a serious competing model.
* Transparency: README §3.3 does disclose the RTL semantics/formulas ("来自 lab2_2 审计") immediately above the table, so a careful reader can see the construction; the defect is framing (and column names `model_cycles`/`predicted_cycles`), not hidden data.
* Fix: reframe §3.3 and CSV/JSON as "白盒闭式复算/一致性核对（模型由 lab2_2 RTL FSM 语义导出；0% 误差为构造性，不是独立预测）"; cite `lab22_cycle_model.md`; rename `model_cycles` → `analytic_cycles` (or add `whitebox_derived: true`); soften line 244. If a genuinely independent prediction is desired, instantiate the lab2 problem as MAESTRO directives/P_OC/P_K maps and evaluate via `model.evaluate_dataflow` (occupancy/EMIT cases), then compare against measured cycles.

### 4.4 Provenance of "front of 8"/ADP claims (MINOR m5/m6)
* README:247 "与 lab2_2 报告的前沿（8 个）一致" is true, but the source is `347c81ab\report\notes\lab22_dse_analysis.md` §4 (not under `results\lab2_2\`, which contains only per-config DSE artifacts). That note also already computes `AT = area×cycles`: OVL 10.045e6 (min on front), TK9 14.264e6, and states P_OC2_TK2 is dominated by P_OC3. So `ADP = area × cycles` and the OVL selection are a **recomputation/consistency check of an existing lab2_2 analysis**, not a "new finding" (README:39-40, 220, 246). Cite the file and say "复算一致" instead of "新发现".

---

## 5. README accuracy / Chinese quality

* Traceability: every number in the README §3.1–§3.3 tables was checked against `results\*.csv/.json` and matches to the stated rounding; no fabricated numbers found in those tables or the trend table. Dataflow §3.2 table 25/25 rows match (rounding only); lab2 §3.3 table 9/9 rows match `lab2_validation.csv`; Fig. 4/5/6 numbers match `fig4/5/6_*`.
* False/inaccurate statements (listed as issues below): README:163 (Fig. 6 "0 mismatches / in-script assertion"), README:252 (positive-slack list), README:204 (`bw_used` "C-P highest"), README:159 (Table-1 lookup "核对" claim), README:162 (input-window typo), README:39/220/246 ("新发现" overclaim vs lab2 notes).
* Assumptions/limitations §2/§4 are candid: energy constants/latency/clock/layer shapes/Sz all marked assumed; Tier-1/2 divergences disclosed with analysis; Table 5/Fig 13/NVDLA claims explicitly not reproduced; depthwise labelled proxy; lab2 snapshot labelled non-rerun. One omission: §4 does not mention the Fig. 6(d) X'=2 discrepancy or the white-box nature of the lab2 cycle model.
* Chinese prose is clear and technically readable; only a few wording/typo issues (README:162, 163, 204, 252). No machine-translation artifacts worth flagging.

---

## 6. Issues list

### BLOCKER
None.

### MAJOR
* **M1 — Fig. 6(d) "0 mismatches" is achieved by omitting the one differing cell.**
  * Locations: `maestro_lite\examples\run_fig4_fig5.py:242-265` (no `O_PE3_t1` entry; no assert), `maestro_lite\results\fig6_mapping.csv:11-13` (`O_X_set={1}` for PE3–5 at t=1), `maestro_lite\results\fig6_summary.json` (`fig6d_mismatches: {}`), `maestro_lite\results\summary.json` (`key_numbers.tier0.fig6d_mismatches: 0`), `maestro_lite\README.md:163`.
  * Evidence: paper Fig. 6(d) (rendered p.8) prints Output Time step 1 Cluster 1 (PE3–PE5) `X'=2`; code enumerates `X_start−S_start = 1` (follows loop nest `x'=x1` and the digest's X'=1 typo noted in `research\digest_check.md` C1). README/results never disclose this.
  * Fix: add `"O_PE3_t1": ("{0,1}", "{1}", "{2}")`, report the 1 mismatch (or justify code's loop-nest value explicitly), update README:163 / `summary.json` / `fig6_summary.json` to "1 known mismatch: paper prints X'=2 for Cluster 1 t=1; loop nest & digest give X'=1", and add a test for it.

* **M2 — lab2 "validation / 0.000% error" framing is tautological.**
  * Locations: `maestro_lite\maestro_lite\lab2.py:91-118`, `maestro_lite\README.md:220,242-244`, `results\lab2_validation.csv/.json` (`model_cycles`, `predicted_cycles`), `tests\test_model.py:294-328`.
  * Evidence: model equals the lab2_2 RTL closed-form cycle formula from `347c81ab\report\notes\lab22_cycle_model.md` §1.3/§1.5 and `audit_variants.md:233`; it never parses MAESTRO directives/mapping and cannot disagree with the measurements. Numbers are real (computed from P_OC/P_K/OVL + layer dims), formulas are disclosed, but the claim "验证/预测/全部精确命中/印证 MAESTRO 式建模必要性" is unsupported.
  * Fix: relabel as white-box closed-form recomputation / consistency check (0% by construction), cite `lab22_cycle_model.md`, rename `model_cycles`/`predicted_cycles` (or add a `whitebox: true` field), remove/soften README:244; optionally add a genuinely independent MAESTRO-directive-based evaluation for comparison.

### MINOR
* **m1 — README:252:** "仅 P_OC1/2/3/TK2/OVL 有正的时序裕量" contradicts the table/CSV (`lab2_validation.csv`): P_OC3_TK3 (0.002 ns) and P_OC2_TK2 (0.005 ns) also have positive slack. Fix: list P_OC1/2/3/TK2/TK3/OVL/P_OC2_TK2.
* **m2 — README:204:** "`bw_used` 口径下排序又完全不同（C-P 最高、YR-P 最低）": YR-P is lowest in all 5 layers, but C-P is highest only for `late_vgg16_c11` (15.7); X-P is highest in the other 4 (`early_r50c1` 16.9 vs 1.8; `early_vgg16_c1` 23.4; `pointwise_1x1` 13.2 vs 12.2; `depthwise_3x3` 18.5 vs 11.7). Fix wording ("YR-P 最低；C-P 仅在晚层最高，其余层 X-P 最高").
* **m3 — README:162:** "PE0/PE3 在 t=0 的输入窗口 Y=0–2 / Y=1–2" is wrong/ambiguous; `fig6_mapping.csv` gives PE0 `Y={0}, X={0,1,2}` and PE3 `Y={1}, X={0,1,2}`. Fix to "Y=0 / Y=1，X=0–2".
* **m4 — README:159:** claims Table-1 lookups are "逐条打印并与分类器结果核对"; there is no check/assertion, and `table1_lookup` in `fig5_reuse_table.csv` disagrees with the Fig. 5 reuse labels/classifier for all 6 cases (A: "I:Multicast (coupled F,O)" vs Fig. 5A weight multicast + output reduction; similarly B–F). `table1_reuse()` itself faithfully transcribes the printed Table 1 (verified vs p.7) — the paper's temporal-half entries don't coincide with Fig. 5's categories under this pairing. Fix README wording; don't call it a cross-check.
* **m5 — README:39-40, 220, 246 ("新发现"):** the 8-point Pareto front and `AT = area×cycles` (OVL 10.045M min vs TK9 14.264M) are already computed in `347c81ab\report\notes\lab22_dse_analysis.md` §4. Reclassify as "复算并与 lab2_2 报告一致" and attribute.
* **m6 — README:247:** cite the exact source (`347c81ab\report\notes\lab22_dse_analysis.md` §4, `lab22_cycle_model.md` §2); the stated data source `results\lab2_2\` alone does not contain the front-of-8 statement.

### NOTE
* **n1 — `maestro_lite\maestro_lite\model.py:366-374`:** `reuse_classification()` has dead/tautological conditions (`if a["I"] != b["I"] or True:`, mixed `and/or` on line 371). Passes tests on the 6 toy cases but is fragile; simplify to explicit "same O across consecutive steps and O nonempty".
* **n2 — `maestro_lite\maestro_lite\directives.py:267-283`:** `fig4_full_directives()` contains two `Cluster` directives, so `split_levels()`/`enumerate_mapping()` would raise ("only one Cluster directive per level"). It is only parse-tested (`tests\test_model.py:80-84`). Mark parse-only or drop.
* **n3 — `maestro_lite\maestro_lite\lab2.py:114`:** `emit_cycles_total` ternary has identical `if/else` branches (harmless).
* **n4 — `maestro_lite\run_all.py:5`:** `--no-plots` documented but no argument parsing (plots always produced). Remove or implement.
* **n5 — README:210-218 root-cause analysis:** add that the adjacent-odometer-step cache (declared in §2.2/§4.1) collapses reuse when the innermost loop resets a tensor dimension — e.g. late C-P act/filter reuse = 1.0 because `C_fold` alternates every step (vs paper read-off ≈2–2.5). Also row (d): paper's early-layer read-off has C-P highest (≈91) and KC-P lowest (≈47), not just "early order differs".
* **n6 — README:248-249:** second-lowest ADP is P_OC3_TK3 (10.69M, 270 cycles) at only +6.4% vs OVL (10.04M), not TK9 (14.26M); the table shows this, but the selection rationale should mention TK3 and slack risk (0.002 ns) rather than only contrasting with the fastest TK9.
* **n7 — Paper-vs-code semantics note:** Table 1 transcription is correct, but the paper's combined temporal entries do not reproduce Fig. 5's printed 1D reuse categories for these six cases; this is a paper inconsistency, not a code defect — keep the lookup clearly separated from the classified reuse.

---

## 7. Summary of verified-good items (for the record)
* Temp-copy `python run_all.py`: exit 0, ~3.5 s, 14/14 tests pass (plain runner and pytest); 18/19 result files and the data CSV byte-identical to committed; PNGs byte-identical; `summary.json` differs only in timing fields.
* Fig. 4 (72 MACs, 4 steps = 2 folds × 2 S-steps, Fig. 4(e) exact), Fig. 5 A–F (MAC 72 each, reuse classification matches paper, Table 1/2 dicts match rendered p.7), Table 3 directives match paper line-by-line, Fig. 6 MAC 15552 exact.
* MAC invariant `N·K·C·Y'·X'·R·S` exact for all 25 layer×dataflow rows.
* README §3.2 divergence table is honest (5.8×/15.17× early reuse, <11% late, BW ordering, energy ordering, adaptive 37%/10% vs −13.0%/−12.1%) with root-cause analysis and explicit ASSUMED labels for all missing formulas/constants/shapes.
* lab2_2 snapshot matches raw 9-config data exactly (cycles/area/slack/cells); cycle recomputation, naive range −5.26%…−60.00%, ADP values, min-ADP config P_OC3_TK2_OVL (10.045M), dominance of P_OC2_TK2 and 8-point Pareto front all verified — but the 0% error is constructive (M2).
