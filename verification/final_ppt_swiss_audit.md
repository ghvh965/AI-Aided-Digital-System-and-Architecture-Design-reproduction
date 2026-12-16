# Final Independent Audit — Swiss 版 Review PPT（第 12 组）

- 审计对象（新晋升主交付）：`slides/Review_team12.pptx`、`slides/Review_team12.pdf`、`slides/render/slide_01..10.png`、`slides/build_ppt_swiss.py` + `slides/swiss_common.py` + `slides/deck_part1/2/3.py` + `slides/swiss_check.py` + `slides/export_pdf.ps1`、`slides/assets/`、`slides/README.md`；旧版留档 `slides/classic_card/` 仅作对照。
- 数字核对基准：`maestro_lite/README.md` + `maestro_lite/results/summary.json`；`karimi_mult/README.md` + `karimi_mult/results/summary.json`；`docs/review_notes.md`；`docs/references.md` + `docs/related_work.md`；根 `README.md`；`slides/README.md`。
- 审计日期：2026-12-17
- 审计方式：只读（python-pptx 1.0.2、PyMuPDF 1.27、Pillow、zipfile 逐部件比对、直接读取源码与结果 JSON）；复现试跑在系统临时目录副本 `%TEMP%\audit\slides_copy\` 中进行（复制 5 个 `.py` + `assets/`，从另一 cwd 运行，未带 `--export`）；**未修改仓库内任何既有文件，未运行 git**；唯一写入即本文件。

## 结论（Verdict）

**PASS WITH FIXES**（页数/页脚/备注/PDF/渲染一致性、全部数字与事实、引用与链接、构建可复现性均通过；**无任何 BLOCKER/MAJOR 事实或数字错误**。仅有 1 项 Low 级产物元数据漂移，以及若干 Low/cosmetic 级措辞与排版小问题，均不影响答辩使用）

## 被审计产物指纹

| 文件 | 大小 (bytes) | mtime | SHA-256 |
|---|---:|---|---|
| `slides/build_ppt_swiss.py` | 3,132 | 2026-12-17 00:03:45 | `2006978548c6b4868ae13075548e7ba851485cbd5216072148554af69872d6e0` |
| `slides/swiss_common.py` | 11,585 | 2026-12-16 23:47:25 | `c2dd1c25afe97e1d2b721868df259aa282cbe93220ddce6822918e118ee93295` |
| `slides/deck_part1.py` | 11,241 | 2026-12-17 00:00:51 | `271619b756a87184c05080882c7423f8e58d4fd30717c0db22d990e18dd13060` |
| `slides/deck_part2.py` | 12,690 | 2026-12-17 00:00:57 | `cc38f3db4eeb22f4348ab87339e3b8f6c264fdeabde22ffb8130b96ef8024e9f` |
| `slides/deck_part3.py` | 17,147 | 2026-12-17 00:01:03 | `ddb69bcb709aaf7f31b6ee08f9f6aec05a72a48f5f59525572670927af9f7292` |
| `slides/swiss_check.py` | 9,423 | 2026-12-17 00:01:19 | `75e33ea83a0d9ff7f750c88dbb1f2ec12d9497c6d1d48d8d644321b6582bcec6` |
| `slides/export_pdf.ps1` | 980 | 2026-12-17 00:03:12 | `0aedfd52482d4522e9a6bae4666a6dc24699cd866083839fee426e309259e2ae` |
| `slides/Review_team12.pptx` | 548,018 | 2026-12-17 00:03:26 | `1904a34c846061562976274dbf88444195d598f5883f9068ad455453854c7098` |
| `slides/Review_team12.pdf` | 751,061 | 2026-12-17 00:03:32 | `d14ae6dddcb9f9f16207a5dbcbb530c84dcd642a74700ef89fb010847029ed83` |
| `slides/README.md` | 4,135 | 2026-12-17 00:03:05 | `a46e049022b998cf95ea7fe970b97c8d6331122ae7dc4d0837be1ecf2fbe0c39` |
| `slides/render/slide_01.png` … `slide_10.png` | 133,096 / 237,080 / 294,749 / 242,386 / 326,466 / 265,518 / 293,634 / 312,949 / 294,465 / 290,661 | 00:03:34–00:03:35 | 10 张均与当前 PDF 同页渲染**逐像素一致**（见 §1） |

时间顺序：`deck_part*` / `swiss_check`（00:00–00:01）→ `export_pdf.ps1`（00:03:12）→ `pptx`（00:03:26）→ `pdf`（00:03:32）→ `render/*.png`（00:03:34–35）→ `build_ppt_swiss.py`（00:03:45，晚于产物）。最后这一项是 L-01 的原因，见 §6。

## 1. 页数、页脚、备注、PDF 与渲染一致性

| 检查项 | 结果 |
|---|---|
| pptx 幻灯片数（python-pptx） | **10**（`build()` 内断言 `len == sc.TOTAL == 10`），无隐藏页；画布 13.333 × 7.500 in（16:9） |
| PDF 页数（PyMuPDF） | **10**，每页 960 × 540 pt（16:9），rot=0 |
| PDF 元数据 | Creator = Producer = `Microsoft® PowerPoint® 2021`；creationDate = modDate = `D:20261217000331+08'00'`；title/author/subject/keywords 与 `core_properties` 一致 → 确认为 PowerPoint COM 导出（`export_pdf.ps1`，`ppSaveAsPDF=32`） |
| 页脚（pptx） | 第 1–10 页**全部**精确包含 `第 12 组 · 论文 review 与 AI 复现`，页码依次为 `01 / 10` … `10 / 10`（逐页断言通过） |
| 页脚（PDF 文本层） | 第 1–10 页**全部**含 `第12 组· 论文review 与AI 复现` 与 `01 / 10` … `10 / 10` |
| 逐页演讲者备注 | 第 1–10 页**全部**存在 `notes_slide` 且非空：117 / 103 / 176 / 157 / 201 / 160 / 179 / 206 / 100 / 134 字符（每页 2–4 句，与页面结论一致，未发现与正文矛盾的数字） |
| PPTX ↔ PDF 文本一致性 | 逐形状/逐段落/逐表格单元格比对：**全部**文本块均出现在对应 PDF 页（仅空白差异，无缺字、无旧版残留） |
| PDF 内嵌图片 | 与 pptx 一致：第 4 页 1 张、第 5 页 2 张、第 7 页 1 张、第 8 页 1 张（共 5 张） |
| 渲染件 `render/slide_*.png` | 10 张，全部 2000 × 1125 RGB；与**当前** PDF 用 PyMuPDF dpi=150 重新渲染逐像素比对：10/10 页 `mean_abs_diff = 0.0000, max = 0`（完全一致，非过期缓存） |
| PPTX 内嵌图 vs `assets/` vs 源结果 | 5 张内嵌图 SHA-256 与 `slides/assets/`、并与 `maestro_lite/results/`（`fig_reuse_factors.png`、`fig_lab2_pareto.png`、`fig_lab2_pred_vs_measured.png`）和 `karimi_mult/results/plots/`（`fig8_sweep.png`、`fig_image_psnr_ssim.png`）**完全相同**；图片放置框与原始宽高比误差 < 0.5% |
| 自动版式检查 `swiss_check.py` | 对已提交 pptx：`SLIDES: 10  textboxes: 163  tables: 6  cells: 117  pictures: 5` / **`ISSUES: 0`**（exit 0） |

## 2. 文本与数字逐项核对（pptx + PDF 文本层）

### Slide 1（封面）
- `01 ｜ MAESTRO（MICRO 2019）`、`02 ｜ Karimi et al.（IJCTA 2023）` ✓；`结构可精确复现 · 数值复现有边界 · 工具即裁判` ✓
- 仓库 `github.com/ghvh965/AI-Aided-Digital-System-and-Architecture-Design-reproduction` ✓（与根 `README.md` L6/L233 一致，仅省略 `https://`）；日期 2026-12-16、第 12 组、页脚 `01 / 10` ✓

### Slide 2（选题与流程）
- `Python 3.14 · numpy / scipy / skimage / PyMuPDF` ✓；`Xcelium 21.09 · VCS Q-2020.03` ✓（karimi README：VCS Q-2020.03-SP2-7）；`Genus 19.17 · GPDK045 typical 1.2 V` ✓；`python-pptx 生成 · PowerPoint COM 导出 PDF` ✓
- 仓库布局 `maestro_lite / karimi_mult / docs · research / papers（不随仓库分发）/ slides` ✓（`docs/references.md` §4 与 `.gitignore`）；流程五步（规划/生成/工具裁判/独立 reviewer/签核）与旧版一致 ✓

### Slide 3（MAESTRO review）
- `SpatialMap(size, offset) / TemporalMap(size, offset) / Cluster(k)` ✓；五引擎 Tensor·Cluster·Reuse·Performance·Cost、Performance/Cost Report、Cacti 28 nm 归一化到 MAC ✓（`docs/review_notes.md` A.2）
- 代价模型：`Init × Steady × Edge`、`num_psums`、`ingress/egress`、`Steady = max(ingress, egress, compute)`（双缓冲）、full-init 取和、`buffer = 2 × Max(...)`、可替换为 Accelergy ✓（A.2，Fig. 8）
- 点评：缺 `GetNumPSums / GetDelay` 闭式，能量常数/层形状/tile/NoC 延迟未给 ✓；加速比 `1029–4116×` 与「10 ms vs 7.2–28.8 h」不自洽（约 25 s）✓；valid 四组和 0.87M vs 2.5M ✓；62% throughput 方向存疑 ✓；验证对象仅 MAERI RTL 与 Eyeriss 报告值两个、只验 runtime、DRAM/访问计数/buffer/能量未验证、面积/功耗依赖未公开 28 nm 回归系数 ✓（A.4/A.5）
- KPI：`90–95%` vs RTL、平均绝对误差 `3.9%`；`1029–4116×`；`5.8× / 15.17×`（激活/filter，晚层差 `<11%`）；`−37% / −10%`（自适应 runtime/能量，标“论文报告值”）✓
- 底行：`2.16× 功耗 · 10.6× SRAM · 80% PE · 65% EDP · 62% throughput ｜ 480M 搜索 / 2.5M 有效 / 0.17M 每秒` ✓（A.4 与 A.7 速查表）

### Slide 4（maestro_lite 复现）
- `72` MAC、4 步、与 Fig. 4(e) 一致、`x'=12、S=6` ✓（summary `fig4_macs=72, fig4_time_steps=4, fig4e_match=true`）
- `6/6` Fig. 5 A–F 分类全部一致 ✓（`fig5_cases` A–F，每例 72 MAC）
- `15,552`（= 2·4·6·6·6·3·3，`fig6_macs=15552`）；`36/36` 项核对全一致（`fig6d_checks=36, fig6d_mismatches=0`）；MAC 不变量成立 ✓
- `Fig. 6(d) 含 Cluster 1、t=1、X'=2；与 loop nest x'=x−s 差异已披露` ✓（`fig6d_cluster1_t1_output_X={2}`、`fig6d_note`）
- `14/14 测试通过`（`tests/test_model.py` 恰 14 个测试函数，`summary.tests.passed=true`）；`run_all.py 3.4 s`（`run_time_seconds.total = 3.356 s`，四舍五入）✓
- 评估假设：256 PE · 32 GBps · 16-bit；`25 组评估（5×5）`；层形状/tile/能量常数/延迟公式标 ASSUMED；未用官方源码 ✓（`tier12.hw`）
- `Table 3 MAC 守恒 N·K·C·Y'·X'·R·S：5 dataflow × 5 layer 全部 inv=1.000` ✓（`all_mac_invariants_ok=true`）
- 图（`fig_reuse_factors.png`）与 caption“5 种 dataflow × 5 个 layer 的激活 / filter 复用（对数坐标，模型结果）；与论文 Fig. 11 仅作趋势对照” ✓（图内标题即 `maestro_lite: reuse factors (256 PEs, 32 GBps, 16-bit) - compare paper Fig. 11`）

### Slide 5（MAESTRO 差异与 lab2）
- 对照表逐格 ✓：Tier-0 结构（Fig. 4/5/6、Table 1/2 → 4 步/72 MAC、A–F 一致、15,552 MAC、36 项全一致；精确）；趋势吻合（晚层 C-P 能量最高、L2 主导；YX-P 带宽前二 → `C-P 17.4 vs 5.6–7.4（L2 0.69）`，`metric_table.late_vgg16_c11` E_norm C-P 17.40、其余 5.60–7.40、L2 占比 0.69；`YX-P 3/5 层 bw_req 最高`，`c_bw_ranking_high_to_low` 5 层中 3 层 YX-P 居首；adaptive 同向；一致）
- 早层复用：`5.8× / 15.17×` vs `激活 2.0×；反向 filter 0.028×` ✓（`trends.a_early_reuse_ratios_YR_over_KC.early_r50c1 = {act 2.0, filter 0.02778}`）；判定“不一致”（见 L-03 措辞说明）
- 晚层复用：`<11%` vs `激活 +100%、filter −91.7%` ✓（`trends.b_late_YR_vs_KC`）
- 自适应：`−37% / −10%` vs `−13.0% / −12.1%` ✓（`adaptive_runtime_reduction_pct_vs_best_static = 12.954`，`...energy... = 12.098`）
- 原因：`YR-P 每有效簇仅 1 行 Y'，权重复用 12；KC-P 为 144（论文读图 ~150）`；`KC-P 仅 3 PE 活跃但权重跨整层 → 12544；YR-P 仅 348（开多播仍非 15.17×）` ✓（maestro README §3.2 分析，开多播=跨簇权重组播时两者均 ≈12544，仍非 15.17×）
- lab2_2：`9/9`、`0% 偏差为构造性`、`白盒闭式交叉核对（非独立预测）` ✓（`lab2_crosscheck.whitebox_derived=true`、`analytic_max_abs_err_pct=0.0`、`analytic_cycles_note`）
- `naive 峰值下界平均低估 −30.6%（−5.26% … −60.0%）` ✓（`naive_mean_abs_err_pct=30.576`、`naive_underprediction_pct_range=[-60.0,-5.263]`）
- `10.04M`（OVL 最低 ADP；`adp_area_x_cycles.P_OC3_TK2_OVL = 10,044,862`）vs 最快 TK9 `14.26M`（`14,263,520`）✓；`OVL 303 拍 · 33,151 µm² · slack 0.023 ns`、`TK9 150 拍 · 95,090 µm² · slack 0.000 ns`、`Pareto 前沿 8 个配置`、`纯能量偏 TK9，面积感知选 OVL` ✓（README §3.3 表）
- `固定层 IN 5×6×2 → OUT 5×6（90 输出，1620 MAC）；9 组 RTL / Genus 快照` ✓
- 两张图（`fig_lab2_pred_vs_measured.png`：9 配置 log–log；`fig_lab2_pareto.png`：8 配置 Pareto + 每帧 ADP）与 caption ✓
- 底部黑条：`复用 2.0× vs 5.8× ｜ filter 0.028× vs 15.17× ｜ 晚层 ±100% vs <11% ｜ 自适应 −13.0% / −12.1% vs −37% / −10%` ✓（±100% 为 +100% / −91.7% 的最大绝对偏差概括，正文已给精确值）

### Slide 6（Karimi review）
- `48/128`、7 输入 / 128 模式中 48 个出错、`ED ∈ {−2, −4}`、`MEDC 13/16`、均低估 ✓（`golden_gate.compressor_table1`：wrong_fraction 0.375、mean_abs_ED 13/16、`all_errors_underestimates=true`；`docs/review_notes.md` B.2 说明 −2/−4 为 Table 1 印刷符号）
- `0.08125`、`NEDC 精确匹配；全部低估` ✓（13/160）
- `低列 a1–a3（2^k）+ 高列 b1–b3（2^(k+1)）+ Cin`、`Sum = s_a ⊕ Cin · Carry = s_b ∨ c_a ∨ (s_a ∧ Cin) · Cout = c_b` ✓（karimi README §1）
- `7 个派生压缩器（Table 6；全部只低估）` 列表与 `8 个 NEDC 全中（0.03125–0.13542）；100% 只低估` ✓（1/32=0.03125 … 13/96=0.13542）
- 论文主张表：相对 Dadda `−32.5% / −24.4% / −35.8%`、`−36.5% / −52.7% / −60.6%`；Table 4 `MED 297.9 · ER 66.9%`、`MED 409.7 · ER 94.5%`；Table 5 `28.29 dB / 0.9469`、`22.47 dB / 0.8929` ✓（review_notes B.3/B.6）
- 设计描述：D1 `Fig. 8(d) ｜ PDAEP 最优`、`4 个精确组件 + 7 个非精确盒 + 辅助 HA@3；两级归约`、Stage 1 精确链 `4:2@10 → 4:2@11 → 4:2(3PP)@12 → FA@13`、Stage 2 `(2,1) 3,2:2 + (4,3)/(6,5)/(8,7) 3,3:2 级联 + 6-bit RCA（列 9..14）`；D2 `Fig. 10(f) ｜ 截断 k = 6`、`截断 6 个最低列（k=6，删 21 个 PP）`、`新增精确 FA@7，替换 (7,6)/(6,5)/(5,4) 盒`、`Stage 2 仅剩 1 个 3,3:2 盒 + 行波加法器；以 MED–PDAP 折中选 k=6` ✓（karimi README §1、review_notes B.2）
- 点评：D1/D2 仅点图、无连接表/Cin 级联/4:2 布尔式；ED 符号与式 (3) 相反、PDAP 标度小 10⁶、ER 无公式；综合与图像条件未给；`[13] NED 18.3e-3 劣于 D2，PSNR 31.86 vs 22.47 dB` ✓（review_notes B.5；D2 NED 6.30e-3）

### Slide 7（Karimi 复现）
- 黄金门表：`Table 1/6 → 48/128；8 个 NEDC → 完全一致；NEDC 0.08125；全部低估（精确）` ✓；`D1/D2 ER 66.9%/94.5% → 66.954%/94.446%（数值匹配）` ✓（66.95404 / 94.44580）；`D1 MED/NED 297.9/4.58e-3 → 353.70/5.44e-3（+18.7%，不匹配）` ✓（353.703/65025 = 5.4395e-3）；`D2 409.7/6.30e-3 → 428.53/6.59e-3（+4.6%，不匹配）` ✓（428.531/65025 = 6.5903e-3；+18.74% / +4.60%）
- `RTL 穷举：65,536 向量；Xcelium 15/15、VCS 3/3 PASS（15 个 RTL 设计 = 14 近似 + Dadda）` ✓（karimi README §4.2：15 设计 Xcelium 全 PASS；VCS 对 Dadda/D1/D2 PASS）
- 扫描：`PDAEP 最小在 4 个精确部件：3.97（论文 74.43，论文标度）；5 个起回升` ✓（`PDAEP_values` 3.966 最小后 4.47/4.15/4.02；`paper_PDAEP_fig9` 74.43）；`第 5 个部件：MED 353.7 → 500.9（+41.6%）；RCA 6→4 格，延迟 1.121 → 0.914 ns` ✓（ratio 1.4162）；`截断 k=1..7：MED 354.1 → 544.5 严格递增；PDAP 10.77 → 2.37 严格递减` ✓（354.078→544.5；10.768→2.368）；`D2（k=6）：MED 428.5（1.21×D1；论文 1.375×）；PDAP/D1 ≈ 0.371（论文 0.361）` ✓（1.2103；409.7/297.9=1.3753；90.22/249.82=0.361）
- 结论句：`Table 4 仅 ER 数值匹配（分配间跨度 5–6 pp，非强证据），MED 偏高 +18.7% / +4.6%；本流程 PDAEP 最小移到 k=7，论文选 k=6` ✓（`fig10_checks.PDAEP_argmin_k=7`）
- Genus 表：D1 本复现 `−30.5% / −11.4% / −5.8%`（synth：−30.502 / −11.381 / −5.843）；D2 本复现 `−34.5% / −45.1% / −40.2%`（−34.532 / −45.113 / −40.161）；D1/D2 论文 `−32.5% / −24.4% / −35.8%`、`−36.5% / −52.7% / −60.6%` ✓（列序 延迟/面积/功耗一致）
- 备注 `GPDK045 typical 1.2 V vs 论文 DC 45 nm 1 V；排序 D2 < D1 < Dadda 一致，延迟比例接近；面积/功耗降幅小于论文（无向量默认活动度）` ✓
- 图（`fig8_sweep.png` = Fig. 8(a)–(g) 精确部件扫描 6 子图）与 caption“Dadda 基线 0 mismatch，RTL 与 Python 黄金逐位一致” ✓（karimi README §4.2）

### Slide 8（Karimi 应用与新发现）
- Table 5 对照：`28.29 dB / 0.9469`、`22.47 dB / 0.8929` vs `29.95 dB / 0.9686`、`24.19 dB / 0.9273`；5 图均值 `27.92 dB` / `23.36 dB` ✓（`image_sharpening` 精确值 29.947/0.96858、24.192/0.92728；去掉 hubble 后手算 27.926 / 23.362）
- `S = I + 1.5(I − B)（5×5 高斯核，和 273）；*去掉 hubble`；6 张互异图列表 `astronaut / coffee / chelsea / rocket / stereo_motorcycle / hubble_deep_field` ✓（`images`、`n_images=6, unique_images=6`）
- a：`14 个近似变体（+ 精确 Dadda 参照）100% 只低估` ✓（`all_variants_strictly_underestimate=true`）；`MED 降 D1 −9.6%（353.7→319.7）/ D2 −25.0%`（319.731，−9.60%；321.57，−24.96%）；`ER 升 86.5% / 99.7%`（86.545% / 99.728%，语义为“升至”，见 L-04）；`D1 无 DC 补偿 PSNR 29.95→21.09 dB，补偿后无净收益` ✓（21.087；DC 补偿后 29.947 = 未修正）
- b：`核加权 MED Spearman −0.824（p=0.0003）`（−0.82418，p=0.000289）；`全局 MED/NED −0.675（p=0.0081）`（−0.67473，0.008118）；`ER −0.248（p=0.392）`（−0.24835，0.39192）；`MED_small_0_41 −0.064`（−0.06381）；`MaxED +0.586`（0.58590）✓（`error_pattern_vs_image_quality`）
- `D1/D2 在 ≤41 的 MED 差 2.7×，PSNR 29.95 vs 24.19 dB`（KPI 旁正文：`D2 在 ≤41 的 MED 相对误差 26.3%（D1 为 9.8%）`）✓（2.69×；相对误差 26.3% / 9.78%）
- c：`按行序分配 ER 数值匹配 66.95% / 94.45%（分配间跨度 5–6 pp，非强证据）`；`8192 种掩码下 D1 MED 280–354`（280.37–353.70）；`9534 唯一两交换`；`独立复核均未找到同时匹配 D1+D2 的分配`；`随机分配下 D2−D1 仅 74.8–79.4，论文 111.8` ✓（karimi README §5.2、`limitations`）
- 图（`fig_image_psnr_ssim.png`：14 变体 × 6 图 PSNR/SSIM，红 D1、橙 D2，精确 Dadda 未画入）与 caption ✓

### Slide 9（综合对照）
- 7×3 对照表逐格与旧版一致且与两份 README 一致：3 类指令 + 5 引擎；1 基础 + 7 派生压缩器、2 个两级乘法器、Table 3/4/5；maestro_lite Python 模型（无 RTL）、Fig. 4–6、Table 3×5、lab2；karimi_mult Python 黄金模型 + 15 个 RTL 设计（14 近似 + Dadda）；结构 Tier-0 精确、数值/趋势部分一致（未与官方源码对照）；压缩器/ER/RTL 精确、Table 4 MED +18.7%/+4.6%、PPA 仅比比例 ✓
- 关键结果：`lab2_2 白盒闭式复算（非独立预测）逐项解释 9/9 周期；naive 下界低估 −5.26%~−60.0%；ADP 选 OVL 10.04M vs 最快 TK9 14.26M` ✓；`14 个近似变体全部只低估；核加权 MED 与 PSNR 相关最强（−0.824，p=0.0003）；PP 分配无法同时复现 Table 4` ✓
- 五条经验教训文本与旧版一致 ✓（`01`–`05` 均完整显示，见渲染）

### Slide 10（结论与文献）
- 三点结论：结构可精确复现（Fig. 4/5/6 与压缩器/ER/RTL 对齐；MAC 守恒 inv=1.000 与 14 个近似变体 100% 单边低估）✓；数值复现有边界（`复用 2.0× vs 5.8×、filter 0.028× vs 15.17×、MED +18.7% / +4.6%`）✓；误差图样与口径决定结论（`Spearman −0.824（p=0.0003）最强，优于全局 MED −0.675、ER −0.248`；`ADP 选 OVL（10.04M）而非最快 TK9（14.26M）`；`偏置修正无免费午餐（29.95 → 21.09 dB）`）✓
- 局限与下一步：MAESTRO 假设/未对照官方源码/Table 5、Fig. 13 未复现；Karimi GPDK045 1.2 V vs 45 nm 1 V、功耗仅比比例、6 张互异替图（LIS 离线不可得）、PP 分配与 Cin 级联含反推、Table 4 MED 差异已系统排查未闭环 ✓（两份 README §局限性、`limitations`）
- 参考文献 [1]–[6] 逐项比对 `docs/references.md` / `docs/related_work.md` / 根 `README.md`：
  - [1] 作者 6 人、标题、MICRO 2019 pp. 754–768、DOI `10.1145/3352460.3358252`、arXiv `1805.02566` ✓
  - [2] 作者 4 人（含 `R. Faghih Mirzaee`，与 references.md 一致；karimi README 的 `Fagih` 为笔误，幻灯片用的是正确拼写）、标题、IJCTA 51(7): 3454–3479, 2023、DOI `10.1002/cta.3613`、arXiv `2107.11881` ✓
  - [3] `https://maestro.ece.gatech.edu/`、`https://github.com/maestro-project/maestro` ✓
  - [4] 本组仓库 URL ✓
  - [5] Timeloop `10.1109/ISPASS.2019.00042`、Accelergy `10.1109/ICCAD45719.2019.8942149`、EvoApproxLib `10.1109/JETCAS.2020.3032495` ✓（related_work.md L14/L27/L81–96）
  - [6] 核查日期 2026-12-16、Crossref 被引 MAESTRO 296 / Karimi 10 ✓（references.md L15/L35）

**汇总：pptx/PDF 文本中出现的全部数字与事实性断言均与当前源文件一致，未发现过期数字、错配数字或自相矛盾。**

## 3. 与旧版 `classic_card/Review_team12.pptx` 的差异（是否丢失关键论点）

旧版（10 页，已单独审查）逐页提取文本后与新版本对照：**所有关键论点、数字、判定、局限、参考文献均保留**。仅下列细节被合并/删减，均非关键论点：

| 旧版位置 | 旧版内容 | 新版处理 | 评价 |
|---|---|---|---|
| 旧 Slide 4 | `Fig. 5 A–F … F = 2 簇×3 PE；每例 72 MAC`；`辅助结果 Table 1/2 查表通过` | 仅保留“6/6 A–F 全部一致”；Table 1/2 仍在 Slide 5 表头与 Slide 9 出现 | 可接受（细节） |
| 旧 Slide 5 | `开跨簇多播仍非 15.17×` | `开多播仍非 15.17×` | 可接受（与 README“跨簇权重组播”语义一致，略简） |
| 旧 Slide 8 图 2 | `MED 随操作数幅度分箱变化` 图（`fig_operand_profile.png`） | 图不再放入 deck（`assets/` 仍保留该文件）；关键数字 `D2 相对误差 ≤41 为 26.3%（D1 为 9.8%）`、`≤41 MED 差 2.7×` 以正文形式保留在 Slide 8 | 可接受（任务要求每页一个 exhibit，数字未丢） |
| 旧 Slide 10 结论 03/04 | `评估口径决定结论：… Karimi 用 PDAEP 选 D1、PDAP 选 D2`；`误差图样比均值更重要` 分列 | 合并为 03 一点；“Karimi 以 MED–PDAP 折中选 k=6”（Slide 6）与“PDAEP 最小在 4 个精确部件”“本流程 PDAEP 最小移到 k=7，论文选 k=6”（Slide 7）承接 | 可接受（实质保留） |
| 旧 Slide 1 | 口号 `论文 review · AI 复现 · 证据落盘` | 封面改为 `PAPER REVIEW × AI REPRODUCTION` + 主标题 + 两篇论文两行 | 设计性替换，可接受 |

## 4. 视觉 QA（逐页查看 `slides/render/slide_01..10.png`，2000×1125）

总体：纸白底、IKB 蓝单一强调色、直线直角、无阴影渐变；10 页版式各不相同（封面满版蓝 / 4 栏流程 / 3 栏 + KPI 行 / 左图右 KPI / 左表右图 / 左大数字右表 / 双表 + 图 / 左 a-b-c 右图 + KPI / 大表 + 教训行 / 三栏结论 + 参考文献双栏）；网格对齐（内容左边界 0.75 in、右边界 12.58 in），页脚与页码位置 10 页一致（`footer` y=7.09 in、`pageno` 22 pt IKB 蓝 `NN / 10`）。

| 页 | 观察 | 结论 |
|---|---|---|
| 01 | 满版蓝 + 超大标题 + 浅蓝水印 `12`；四行信息层级清晰；页脚白字对比度略低但可读 | OK |
| 02 | 4 栏等宽（2.70 in + 间距），标题/编号/正文层级清楚；底行“角色隔离”单行完整；无溢出 | OK |
| 03 | 3 栏分栏线 + 4 个 KPI；右栏最后一段末行只剩“数。”一个字符（C-01） | OK（1 处孤字） |
| 04 | 图占满左栏（6.60 × 2.26 in），图内 10 个子图可辨；右 2×2 KPI 对齐；右下 3 条 bullet 完整；`14/14` 说明行未与左侧 KPI 说明重叠 | OK |
| 05 | 7×4 表 + 3 个 KPI + 2 张图 + 底部黑条；表内 2 行换行均在格内；底部黑条文字完整单行；两张图 caption 基线不齐（右高约 0.32 in，C-03）；KPI 说明 9 pt 偏小但清晰 | OK |
| 06 | 左大数字 `48/128`、`0.08125` + 公式行；右上 4×3 表、下两栏 D1/D2 描述、底部 3 条点评；`PDAEP`、`10⁶` 上标正常；无溢出 | OK |
| 07 | 左 6×4 表格 + 5 条 bullet + 结论块；右 5×4 表 + 备注 + 图；左侧 bullet 末行（y≈5.20）到结论块（y≈5.98）之间有约 0.8–1.0 in 空白（C-04，纯留白，非重叠/裁切）；右图内 6 子图可读 | OK |
| 08 | 3×4 表 + 说明 + a/b/c 三段（蓝色 24 pt 字母标记）；右图 + `−0.824` 大 KPI + 两段说明；左下 c 段末行完整；无溢出 | OK |
| 09 | 7×3 大表（行高 0.40–0.82 in，单元格 11 pt）无裁切；五条教训以 3 行排布，编号与加粗小标题清晰；`Table 4 MED +18.7% / +4.6%` 换行正常 | OK |
| 10 | 三栏结论 + 局限段 + 参考文献双栏；右栏 03 段首行以“（”结尾、次行 p=0.0003，另有 4 字短行“−0.248；”（C-02）；参考文献 9 pt 偏小但 2000 px 渲染下可读 | OK（2 处断行小瑕） |

字号统计（按角色，最小 9.0 pt）：正文 10.5–14 pt（Slide 9 表 11 pt）；表格 9.5–11.5 pt；图 caption 9–9.5 pt；KPI 说明 9–11 pt；页脚 9 pt + 页码 22 pt；参考文献 9 pt。无 < 9 pt 文本。无任何文字被裁切、越界、遮挡；`swiss_check` 估计溢出/越界/重叠项为 0，且与人工看图一致。5 张图均未拉伸（宽高比误差 < 0.5%），图内文字为源图自带（约 6–8 pt 等效），属投影时需靠近看的细节，不影响版式。

## 5. 构建脚本可复现性（新位置）

- 方法：把 `build_ppt_swiss.py`、`swiss_common.py`、`swiss_check.py`、`deck_part1/2/3.py`、`assets/` 复制到 `%TEMP%\audit\slides_copy\`，在**另一个 cwd**（`/tmp`）执行 `python ...\slides_copy\build_ppt_swiss.py --strict`（未带 `--export`，未调用 PowerPoint COM）。
- 结果：`SAVED: ...Review_team12.pptx (548014 bytes, 10 slides)`；`SLIDES: 10  textboxes: 163  tables: 6  cells: 117  pictures: 5`；**`ISSUES: 0`**；`EXIT=0`。路径全部由 `__file__` 推导，不依赖 cwd 或绝对路径；`assets/` 随仓库提供即可独立构建（无需 `maestro_lite/`、`karimi_mult/`）。
- 对已提交 pptx 直接运行 `python slides/swiss_check.py slides/Review_team12.pptx`（只读）：`ISSUES: 0`，exit 0。
- 与已提交 pptx 的逐部件比对：zip 条目集合相同；**仅 `docProps/core.xml` 不同**（6 字节差，内容为 `dc:description` 的脚本路径，见 L-01）；全部 10 页 slide XML、notes、布局、图片**逐字节相同**；文本签名（全部形状文本 + 表格单元格 + 备注，364 项）完全一致。由此确认：已提交产物与新脚本产物在内容/版式上等价，且重建不会改变任何可见内容。
- `--export` 未被本次审计执行（避免覆盖 `Review_team12.pdf` 与 `render/`）；从 PDF 元数据（PowerPoint 2021 COM）与渲染件像素级一致可推断 `export_pdf.ps1` 在 00:03:31–35 实际成功运行过。

## 6. 问题清单

无 BLOCKER / MAJOR / MEDIUM。以下为 Low 与 Cosmetic，均不阻塞使用。

| # | 级别 | 位置 | 引文 / 证据 | 说明与建议 |
|---|---|---|---|---|
| L-01 | **Low**（元数据） | `slides/Review_team12.pptx` → `docProps/core.xml` | `<dc:description>Generated by slides/swiss/build_ppt_swiss.py (python-pptx). 2026-12-16.</dc:description>`；当前脚本 `build_ppt_swiss.py` L41 写的是 `slides/build_ppt_swiss.py` | 已提交 pptx 是目录改名（`slides/swiss/` → `slides/`）之前生成的二进制；脚本在 00:03:45（晚于 pptx 00:03:26 / pdf 00:03:32 / render 00:03:34–35）改过这一行注释但没有重建。经比对，除该字符串外与当前脚本重建产物逐字节相同，**可见内容/版式/备注无任何差异**，PDF 元数据也不含该字段。建议：在 `slides/` 下直接运行一次 `python slides\build_ppt_swiss.py --export --strict`（会同时刷新 pdf 与 render），或仅 `--strict` 后重导 PDF。 |
| L-02 | Low（措辞，可选） | Slide 8 标题 | `误差单边低估：核加权 MED 比全局均值更能预测图像质量` | 源文件在 `karimi_mult/results/summary.json` `statistics_note` 明确写 “n=14 时核加权 MED 与全局 MED 的强弱差异未做显著性检验…称‘最强’而非严格‘最佳预测’”。正文（“相关性最强（n=14）”）与 KPI 说明是准确的；标题的“更能预测”比源文件的自我限定略强。可选改为“核加权 MED 与图像质量相关性最强”之类。 |
| L-03 | Low（措辞，可选） | Slide 5 表 R3「早层复用」判定列 | `不一致`（旧版为 `部分 / 不一致`） | 源文件判定为“部分一致 / 滤波不一致”（激活 2.0× 方向一致但幅度小，filter 0.028× 方向相反）。合并为“不一致”可辩护（底部黑条与正文给了精确数字），但若想与 README 逐字一致可用“部分 / 不一致”。 |
| L-04 | Low（歧义，可选，沿用旧版） | Slide 8 a 段 | `ER 升 86.5% / 99.7%` | 实际含义是 ER 由 66.95%/94.45% **升至** 86.5%/99.7%（+19.6 pp / +5.3 pp），并非“升高 86.5%”。因 ER ≤ 100%，误读空间小。可改为“ER 升至 86.5% / 99.7%”。 |
| C-01 | Cosmetic | Slide 3 右栏末段 | `…面积 / 功耗依赖未公开的 28 nm 回归系` / `数。` | 末行只剩“数。”两个字符（孤字行）。可压缩前文 2–3 字或微调字号/框宽消除。 |
| C-02 | Cosmetic | Slide 10 右栏 03 段 | `核加权 MED 与 PSNR 的 Spearman −0.824（` / `p=0.0003）最强，…` / `−0.248；` | 左括号“（”落在行末（中文禁则），且“−0.248；”为 4 字符短行（源于显式换行）。可把“（p=0.0003）”改为不换行或删去括号空格。 |
| C-03 | Cosmetic | Slide 5 图注 | 左图 caption `图｜闭式复算 vs 实测周期（9 配置，log–log）`（y=3.46 in）与右图 caption `图｜面积–周期 Pareto 前沿（8 配置）与每帧 ADP。`（y=3.14 in） | 两张图高度不同（1.73 vs 1.41 in）导致 caption 基线不齐约 0.32 in；不是错误，仅视觉小瑕。可把两图统一高度 1.55 in 或统一 caption 顶部对齐。 |
| C-04 | Cosmetic | Slide 7 左栏 | 5 条扫描 bullet 结束于 y≈5.20 in，结论块起始 y=5.98 in | 中间约 0.8–1.0 in 空白（约一行半），与右栏内容密度相比略空。可把结论块上移或 bullet 行距略增。 |
| C-05 | Cosmetic（信息） | 字号 | Slide 5 图注与 KPI 说明、Slide 7 备注、Slide 10 参考文献、全部页脚为 9.0 pt（全 deck 最小） | 2000 px 渲染下可读，投影后排参考文献/图注偏小；若再动版式，建议参考文献 9.5–10 pt、Slide 5 KPI 说明 9.5 pt。 |
| C-06 | Cosmetic（信息） | `slides/assets/fig_operand_profile.png` | SHA-256 `276fb7123eee…` 与 `karimi_mult/results/plots/fig_operand_profile.png` 一致，但未嵌入新 pptx（5 张内嵌图不含它） | 旧版 Slide 8 第二张图不再使用；`slides/README.md` 说 `assets/` 有 6 张结果图属实。可保留作素材或删除并同步 README，不影响交付。 |

## 7. 审计结论重述

- 10 页 / 10 页（pptx = PDF），16:9；10/10 页有页脚 `第 12 组 · 论文 review 与 AI 复现` 与 `NN / 10`；10/10 页有非空演讲者备注；PDF 由 Microsoft PowerPoint 2021 导出；`render/*.png` 与当前 PDF 逐像素一致（10/10，mean_abs_diff 0）。
- 全部指定核对项（MAESTRO 72/4 步、Fig. 5 A–F、15,552/36 项/Cluster 1 t=1 X'=2、MAC 不变量、复用 2.0×/0.028× vs 5.8×/15.17×、晚层 ±100% vs <11%、自适应 −13.0%/−12.1% vs −37%/−10%、lab2 白盒非独立预测、naive −5.26%…−60.0%/−30.6%、ADP 10.04M vs 14.26M、9/9、1620 MAC；Karimi 48/128 与 0.08125、ER 66.954%/94.446%、MED 353.70/428.53 vs 297.9/409.7（+18.7%/+4.6%）、15 个 RTL 设计、Genus D1/D2 实测与论文比值、扫描 PDAEP=4、+41.6%、1.121→0.914、截断 354.1→544.5 / 10.77→2.37、图像 29.95/0.9686 与 24.19/0.9273、5 图均值 27.92/23.36、6 图列表、14 变体、100% 低估、偏置 −9.6%/−25.0% 与 ER 86.5%/99.7%、PSNR 29.95→21.09、相关 −0.824(p=0.0003)/−0.675/−0.248(p=0.392)、MED_small −0.064、MaxED +0.586、PP 敏感性 66.95/94.45、MED 280–354、9534 两交换、D2−D1 74.8–79.4 vs 111.8；全部参考文献/DOI/arXiv/仓库 URL）**逐项核对一致**。
- 旧版关键论点无丢失；构建脚本在新位置可独立复现（临时副本 `--strict` 退出码 0、`ISSUES: 0`，与已提交 pptx 仅差 `docProps/core.xml` 中一处旧路径字符串）。
- 最终判定：**PASS WITH FIXES**（修复 L-01 一行元数据漂移即可视为完全干净；L-02~L-04 与 C-01~C-06 均为可选润色）。

---

## Post-audit fix note (2026-12-17)

独立审计后的低风险修订已落地并重新生成（`python slides/build_ppt_swiss.py --export --strict` → `SLIDES: 10, ISSUES: 0, PDF_PAGES: 10`）：

- L-01：用已修正 `dc:description` 路径的当前脚本重新生成 pptx/pdf/render，元数据漂移消除。
- L-02（Slide 8 标题）：改为“误差单边低估：核加权 MED 与图像质量相关性最强”。
- L-03（Slide 5 早层复用判定）：改为“部分 / 不一致”。
- L-04（Slide 8 a 段）：改为“ER 升至 86.5% / 99.7%”。

重新生成后的指纹：
- `slides/Review_team12.pptx` sha256 `940f86bd5a5edddf23a7aef7f646412b0416e4d149ec1a60946a89d9d73d091a`（548003 bytes）
- `slides/Review_team12.pdf` sha256 `dec1c345ab66db50df9a3c4fc98d183cb786dd3e675a14d1b0c30a247a022355`（751032 bytes，10 页）
- `slides/render/slide_01..10.png` 已随同一命令重新渲染（与当前 PDF 一致）。
其余 C-01..C-06 为外观可选润色，未改版式。
