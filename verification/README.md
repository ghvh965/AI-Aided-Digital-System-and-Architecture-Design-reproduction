> 以下为原项目各阶段的历史记录，文件名、哈希和版式检查仅对应当时的版本。当前个人提交文件请见根目录 SUBMISSION_MAP.txt。

# 验证记录说明（verification/）

本目录存放复现的验证与评审记录。验证计划、角色分工、判据与签核模板定义在 `docs/verification_plan.md`；本地工具证据位于 `maestro_lite/results/` 与 `karimi_mult/results/`。本文件只做索引与状态汇总，不替代评审单，也不预写任何评审结论。

## 1. 本目录文件

| 文件 | 内容 | 状态 |
|---|---|---|
| `README.md` | 本说明：验证记录索引、闸门清单与工具证据状态 | 已写入 |
| `maestro_review.md` | MAESTRO 复现的独立评审报告。评审员在独立上下文中只读审计，按 `docs/verification_plan.md` 的判据逐条给出发现（编号、严重级、判据编号、证据路径与命令输出、复现命令），文件头写明日期与被审目录 | 已落盘（日期 2026-12-16）：结论 PASS WITH FIXES，无 BLOCKER，2 项 MAJOR（Fig.6(d) 的 0 mismatch 依赖省略 1 个单元；lab2 周期模型是白盒闭式复算），6 项 MINOR；评审发现已修复（见 `maestro_lite/README.md` §6 修订记录）；报告保持为修复前版本的审计记录 |
| `karimi_review.md` | Karimi 复现的独立评审报告，格式与要求同上 | 已落盘（日期 2026-12-16）：结论 PASS WITH FIXES，无 BLOCKER，2 项 MAJOR（替代图中 cat 与 chelsea 字节相同；golden gate 搜索声明缺已提交代码/结果支撑），8 项 MINOR、5 项 NOTE；评审发现已修复（改用 6 张互异替代图重算，assignment_study.py 实算两交换邻域并同步文档，见 `karimi_mult/README.md`）；报告保持为修复前版本的审计记录 |

按 `docs/verification_plan.md` §3，验证流程中的其他记录约定文件名为 `G_*.md`（生成器自测摘要，注明“自测，不构成通过”）、`R1_*.md` / `R2_*.md`（首轮与复审评审单）、`SIGNOFF.md`（全新克隆上的签核汇总），同样写入本目录。本目录的文件清单与状态以实际落盘文件为准；对尚未落盘或尚未复核的报告，本文件不代写结论，也不把工具证据状态等同于评审通过。

## 2. 判据分组

`docs/verification_plan.md` §2 把客观判据分为三组，每条都要求给出可复核的文件路径或命令：

- MAESTRO：M1-M9，覆盖脚本从零运行、MAC 守恒、Fig.4 / Fig.5 / Fig.6 结构复现、五种 dataflow 趋势、lab2_2 RTL 九配置白盒闭式复算、单元测试、README 重放与数字可追溯。
- Karimi：K1-K9，覆盖压缩器与 Table 6 真值表、Table 4 黄金指标、RTL 穷举、扫描趋势、Genus 综合、图像锐化、偏置发现、README 重放与独立重跑。
- 交付物：D1-D7，覆盖 PPT 不超过 10 页、幻灯片数字溯源、全新克隆重放、引用链接、仓库卫生、行文与 git 历史。

判定规则：工具即裁判（Python 穷举黄金模型、xrun / VCS 仿真、Genus 综合、测试退出码、python-pptx 页数统计）；生成者自测不构成通过；评审单必须附证据与复现命令；BLOCKER 与 MAJOR 清零后才可签核。

## 3. 闸门清单与工具证据状态

下表的“工具输出状态”只表示对应输出文件已经落盘且内容显示通过或一致；是否通过独立评审与最终签核，以 `verification/maestro_review.md`、`verification/karimi_review.md` 及后续评审、签核记录为准。

### 3.1 MAESTRO（M1-M9）

