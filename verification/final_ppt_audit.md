# Final Independent Audit — Review PPT（第 12 组）

- 审计对象：`slides/Review_team12.pptx`、`slides/Review_team12.pdf`、`slides/render/slide_01..10.png`、`slides/build_ppt.py`（以及 `slides/README.md`、`slides/assets/`）
- 审计日期：2026-12-16
- 审计方式：只读检查（python-pptx 1.0.2、PyMuPDF、Pillow、直接读取源码/结果 JSON）；仅在系统临时目录中复制 `build_ppt.py + assets/` 做复现试跑；未修改仓库内任何既有文件，未运行 git。
- 稳定性说明：审计开始时（23:13–23:15）检测到有另一进程在反复重建 slides 产物；本报告全部结论基于最终稳定版本（自 23:15:46 起未再变化，审计至 23:20 复核一致）。该期间 `verification/final_fix_verify.md` 也由该进程新增，非本次审计写入。

## 结论（Verdict）

**PASS WITH FIXES**（内容/数字/引用/页数/页脚/渲染一致性全部通过；仅有 6 项 Low/cosmetic 排版与措辞问题，无任何 BLOCKER/MAJOR 事实或数字错误）

## 被审计产物指纹（最终稳定版）

| 文件 | 大小 (bytes) | mtime | SHA-256 |
|---|---:|---|---|
| `slides/build_ppt.py` | 74,314 | 2026-12-16 23:15:31 | `80a4028b93b964e7ecb730005369b1b94f741979a3da975836e2a65a8cda6cb0` |
| `slides/Review_team12.pptx` | 607,636 | 2026-12-16 23:15:36 | `4cbf8d160b73d0dece08341b57df9a34b5bf0e6b773b691f19db060a7af08c5a` |
| `slides/Review_team12.pdf` | 926,505 | 2026-12-16 23:15:42 | `c86d190a49ed6facfc53c150afb7cb70bcb1cd3d084b5c69ad2fe697f54e9eb8` |
| `slides/README.md` | 4,747 | 2026-12-16 23:13:58 | `1b21893697312078020e919b345651fbfa4f44da5419e80223c97ab6bbd4225c` |
| `slides/render/slide_01.png` … `slide_10.png` | 128,585 / 266,213 / 272,255 / 311,677 / 388,002 / 299,788 / 345,762 / 373,105 / 289,409 / 346,274 | 23:15:45–23:15:46 | 见下方 QA 记录（PNG 与当前 PDF 像素级一致） |

时间顺序正确：`build_ppt.py` (23:15:31) → `pptx` (23:15:36) → `pdf` (23:15:42) → `render/*.png` (23:15:45–46)。

## 1. 页数、页脚、PDF/PNG 一致性

| 检查项 | 结果 |
|---|---|
| python-pptx 幻灯片数 | **10**（≤10，允许“10 页以内”） |
| PyMuPDF PDF 页数 | **10**（= 幻灯片数），每页 960×540 pt（16:9） |
| PDF 元数据 | Creator/Producer = Microsoft® PowerPoint® 2021；creationDate/modDate = `D:20261216231542+08'00'`；title/author 正确 |
| 页脚（pptx） | 第 1–10 页全部含 `第 12 组 · 论文 review 与 AI 复现` 且页码依次为 `01 / 10` … `10 / 10` |
| 页脚（PDF 文本层） | 第 1–10 页全部含 `第12 组· 论文review 与AI 复现` 且页码 `01`…`10` 齐全 |
| PDF 与 PPTX 内容一致性 | 逐形状/单元格比对：所有文本块均出现在对应 PDF 页（仅 PDF 抽取在项目符号/换行处插入 `•`/空格，属抽取伪差）；PDF 图片总数 6 = PPTX 图片数 6（第 4 页 1、第 5 页 2、第 7 页 1、第 8 页 2） |
| PNG 渲染件 | 10 张，全部 2000×1125 RGB；与当前 PDF 同页渲染逐像素比对：10/10 页 `mean_abs_diff = 0.000, max = 0`（完全一致） |
| PPTX 内嵌图片 vs `slides/assets/` vs 源结果图 | 6 张资产哈希均与 `maestro_lite/results/`（fig_reuse_factors、fig_lab2_pareto、fig_lab2_pred_vs_measured）和 `karimi_mult/results/plots/`（fig8_sweep、fig_image_psnr_ssim、fig_operand_profile）完全相同 |

## 2. 文本与数字逐项核对（pptx + PDF 文本层）

核对基准：`maestro_lite/README.md` + `maestro_lite/results/summary.json`（含 fig4_summary.json、trend_comparison.json、lab2_crosscheck_rows）、`karimi_mult/README.md` + `karimi_mult/results/summary.json`（含 golden_gate_debug.json、bias_analysis.json、synthesis、image_sharpening、error_pattern_analysis.json）、`docs/review_notes.md`、`docs/references.md`、`docs/related_work.md`。

### Slide 1（封面）
- `MAESTRO（MICRO 2019） · 近似 8-bit 乘法器（IJCTA 2023）` ✓（两篇论文 venue/年份正确）
- 仓库 `github.com/ghvh965/AI-Aided-Digital-System-and-Architecture-Design-reproduction` ✓（与根 `README.md` HTTPS 地址及 `build_ppt.py` 中 `REPO_URL` 一致，仅省略 `https://` 前缀）
- 日期 `2026-12-16`、第 12 组 ✓；页脚 `01 / 10` ✓