| 编号 | 判据摘要 | 仓库内工具证据 | 工具输出状态 |
|---|---|---|---|
| M1 | 脚本从零运行成功，无网络与本地绝对路径依赖 | `maestro_lite/run_all.py`、`maestro_lite/results/summary.json`（`run_time_seconds.total` = 3.36 s） | 本地运行通过；全新克隆重放归入 M8 / D3 |
| M2 | MAC 守恒：总 MAC 与 dataflow 无关 | `summary.json` 中 `all_mac_invariants_ok = true`；`maestro_lite/tests/test_model.py` | 通过（25 组 layer × dataflow 全部成立） |
| M3 | Fig.4：72 MAC、4 个时间步、与 Fig.4(e) 一致 | `results/fig4_summary.json`（`macs_total = 72`、`time_steps = 4`、`fig4e_time_step_0_1_match = true`） | 通过 |
| M4 | Fig.5 A-F 复用分类与论文一致 | `results/fig5_reuse_table.csv`、`summary.json` 的 `fig5_cases` | 通过 |
| M5 | 数据流趋势与论文对齐（复用因子、NoC 带宽、自适应收益） | `results/trend_comparison.json`、`results/dataflow_eval.csv` | 部分对齐：多项趋势与论文不一致（滤波复用比值方向相反、晚层差 +100% / −91.7%、自适应 −13.0% / −12.1% 对 −37% / −10%），已在 README 对照表如实披露 |
| M6 | lab2_2 九配置的白盒闭式周期复算、误差指标与 ADP 可复算 | `results/lab2_validation.csv/.json`（`lab2_crosscheck` / `analytic_cycles` / `analytic_err_pct` / `whitebox_derived = true`） | 通过（白盒复算）：9/9 实测周期被闭式逐项解释（masked lanes/分组 + EMIT drain，构造性一致，非独立预测）；naive 峰值下界低估 −5.26%~−60.0%（平均 −30.6%）；ADP 最小 OVL 10.04M 对最快 TK9 14.26M |
| M7 | 单元测试全通过（退出码 0） | `summary.json` 的 `tests.passed = true`，输出末尾 `ALL TESTS PASSED` | 通过（14 项） |
| M8 | 评审员按 README 重放成功 | `verification/maestro_review.md`（已落盘，报告第 1 节记录临时目录重放与逐字节比对） | 已评审：重放通过；MAJOR / MINOR 的修复与复审闭环以报告正文与后续记录为准 |
| M9 | 无编造数字，数字可追溯到 `results/` 与生成命令 | 根 README、`docs/reproduction_method.md`、`maestro_lite/README.md` 与 `results/*.json` 对照 | 已评审：表格数字与 `results` 一致；报告另指出 Fig.6(d) 与 lab2 表述的 2 项 MAJOR，见报告正文 |

### 3.2 Karimi（K1-K9）

| 编号 | 判据摘要 | 仓库内工具证据 | 工具输出状态 |
|---|---|---|---|
| K1 | 3,3:2 压缩器：48/128、ED 仅 −2 / −4、MEDC 0.8125、NEDC 0.08125、全部低估 | `results/summary.json` 的 `golden_gate.compressor_table1`（`matches_paper_table1 = true`） | 通过（128 种输入穷举） |
| K2 | Table 6 八个派生压缩器 NEDC 全部复现 | `summary.json` 的 `golden_gate.compressor_table6`（`all_match = true`） | 通过（8/8） |
| K3 | Design #1 / #2 对齐 Table 4（MED 297.9 / 409.7，NED 4.58e-3 / 6.30e-3，ER 66.9% / 94.5%） | `summary.json` 的 `golden_gate.multiplier_table4`、`results/golden_gate_debug.json`、`research/karimi_golden_check.md` | 部分通过：ER 数值匹配（66.954% / 94.446%），但 ER 在分配间跨度约 5–6 pp，非强证据；MED 与 NED 不匹配（D1 +18.7%，D2 +4.6%）；已实现脚本的系统搜索（8192 掩码、1024 Cin 开关、60 随机分配、140 单交换、9534 唯一两交换）与独立复核均未找到同时匹配 D1+D2 的分配，原因与证据已保留 |
| K4 | RTL 穷举 65536 组输入与 Python 黄金逐位一致，Dadda 全量精确 | `results/rtl_sim/compare_xrun.json`（`all_pass = true`，15 个 RTL 设计 = 14 近似 + 精确 Dadda，0 mismatch）、`compare_vcs.json`（`all_pass = true`，3 设计）、`results/rtl_sim/logs/` | 通过（Xcelium 15/15，VCS 3/3；Dadda 精确失配 0，D1 失配 43879） |
| K5 | Fig.9 / Fig.11 趋势：PDAEP 最小在 4；截断时 MED 升、PDAP 降 | `results/sweeps.json`（`PDAEP_min_at_4_components = true`、`MED_step_at_5_components = true`、`MED_strictly_increasing = true`、`PDAP_strictly_decreasing = true`） | 趋势通过；MED 绝对水平偏高 5-19%，本流程 PDAEP 最小在 k=7（已披露） |
| K6 | Genus 综合结果落盘并给出相对 Dadda 比例，注明电压与活动度差异 | `results/synth_summary.csv/.json`、`results/synth/run_*/`、`results/synth/synth_all.log` | 已落盘（16 个模块）；排序与延迟比例一致，绝对值不可比 |
| K7 | 图像锐化 PSNR/SSIM 与 256×256 ED 热图齐全，替代图像显著标注 | `results/image_metrics.csv/.json`、`results/plots/fig_heatmap_ED_D1_D2.png`、`results/images/` | 已落盘（6 张两两互异的替代图，已标注）；D1 29.95 dB / 0.9686，D2 24.19 dB / 0.9273 |
| K8 | 偏置发现：穷举 65536 对的有符号误差分布，证实单边低估及其与 ER 的关系 | `results/bias_analysis.json`、`results/error_pattern_analysis.json` | 通过（14 个近似变体 + 精确 Dadda 参照：全部 14 个近似变体 100% 低估；核加权 MED Spearman −0.824，n=14） |
| K9 | README 重放通过，评审员独立重跑结果一致 | `verification/karimi_review.md`（已落盘，报告第 1 节记录临时副本 + `papers/` PDF 下 `run_all.py` 约 37 s 与逐字节比对） | 已评审：重放通过；修复与复审闭环以报告正文与后续记录为准 |