### Slide 2（选题与 AI 复现流程）
- `MAESTRO（MICRO 2019）｜体系结构层`、`Karimi et al.（IJCTA 2023）｜电路层` ✓
- `2018 arXiv → 2026 生态`（arXiv:1805.02566 首次提交 2018-05-04）✓；`2021 arXiv → 2023 期刊`（arXiv:2107.11881 2021-07-25，IJCTA 51(7) 2023）✓
- 流程 1–5 步、`Xcelium / VCS 65,536 向量`、分角色审计 ✓（与根 README、`karimi_mult/README.md`、`verification/README.md` 流程描述一致）
- 工具与环境：`Python 3.14`、`numpy / scipy / skimage / PyMuPDF`、`Xcelium 21.09`、`VCS Q-2020.03`（源为 Q-2020.03-SP2-7，缩写可接受）、`Genus 19.17`、`GPDK045 typical 1.2 V` ✓（根 README 第 37–38 行、`karimi_mult/README.md` 第 75–79 行）
- 仓库布局表：`maestro_lite` / `karimi_mult` / `docs` / `papers`（papers PDF/txt 被 .gitignore 排除、不随仓库分发，见 `docs/references.md` §4）/ `slides` ✓（`docs` 行的 digest 措辞见 Issues #5）

### Slide 3（MAESTRO 论文 review）
- 指令与五引擎：`SpatialMap(size, offset)`、`TemporalMap(size, offset)`、`Cluster(k)`；Tensor / Cluster / Reuse / Performance / Cost；输出 Performance Report（runtime、NoC 带宽）与 Cost Report（活动次数、buffer 需求）；`Cacti 28 nm` 归一化到 MAC ✓（`docs/review_notes.md` 第 15、17 行）
- 代价模型：`Init × Steady × Edge`、`Steady = max(ingress, egress, compute)`、`full-init 取三者之和`、`buffer = 2 × Max(...)`、能量可替换为 Accelergy ✓（review_notes 第 17 行）
- 头条数字：`90–95% accuracy vs RTL；平均绝对误差 3.9%`、`1029–4116×`、`激活 5.8× · filter 15.17×；晚层差 <11%`、`自适应：runtime −37% · 能量 −10%`、`NVDLA-like：2.16× 功耗 · 10.6× SRAM · 80% PE · 65% EDP · 62% throughput`、`DSE：480M 搜索 / 2.5M 有效 / 0.17M 每秒` ✓（review_notes 第 31、33、55–61 行）
- 批判性点评：缺闭式 `GetNumPSums / GetDelay`；能量常数/层形状/tile/NoC 延迟未给 ✓；`1029–4116×` 与“10 ms vs 7.2–28.8 h”不自洽（约 `25 s`，notes 为 25.2 s）✓；`valid 四组和 0.87M vs 2.5M` ✓；`62% throughput 方向存疑` ✓；仅 MAERI RTL 与 Eyeriss 报告值、只验 runtime、DRAM/访问计数/buffer/能量未验证、28 nm 回归系数未公开 ✓（review_notes 第 37、43、45 行）

### Slide 4（MAESTRO 复现）
- KPI `4 步 · 72 MAC`（`Fig. 4：4 步与 Fig. 4(e) 一致；x'=12、S=6`）✓（`fig4_summary.json`: `time_steps=4, macs_total=72, x_out=12, s=6`）
- `A–F 6 / 6`、`F = 2 簇×3 PE；每例 72 MAC` ✓（`fig5_cases`：6 例均 72 MAC；F 为 6 PE = 2 簇 × 3；review_notes 第 23 行）
- `15,552 MAC`、`Fig. 6(d) 36 项核对全一致；MAC 不变量成立` ✓（`fig6_macs=15552`、`fig6d_checks=36`、`fig6d_mismatches=0`、`fig6d_paper_table_matched=true`）
- `14 / 14 测试`、`run_all.py 3.4 s` ✓（`maestro_lite/tests/test_model.py` 共 14 个 `def test_*`；`summary.json` `run_time_seconds.total = 3.3556`）
- Table：`Fig. 5 A–F`、`Table 3` `5 dataflow × 5 layer 全部 inv=1.000` ✓（`all_mac_invariants_ok=true`；README Fig.4/5/6、Table 3 25 组）
- `14 项测试全通过；Fig. 4 = 72 MAC；Fig. 6 = 15,552 MAC，Fig. 6(d) 36 项核对全一致（含 Cluster 1 t=1 X'=2，loop nest 差异已披露）` ✓（`fig6d_note`）
- 评估模型：`256 PE、32 GBps、16-bit`（`num_pes=256, noc_bw_gbps=32.0, data_bytes=2`）✓；`25 组评估（5×5）`、输出文件 `dataflow_eval.csv / trend_comparison.json / lab2_validation.csv` ✓
- 图片 `fig_reuse_factors` 与 `maestro_lite/results/fig_reuse_factors.png` 完全一致 ✓

### Slide 5（MAESTRO 复现 vs 论文 + lab2_2 复算）
- Tier-0 行：`4 步/72 MAC；A–F 一致；15,552 MAC、36 项全一致 || 精确` ✓
- 趋势吻合行：论文 `晚层 C-P 能量最高、L2 主导；YX-P 带宽前二；自适应更优`（`docs/review_notes.md` 第 33 行 + `maestro_lite/README.md` 第 205–206 行读图：CONV11 C-P≈910 最高、YX-P 带宽前二、按算子自适应更省）✓；本复现 `C-P 17.4 vs 5.6–7.4（L2 占 0.69）；YX-P 3/5 层 bw_req 最高；adaptive 同向` ✓（`trend_comparison.json`：late C-P total 17.4016、l2_share 0.6897，其余 5.604–7.403；YX-P 在 early_r50c1/early_vgg16_c1/depthwise_3x3 共 3/5 层最高且在全部 5 层前二）✓
- 早层复用行：论文 `YR-P/KC-P：激活 5.8×、filter 15.17×`；本复现 `激活 2.0×；反向 filter 0.028× || 部分/不一致` ✓（`trend_comparison.json`：act_ratio 2.0；filter_ratio early_r50c1 0.02778→0.028，early_vgg16_c1 0.01176；paper 5.8 / 15.17）
- 晚层复用行：论文 `YR-P 与 KC-P 差 <11%`；本复现 `激活 +100%、filter −91.7% || 不一致` ✓（`act_rel_diff_pct=100.0`，`filter_rel_diff_pct=−91.6667`，paper `<11%`）
- 自适应行：论文 `runtime −37%、能量 −10%`；本复现 `runtime −13.0%、能量 −12.1% || 方向一致` ✓（`adaptive_runtime_reduction_pct_vs_best_static=12.9539→13.0`，`adaptive_energy_reduction_pct_vs_best_static=12.0979→12.1`；`paper_claim="37% runtime and 10% energy reduction"`）
- 差异原因行：`缺公式、常数、tile 尺寸与跨簇多播` / `按文字定义 + 显式假设；不硬凑 5.8× 等数值 || 缺口` ✓
- 差异说明卡：`YR-P 每有效簇仅 1 行 Y'，权重复用 12；KC-P 为 144（论文读图 ~150）` ✓（`maestro_lite/README.md` 第 215 行）；`KC-P 仅 3 PE 活跃但权重跨整层 → 12544；YR-P 仅 348（开跨簇多播仍非 15.17×）` ✓（README 第 217 行；early_r50c1 filter_reuse KC-P=12544、YR-P=348.44）；`Fig. 11 的复用定义 / 分块 Sz 与 fetch 口径未明，无法唯一还原；不硬凑数值` ✓（README 第 212 行）
- lab2_2（白盒闭式重定性，非独立 MAESTRO 预测）：
  - 标题 `lab2_2 RTL 9 配置：白盒闭式交叉核对（非论文）` ✓
  - `白盒闭式复算（由 lab2_2 RTL FSM 语义导出）：逐项解释 9/9 实测周期；0% 偏差为构造性，非独立 MAESTRO 预测。` ✓（`lab2_crosscheck.whitebox_derived=true`、`cycle_model_kind` 明确“NOT an independent MAESTRO directive-driven prediction”、`analytic_cycles_note`：0% deviation is constructive；未宣称独立预测/0.000% 误差）
  - `naive 峰值下界 ceil(MACs/(P_OC·P_K))：低估 5.26%–60.0%，平均 −30.6%。` ✓（`naive_underprediction_pct_range=[−60.0, −5.2632]`，`naive_mean_abs_err_pct=30.5764`）
  - `9/9 周期由 masked lanes / 分组 occupancy + EMIT drain 解释；并行度越高 naive 越低估。` ✓（lab2 rows：lane_utilization 从 94.7% 降到 40%，naive 误差随并行度增大；README lab2 分析）
  - `固定层 IN 5×6×2 → OUT 5×6（90 输出，1620 MAC）；9 组 RTL / Genus 快照。` ✓（`lab2_crosscheck.layer`：IN_H=5, IN_W=6, IN_C=2, OUT_C=3, K=3×3, outputs=90, total_macs=1620；9 行 rows）
- ADP 注释：`P_OC3_TK2_OVL 最低 10.04M（303 拍 · 33,151 µm² · slack 0.023 ns）；最快的 P_OC3_TK9 仅 150 拍，但 ADP 14.26M（95,090 µm² · slack 0.000 ns）` ✓（rows：OVL cycles 303、area 33151.36、slack 0.023、ADP 10,044,862.08；TK9 cycles 150、area 95090.133、slack 0.0、ADP 14,263,519.95；`adp_minimizing_config=P_OC3_TK2_OVL`、`fastest_config=P_OC3_TK9`）
- 图片 `fig_lab2_pred`、`fig_lab2_pareto` 与源图哈希一致 ✓