### 3.3 交付物（D1-D7）

| 编号 | 判据摘要 | 仓库内证据 | 状态 |
|---|---|---|---|
| D1 | 评审 PPT 不超过 10 页 | `slides/Review_team12.pptx`（PDF 版 `slides/Review_team12.pdf`、`slides/render/slide_01..10.png`）；`build_ppt_swiss.py --export --strict` 计页日志（主版本为 Swiss 风，旧卡片风留档 `slides/classic_card/`） | 已落盘并同步最终结果：`SLIDE_COUNT: 10`、`LAYOUT_ISSUES: 0`、PDF 10 页、渲染 10 张；待复审 |
| D2 | 幻灯片每个数字均出现在仓库 `results/` 且一致 | 数字与 `maestro_lite/results/summary.json`、`karimi_mult/results/summary.json` 对照表 | 已按最终结果同步（见 `slides/README.md`、`slides/build_ppt_swiss.py` 与 `verification/final_ppt_swiss_audit.md`） |
| D3 | 全新克隆按 README 命令逐条重放成功 | 重放日志、签核记录 | 待签核 |
| D4 | 引用与链接有效（MAESTRO DOI 10.1145/3352460.3358252、Karimi DOI 10.1002/cta.3613、arXiv 编号） | `docs/references.md`（2026-12-16 经 Crossref、arXiv、curl 核查） | 已完成核查 |
| D5 | 仓库卫生：无本机绝对路径、无密钥、不重新分发论文 PDF / 文本、不提交 `__pycache__` 与 EDA 临时文件 | `.gitignore`（排除 `papers/*.pdf`、`papers/*.txt`、`__pycache__/`、`*.pyc`、`xcelium.d/`、`*.history` 等） | 规则已配置；提交前扫描待签核 |
| D6 | 中文行文无模板化 / AI 腔，术语前后一致 | 根 README、`docs/` 下文档、子目录 README | 待 prose 评审 |
| D7 | git 历史干净：提交信息可读、检查点齐全、无大二进制 | git 历史 | 待签核 |

## 4. 工具证据与脚本索引

MAESTRO：

- `maestro_lite/run_all.py`：一键重生成 examples、单元测试与 `results/summary.json`（约 3-4 秒）。
- `maestro_lite/tests/test_model.py`：14 项单元测试，纯 Python 运行器，`ALL TESTS PASSED` 表示退出码 0。
- `maestro_lite/results/`：`fig4_summary.json`、`fig5_reuse_table.csv`、`fig6_summary.json`（`fig6d_num_checks = 36`、`fig6d_mismatches = {}`、`fig6d_note`）、`dataflow_eval.csv/.json`、`trend_comparison.json`、`adaptive_summary.csv`、`lab2_validation.csv/.json`（`analytic_cycles`、`whitebox_derived = true`）、`summary.json`（`lab2_crosscheck` / `lab2_crosscheck_rows`）与 5 张 PNG 图。