### Slide 6（Karimi 论文 review）
- `3,3:2：低列 a1–a3（2^k）+ 高列 b1–b3（2^(k+1)）+ Cin；7 输入 / 128 模式，48/128 出错，ED ∈ {−2, −4}，MEDC 13/16，NEDC 0.08125，均低估。` ✓（`summary.json.golden_gate.compressor_table1`：rows 32、wrong 48/128、ED_values −2:44/−4:4、mean_abs_ED 13/16、NEDC 13/160=0.08125、all_underestimates=true；review_notes 第 75、103 行）
- 公式 `Sum = s_a ⊕ Cin · Carry = s_b ∨ c_a ∨ (s_a ∧ Cin) · Cout = c_b` ✓（`karimi_mult/README.md` 第 15 行 `Sum = s_a ^ Cin; Carry = s_b | c_a | (s_a & Cin); Cout = c_b`）
- 7 个派生压缩器名称、`8 个 NEDC 全中（0.03125–0.13542）；所有派生压缩器 100% 只低估。` ✓（`compressor_table6.compressors` 8 项：3,3:2、去 Cin、3,2:2 去 Cin、2,3:2、2,2:2、1,3:2、1,2:2、1,2:2 去 Cin；NEDC_float 0.03125–0.1354167；all_match=true、all_underestimate=true；Table 6 行 32 与 paper 0.0555↔1/18 舍入已注明）
- 论文主张表（Table 3/4/5）：
  - 相对 Dadda（延迟/面积/功耗）D1 `−32.5% / −24.4% / −35.8%`，D2 `−36.5% / −52.7% / −60.6%` ✓（`synthesis.ratios_vs_dadda_paper`；与 paper 原始值 1.26/1040/582.33、0.85/786/373.9、0.80/492/229.31 复算一致）
  - 误差（Table 4）D1 `MED 297.9 · ER 66.9%`、D2 `MED 409.7 · ER 94.5%` ✓（`multiplier_table4.paper`）
  - 图像锐化（Table 5）D1 `28.29 dB / 0.9469`、D2 `22.47 dB / 0.8929` ✓（`image_sharpening.paper_table5_means`：28.29/0.946871、22.47/0.892929；review_notes 第 110 行）
- 结构描述：D1 `Fig. 8(d) · 4 个精确组件（PDAEP 最优）`、Stage 1 `7 个非精确盒 + 辅助 HA@3；精确链 4:2@10 → 4:2@11 → 4:2(3PP)@12 → FA@13`、Stage 2 `4 个非精确盒——(2,1) 3,2:2 + (4,3)/(6,5)/(8,7) 3,3:2 级联 + 6-bit RCA（列 9..14）`、`4 个精确组件 + 7 个非精确盒 + helper HA@3；两级归约` ✓（`karimi_mult/README.md` 第 18–19 行）
- D2：`Fig. 10(f) · 截断 6 个最低列（k=6）`、`删 21 个 PP`、`新增精确 FA@7，替换 (7,6)/(6,5)/(5,4) 盒`、`仅剩 1 个 3,3:2 盒 + 行波加法器` ✓（README 第 20–21、199 行；review_notes 第 77 行）
- 批判性点评：点图反推/无连接表、Cin 级联与 4:2 布尔式 ✓；`ED 符号与式 (3) 相反、PDAP 标度小 10⁶、ER 无公式；综合与图像条件未给` ✓（review_notes 第 91、93 行）；`反例：[13] NED 18.3e-3 劣于 D2，PSNR 31.86 vs 22.47 dB` ✓（review_notes 第 95 行）

### Slide 7（Karimi 复现）
- 误差黄金门表：
  - `Table 1/6 || 48/128；8 个 NEDC || 完全一致；NEDC 0.08125；全部低估 || 精确` ✓（`compressor_table1.matches_paper_table1=true`、`compressor_table6.all_match=true`）
  - `D1 / D2 ER || 66.9% / 94.5% || 66.954% / 94.446% || 数值匹配` ✓（D1 ER 66.95404、D2 ER 94.44580）
  - `D1 MED/NED || 297.9 / 4.58e-3 || 353.70 / 5.44e-3（+18.7%） || 不匹配` ✓（ours MED 353.703125、NED 0.0054395、+18.7%；status MISMATCH “+18.7%: 353.70 vs 297.9”）
  - `D2 MED/NED || 409.7 / 6.30e-3 || 428.53 / 6.59e-3（+4.6%） || 不匹配` ✓（ours MED 428.53125、NED 0.0065903、+4.6%）
  - `RTL 穷举 || — || 65,536 向量：Xcelium 15/15、VCS 3/3 PASS（14 近似 + Dadda） || 通过` ✓（`rtl_simulation`：15 variants、`xrun_all_variants_bit_exact=true`、`vcs_dadda_d1_d2_bit_exact=true`、`dadda_exact_passes_65536=true`；karimi README 第 123–124、284 行）
- PPA 表（相对 Dadda）：D1 本复现 `−30.5% / −11.4% / −5.8%`，D1 论文 `−32.5% / −24.4% / −35.8%`；D2 本复现 `−34.5% / −45.1% / −40.2%`，D2 论文 `−36.5% / −52.7% / −60.6%` ✓（`synthesis.d1`：−30.5022 / −11.3815 / −5.8432；`synthesis.d2`：−34.5319 / −45.1134 / −40.1609；论文列同 Table 3）
- 说明 `GPDK045 typical 1.2 V vs 论文 DC 45 nm 1 V；排序 D2 < D1 < Dadda 一致，延迟比例接近；面积 / 功耗降幅小于论文（无向量默认活动度）` ✓（`synthesis.flow`、README 第 217 行）
- 扫描与断言：
  - `PDAEP 最小在 4 个精确部件：3.97（论文 74.43，论文标度）；5 个起回升。` ✓（`sweeps.fig8_checks`：PDAEP_argmin=4，值 3.9664→3.97，paper_PDAEP_fig9[3]=74.43，n=5 起 4.4667/4.1546/4.0167 > 3.9664，`PDAEP_min_at_4_components=true`）
  - `第 5 个部件：MED 353.7 → 500.9（+41.6%）；RCA 6→4 格，延迟 1.121 → 0.914 ns。` ✓（`MED_ratio_5_over_4=1.41615`，MED_values[3]=353.703125、[4]=500.8984375；comment：6-cell RCA→4-cell，delay 1.121→0.914）
  - `截断 k=1..7：MED 354.1 → 544.5 严格递增；PDAP 10.77 → 2.37 严格递减。` ✓（`fig10_checks`：MED_strictly_increasing=true，354.078→544.5；PDAP_strictly_decreasing=true，10.7677→2.36796）
  - `D2（k=6）：MED 428.5（1.21×D1；论文 1.375×）；PDAP/D1 ≈ 0.371（论文 0.361）。` ✓（`MED_ratios_vs_D1[5]=1.21027`；409.7/297.9=1.3753；ours PDAP/D1=4.1581/11.2139=0.3708；paper 90.22/249.82=0.3611；README 第 199–200 行）
- 结论：`压缩器 / RTL / 综合趋势全部复现；Table 4 仅 ER 数值匹配（分配间跨度 5–6 pp，非强证据），MED 偏高 +18.7% / +4.6%；本流程 PDAEP 最小移到 k=7，论文选 k=6。` ✓（`fig10_checks.PDAEP_argmin_k=7`；README 第 162、272 行 ER 跨度约 5–6 pp；`PDAEP_values_ours_paper_scaled` 最小值在 index 6 即 k=7 为 1.2894；论文选 D2 k=6）
- 图片 `fig8_sweep` 与 `karimi_mult/results/plots/fig8_sweep.png` 哈希一致 ✓；图注 `Dadda 精确基线 0 mismatch；RTL 与 Python 黄金逐位一致` ✓

### Slide 8（Karimi 图像、误差图样与新发现）
- 图像表：`Design #1 || 28.29 dB / 0.9469 || 29.95 dB / 0.9686 || 27.92 dB`；`Design #2 || 22.47 dB / 0.8929 || 24.19 dB / 0.9273 || 23.36 dB` ✓（`image_sharpening.ours_means_substitute_images`：D1 29.94704/0.968579→29.95/0.9686，D2 24.19177/0.927276→24.19/0.9273；去 hubble 后 5 图均值独立复算：D1 27.9224→27.92、D2 23.3604→23.36 dB）
- `S = I + 1.5(I − B)（5×5 高斯核，和 273）；*去掉 hubble。替代图 6 张两两互异：astronaut / coffee / chelsea / rocket / stereo_motorcycle / hubble_deep_field。` ✓（`image_sharpening.pipeline`、`images`、`unique_images=6`、`substitution_note`；review_notes 第 79 行核和 273）
- a｜`14 个近似变体（+ 精确 Dadda 参照）100% 只低估` ✓（`bias_analysis.signed_error` 14 个变体：全部 `fraction_overestimate_pct=0.0`、`min_ed=0`；`all_variants_strictly_underestimate=true`；`n_approximate_variants_in_image_metrics=14`）
- `b=median(ED) 附近：MED 降 D1 −9.6%（353.7→319.7）/ D2 −25.0%，ER 升 86.5% / 99.7%` ✓（D1：median_ED=256，grid_best_b=256，MED 353.703→319.731，MED_reduction 9.6047%，ER 86.5448%；D2：median_ED=246、grid_best_b=248，MED 428.531→321.570，reduction 24.9599%，grid_best_ER 99.7284%；README 第 246 行原文 `ER 94.45%→99.7%`、根 README 第 183 行同）
- `D1 无 DC 补偿 PSNR 29.95→21.09 dB，补偿后无净收益` ✓（`image_bias_experiment.mult_apx_d1_b256`：PSNR no compensation 21.08736，DC compensated 29.94704 = b0；README 第 247 行）
- b｜`核加权 MED Spearman −0.824（p=0.0003），强于全局 MED/NED −0.675（p=0.0081）、ER −0.248（p=0.392）、MED_small_0_41 −0.064 与 MaxED +0.586；D1/D2 在 ≤41 的 MED 差 2.7×，PSNR 29.95 vs 24.19 dB。` ✓（`error_pattern_analysis.feature_correlations`：kernel_weighted_MED −0.82418, p=0.0002887→0.0003；MED/NED −0.67473, p=0.008118→0.0081；ER −0.24835, p=0.39192→0.392；MED_small_0_41 −0.06381→−0.064；MaxED +0.58590→+0.586；d1_vs_d2 2.69×→2.7×，PSNR 29.95 vs 24.19）
- c｜`按行序分配 ER 数值匹配 66.95% / 94.45%（分配间跨度 5–6 pp，非强证据）；8192 种掩码下 D1 MED 280–354；已实现脚本系统搜索（含 9534 唯一两交换）+ 独立复核均未找到同时匹配 D1+D2 的分配（随机分配下 D2−D1 仅 74.8–79.4，论文 111.8）。` ✓
  - 行序分配 ER：`multiplier_table4.ours_row_order_PP_assignment` D1 66.95404→66.95、D2 94.44580→94.45；ER 分配间跨度约 5–6 pp ✓（README 第 162、272 行；golden_gate_debug `C_orientation_masks.ER_min/max` 61.86–66.95）
  - 8192 掩码 D1 MED：`C_orientation_masks.MED_min=280.367`、`MED_max=353.703` → 280–354 ✓
  - 系统搜索：README 第 164 行 1024 Cin 开关、8192 方向掩码、60 随机、140 单交换、19460 有序对 → `n_unique_two_swap_assignments=9534`；`two_swap.n_matching_paper_MED_and_ER=0` ✓
  - 独立复核：README 第 165 行 `research/karimi_golden_check.md` 更大规模搜索同样 ~75–80、只找到 D2 单独匹配接线，`Table 4 的 D1+D2 联合表值在已探索的所有族中不可达` ✓（“未找到同时匹配 D1+D2 的分配”表述准确）
  - 随机分配 `D2_minus_D1_MED_range=[74.78125, 79.41796875]` → 74.8–79.4；`paper_D2_minus_D1_MED=111.8`（409.7−297.9）✓