Karimi：

- `karimi_mult/results/README.md`：证据索引（黄金门、RTL 仿真、综合、指标、图像、新发现、PDF 解码）。
- `karimi_mult/results/rtl_sim/`：`compare_xrun.json`、`compare_vcs.json`、`golden/`、`dumps/`、`dumps_vcs/`、`logs/`、`manifest.json`；驱动脚本 `karimi_mult/tb/run_sim.sh`，比较脚本 `karimi_mult/scripts/compare_golden.py`。
- `karimi_mult/results/synth/` 与 `results/synth_summary.csv/.json`：16 个模块的 `area.rpt`、`timing.rpt`、`power.rpt`、`gates.rpt`、`qor.rpt`、`check_design.rpt` 与 `synth_all.log`；脚本 `scripts/run_synth_all.sh`、`scripts/synth_genus.tcl`、`scripts/parse_synth.py`。
- `karimi_mult/results/golden_gate_debug.json` 与 `research/karimi_golden_check.md`：Table 4 MED/ER 不匹配的调试证据与独立复算记录（生成脚本 `scripts/assignment_study.py`）。
- `karimi_mult/results/summary.json`：评审用总清单（黄金数值、sweeps 检查、综合比例、图像 PSNR/SSIM、新发现、假设与局限）。

## 5. 说明

- 工具输出状态只说明对应证据文件已落盘并显示通过或一致；它不等于独立评审通过。独立评审结论、修复闭环与签核结果以 `verification/maestro_review.md`、`verification/karimi_review.md` 及后续评审、签核记录为准。
- 已落盘的两份独立评审均给出 PASS WITH FIXES（`maestro_review.md`：无 BLOCKER，2 项 MAJOR、6 项 MINOR；`karimi_review.md`：无 BLOCKER，2 项 MAJOR、8 项 MINOR、5 项 NOTE），评审发现的问题已在子目录修复并同步到根 README、`docs/reproduction_method.md`、本文件与 PPT：MAESTRO 的 Fig.6(d) 已补 PE0–PE5 × t=0/1 共 36 项 Input/Weight/Output 核对（全部匹配论文印刷表，含 Cluster 1 t=1 Output X'=2；该格与 loop nest `x'=x−s`→1 的论文内部不一致记录在 `fig6d_note`），lab2_2 周期模型改为由 lab2_2 RTL FSM 语义导出的白盒闭式复算（`analytic_cycles`、`whitebox_derived = true`，0% 偏差为构造性，非独立预测）；Karimi 改用 6 张两两互异替代图（astronaut, coffee, chelsea, rocket, stereo_motorcycle, hubble_deep_field）重算图像/偏置/相关性（D1 29.95 dB / 0.9686，D2 24.19 dB / 0.9273；n=14 个近似变体，核加权 MED Spearman −0.824），并以 `assignment_study.py` 实算的两交换邻域（9534 个唯一两交换分配）与独立复核 `research/karimi_golden_check.md` 替换无证据的搜索说法。根 README 与本文档已按修复后的子目录结果更新，未改动 `maestro_lite/`、`karimi_mult/` 的代码与结果文件。
- 已知未完全达标的闸门（K3 的 MED/NED、M5 的部分趋势、K5 的绝对水平与 PDAEP 选点）属于复现结果本身，已在根 README 对照表、`docs/reproduction_method.md` 与两个子目录 README 中如实列出并说明原因，未做修饰。
- 两份评审报告是修复前版本的审计记录，保持原样未改动；修复内容与最终数字以两个子目录 README 的修订记录、`results/` 结果文件与根 README 为准。

## 复核与最终签核记录（追加）

- `maestro_review.md`、`karimi_review.md`：独立评审（生成者不自审），分别给出 PASS WITH FIXES 与具体问题；对应修复见 `maestro_lite/README.md` 修订记录与 `karimi_mult/README.md`。
- `final_fix_verify.md`：逐项核对两份评审报告的 MAJOR/MINOR 是否已修复（全部 FIXED）。
- `final_repo_audit.md`：在不含 `papers/` 的干净副本上按根 README 重放本地复现，核对数字、结构、引用与仓储卫生。
- `final_ppt_audit.md`：核对 PPT 页数（10 页）、渲染一致性、数字与来源一致性和版式检查。