- 图注：`14 个近似变体在 6 张互异替代图上的平均 PSNR / SSIM（红 D1、橙 D2；精确 Dadda 参考未画入）` ✓（图中 d1 红柱、d2 橙柱、其余 12 蓝柱，无 Dadda）；`MED 随操作数幅度分箱变化；D2 相对误差在 ≤41 为 26.3%（D1 为 9.8%）` ✓（`operand_profile`：D2 relative_error_small_0_41_pct=26.285→26.3%，D1 9.778→9.8%）
- 图片 `fig_image_psnr_ssim`、`fig_operand_profile` 与源图哈希一致 ✓

### Slide 9（两篇论文对比与反思）
- 维度表：`3 类指令 + 5 引擎；DSE 工具；MAERI RTL / Eyeriss 报告值验证` ✓；`1 个基础 + 7 个派生压缩器；2 个两级乘法器；Table 3/4/5` ✓（与 review_notes 第 15、17、75–83 行一致）
- `karimi_mult：Python 黄金模型 + 15 个 RTL 设计（14 近似 + Dadda）及 RTL 仿真、Genus 综合与图像` ✓（README 第 43、284 行）
- `结构 Tier-0 精确；数值 / 趋势部分一致（未与官方源码对照）` ✓；`压缩器 / ER / RTL 精确；Table 4 MED +18.7% / +4.6%，PPA 仅比比例` ✓
- `lab2_2：白盒闭式复算（非独立预测）逐项解释 9/9 周期；naive 下界低估 −5.26%~−60.0%；ADP 选 OVL 10.04M vs 最快 TK9 14.26M` ✓；`14 个近似变体全部只低估；核加权 MED 与 PSNR 相关最强（−0.824，p=0.0003）；PP 分配无法同时复现 Table 4` ✓
- 可复现性障碍两列 ✓（review_notes 第 43、45、91、93 行）
- Lessons：`不硬凑 297.9 / 5.8×；保留差异、证据与原因，Table 4 与复用差异均如实呈现。` ✓；`穷举 65,536 向量、Xcelium、VCS、Genus、python-pptx 页数检查` ✓

### Slide 10（总结与展望 + 参考文献）
- 四点结论：Fig.4/5/6 与 Karimi 压缩器/ER/RTL 对齐 ✓；`MAESTRO 用 ADP 选 OVL（10.04M）而非最快 TK9（14.26M）；Karimi 用 PDAEP 选 D1、PDAP 选 D2` ✓（review_notes 第 83 行：按 PDAEP 和 MED 选 Design #1，按 PDAP、延迟和面积选 Design #2）；`核加权 MED 与 PSNR 的 Spearman −0.824（p=0.0003）最强，优于全局 MED −0.675、ER −0.248；偏置修正无免费午餐` ✓
- 局限与下一步：`Table 5 / Fig. 13 未复现` ✓（`maestro_lite/README.md` 第 279 行：Table 5、Fig. 13 DSE、NVDLA 2.16×/10.6×/65% 未复现）；`综合 GPDK045 1.2 V vs 论文 45 nm 1 V；功耗用默认活动度，仅比比例` ✓；`图像为 6 张互异替代图（LIS 离线不可得）` ✓（`image_sharpening.substitution_note`：Local Image Sharpness Database 无法下载）；`PP 分配与 Cin 级联含反推成分；Table 4 MED 差异已系统排查，未闭环到原值` ✓（README 第 272 行）
- 参考文献与资源（逐项对照 `docs/references.md`、`docs/related_work.md`）：
  - [1] H. Kwon, P. Chatarasi, M. Pellauer, A. Parashar, V. Sarkar, T. Krishna. “Understanding Reuse, Performance, and Hardware Cost of DNN Dataflows: A Data-Centric Approach Using MAESTRO.” MICRO 2019, pp. 754–768. DOI: 10.1145/3352460.3358252；arXiv:1805.02566. ✓（references.md 第 9–13 行）
  - [2] F. Karimi, R. Faghih Mirzaee, A. Fakeri-Tabrizi, A. Roohi. “Design and evaluation of ultra-fast 8-bit approximate multipliers using novel multicolumn inexact compressors.” IJCTA 51(7): 3454–3479, 2023. DOI: 10.1002/cta.3613；arXiv:2107.11881. ✓（references.md 第 28–32 行）
  - [3] `https://maestro.ece.gatech.edu/`；`https://github.com/maestro-project/maestro` ✓（references.md 第 41–43 行）
  - [4] `github.com/ghvh965/AI-Aided-Digital-System-and-Architecture-Design-reproduction` ✓（根 README 第 6、233 行）
  - [5] Timeloop（ISPASS 2019，DOI: 10.1109/ISPASS.2019.00042）；Accelergy（ICCAD 2019，DOI: 10.1109/ICCAD45719.2019.8942149）；EvoApproxLib（IEEE JETCAS 2020，DOI: 10.1109/JETCAS.2020.3032495） ✓（related_work.md 第 14、27 行）
  - [6] `Crossref / arXiv / OpenAlex / GitHub API，2026-12-16；Crossref 被引：MAESTRO 296、Karimi 10。` ✓（references.md 第 3、15、35 行）
- `谢谢 · 欢迎提问与指正`、页脚 `10 / 10` ✓；无“10 页以内”违规（恰好 10 页）

## 3. 视觉 QA（逐页 Read 查看 slides/render/slide_01..10.png）

| 页 | 结论 | 备注 |
|---|---|---|
| 1 | OK | 封面标题/副标题/仓库/右侧卡片/页脚排版正常，无溢出 |
| 2 | OK | 两张选题卡、5 步流程、仓库表、工具卡均在界内；表格无换行问题 |
| 3 | OK | 指令 chip、五引擎、代价模型、头条数字、三列批判卡完整；无截断 |
| 4 | OK | 4 KPI、Tier-0 表、复用因子图、Tier-1/2 卡完整；表格正常（见 Issues #4 断行） |
| 5 | OK（1 处 Low 排版） | 左表 7 行、左下说明、右图 2 张、ADP 注释全部在界内；表格“）”孤悬行首（Issues #1） |
| 6 | OK | 压缩器公式卡、7 派生 chip、论文主张表、D1/D2 结构卡、批判点评完整 |
| 7 | OK（1 处 Low 可读性） | 两张表 + Fig.8 六联图 + 扫描断言 + 结论卡完整；六联图坐标/图例文字偏小（Issues #6） |
| 8 | OK（1 处 Low 排版） | 图像表、a/b/c 三卡、PSNR/SSIM 柱图、操作数分箱图完整；“（”行尾与“；”行首（Issues #2）；顶图 14 个变体标签偏小但可辨 |
| 9 | OK | 6 行对比大表 + 5 张 Lessons 卡完整，无重叠/溢出 |
| 10 | OK（1 处 Low 排版） | 四点结论、局限卡、参考文献 6 条、致谢完整；“（”/“p=0.0003）”断行（Issues #3） |

总体：无文字溢出、无裁剪、无元素重叠；字体（Microsoft YaHei / Consolas）渲染正常；10 页页脚与 `NN / 10` 全部可见且位置一致。

## 4. build_ppt.py 可复现性与陈旧数字扫描

- 路径：`SLIDES_DIR = Path(__file__).resolve().parent`，`PPTX_PATH/PDF_PATH/RENDER_DIR/ASSETS_DIR` 均由其派生；无绝对路径、无对 `maestro_lite/` 或 `karimi_mult/` 的运行时读取（仅读 `slides/assets/` 6 张 PNG）。`slides/export_pdf.ps1` 使用 `$PSScriptRoot`。✓
- 独立复现试跑：将 `slides/build_ppt.py` + `slides/assets/` 复制到系统临时目录后运行 `python build_ppt.py --strict` → `EXIT=0`、`SAVED ... Review_team12.pptx (607636 bytes)`、`SLIDE_COUNT: 10`、`TEXT_BOXES_CHECKED: 337  TABLES_CHECKED: 8  IMAGES_CHECKED: 6`、`LAYOUT_ISSUES: 0`；生成 PPTX 的全部文本与仓库内 `slides/Review_team12.pptx` **逐字符串完全一致**（zip 时间戳导致的二进制哈希差异属正常）。✓
- `--export --strict` 已写入 `slides/README.md` 的“重新生成”代码块（`python slides\build_ppt.py --export --strict`），且 `argparse` 同时支持 `--strict` 与 `--export`；`--export` 会调用 `export_pdf.ps1`，随后校验 `PDF_PAGES == len(prs.slides)` 并按 150 dpi 写入 `render/slide_XX.png`。✓（本次未运行 `--export`，避免触发 PowerPoint COM 与改写产物）
- 陈旧数字扫描：`build_ppt.py` 中已无 `0.000% 误差/独立预测` 旧表述（仅保留“0% 偏差为构造性，非独立 MAESTRO 预测”这一更正后措辞）、无旧版 12 项/10.4M/19.91 等残留；slide 4/5/8 更新后的全部数字（36 项、15,552 MAC、白盒闭式、5.26%–60.0%、−30.6%、10.04M/14.26M、2.0×/0.028×、+100%/−91.7%、−13.0%/−12.1%、29.95/0.9686、24.19/0.9273、27.92/23.36、−9.6%/−25.0%、86.5%/99.7%、21.09 dB、−0.824/0.0003、−0.675、−0.248、−0.064、+0.586、66.95/94.45、280–354、9534、74.8–79.4、111.8）均存在于脚本且与当前结果一致。✓

## 5. Issues（全部为 Low / cosmetic；无 BLOCKER / MAJOR）

| # | 页 / 元素 | 原文（exact quote） | 严重级 | 问题 | 建议修复 |
|---|---|---|---|---|---|
| 1 | Slide 5 · `paper1_compare` 表“趋势吻合”行“本复现”单元格 | `C-P 17.4 vs 5.6–7.4（L2 占 0.69）；YX-P 3/5 层 bw_req 最高；adaptive 同向` | Low（排版） | 渲染时右括号“）”单独落在第 2 行行首（`…0.69` / `）；YX-P…`），孤标点 | 改为 `C-P 17.4（其余 5.6–7.4，L2 占 0.69）；YX-P 3/5 层 bw_req 最高；adaptive 同向` 或略微加宽该列/减字，重新导出 |
| 2 | Slide 8 · `finding_body_1` | `强于全局 MED/NED −0.675（p=0.0081）、ER −0.248（p=0.392）、MED_small_0_41 −0.064 与 MaxED +0.586；D1/D2 在 ≤41 的 MED 差 2.7×，PSNR 29.95 vs 24.19 dB。` | Low（排版） | 渲染时“（”悬在行尾、下一行以 `p=0.0081）` 开头，且“；”落在行首 | 调整文字（如去掉“；”改用“，且”或把括号改为“p = 0.0081”）或缩小字号 0.2–0.3pt 以重排断行 |
| 3 | Slide 10 · `take_body_3` | `核加权 MED 与 PSNR 的 Spearman −0.824（p=0.0003）最强，优于全局 MED −0.675、ER −0.248；偏置修正无免费午餐。` | Low（排版） | 渲染为 `−0.824（` / `p=0.0003）`，且“免费”被拆成“免/费”两行 | 缩短为 `Spearman −0.824（p=0.0003）` 前移或减小该卡字号，使括号与数字同处一行 |
| 4 | Slide 4 · `tier0_table` Fig.6 行；Slide 6 · `p2_comp_body` | Slide 4: `15,552 MAC；Fig. 6(d) 36 项全一致`；Slide 6: `3,3:2：低列 a1–a3（2^k）+ 高列 b1–b3（2^(k+1)）+ Cin；7 输入 / 128 模式，48/128 出错…` | Low（排版） | 渲染时分别断成 `全一/致`、`模/式`；可读但不够美观（`slides/README.md` 声称已修孤字/断行） | 微调列宽/文本框宽度或加 1–2 字换行点（如“36 项全部一致”“128 种模式”）后重新导出 |
| 5 | Slide 2 · `repo_table` docs 行 | `阅读报告、digest 与引用核查（research/）` | Low（表述清晰度） | `docs/` 实际存放 review_notes/related_work/references/reproduction_method/verification_plan；digest `maestro_digest.md`、`karimi_digest.md` 在 `research/`，当前措辞易误读为 digest 在 docs/ 内 | 改为 `阅读报告与引用核查（digest 见 research/）` |
| 6 | Slide 7 · `fig8_sweep` 六联图（5.45×2.91 in） | 图内子图标题/刻度（如 `Fig. 8 sweep: MED`、`number of precise components at Stage #1`） | Low（可读性，可选） | 6 个子图压缩在图内，150 dpi 渲染下标签偏小，大教室投影时辨认吃力（当前不溢出、不裁切） | 如需投影，可放大图或拆成 2 张图/增大源图字号；不改也可接受 |

## 6. 非阻塞观察（不算问题，供知悉）

- Slide 4 `Fig. 4：4 步与 Fig. 4(e) 一致`：`summary.json` 仅断言 `fig4e_time_step_0_1_match=true`（Fig. 4(e) 展示 t=0/1；t=2–3 为外层折叠 `x'=6..11`，对应 Fig. 4(c) 省略的 `TemporalMap(6,6) X'`，见 `fig4_summary.json.note`）。仓库根 `README.md` 与 `docs/reproduction_method.md` 也用同样简化表述，故与当前来源一致，仅提示更严格写法可加“t=0/1”。
- Slide 5 `反向 filter 0.028×` 取 `early_r50c1` 的 YR-P/KC-P（0.02778→0.028）；另一个 early 层 `early_vgg16_c1` 为 0.01176（0.012×）。两层结论同为“远非 15.17×”，不影响判定。
- Slide 8 `ER 升 86.5% / 99.7%`：D1 取 b=256（=median 且 grid best）；D2 取 b≈246–248（median 246、grid best 248；b=248 时 ER 99.728→99.7%，恰在 median b=246 时为 99.794→99.8%）。幻灯片用“附近”措辞且与 `karimi_mult/README.md` 第 246 行及根 `README.md` 第 183 行一致。
- `slides/README.md` 自述的自动检查数字（337 文本框/表格单元格、8 表、6 图、`LAYOUT_ISSUES: 0`、PDF 10 页 960×540 pt、PNG 2000×1125、Microsoft PowerPoint 2021）与本次独立复跑结果完全一致。
