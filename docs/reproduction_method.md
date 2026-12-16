# 复现方法（reproduction_method）

本文档记录 AI 辅助复现的工作方法：从论文到可验证结果的工作流、运行环境、论文给定内容与自设假设的边界、验证闸门的定义方式、证据位置，以及关键发现与局限。文中数字与 `maestro_lite/results/summary.json`、`karimi_mult/results/summary.json` 以及两个子目录 README 保持同步。

## 1. 范围与目标

- MAESTRO（MICRO 2019）：在 `maestro_lite/` 从零重写简化 Python 模型，只依据论文正文与 `research/maestro_digest.md`，未使用官方源码。目标是可单元测试地复现结构性结论（Fig.4 / Fig.5 / Fig.6、Table 1/2、Table 3 五种 dataflow 的趋势），并对 lab2_2 RTL 9 组配置做白盒闭式周期复算与面积感知 ADP/Pareto 复算（非独立预测，见 §7）。
- Karimi 等（IJCTA 2023）：在 `karimi_mult/` 从零实现压缩器族、Design #1 / Design #2 及 12 个扫描变体（共 15 个 RTL 设计 = 14 个近似变体 + 精确 Dadda 基线）的位级模型、Verilog RTL、穷举仿真与 Genus 综合，并补充图像锐化、偏置与误差图样分析。
- 约束：不修改课程 lab 目录下的文件；论文 PDF 只作本机工作副本，不随仓库分发；未给出的公式与常数一律标注为假设。

## 2. 流程

| 步骤 | 内容 | 产出 / 证据 |
|---|---|---|
| 1. 读论文 | 阅读 arXiv 工作副本与文本抽取；对图表用 PyMuPDF 渲染页面核对，Karimi 的 Fig.8 / Fig.10 网表由 PDF 矢量图元（圆点、方框多边形、进位箭头）逐点解码 | `research/maestro_digest.md`、`research/karimi_digest.md`、`karimi_mult/results/fig_vector_decode.json`、`fig_structures.json`、`results/pdf_pages/` |
| 2. 事实核查与独立复算 | 逐条对照原文核对将引用的数字；由独立 agent 用临时脚本重算压缩器真值表、图结构、Design #1 / #2 的 65536 对指标与 PP 分配敏感性 | `research/digest_check.md`、`research/karimi_golden_check.md` |
| 3. 规格与假设 | 把论文空白处（未定义的函数、能量常数、层形状、PP 分配、Cin 接法、综合约束、图像流水线）写成显式假设；Karimi 以 Table 1 / Table 6 / Table 4 为 golden gate，MAESTRO 以 Fig.4（72 MAC、4 步）、Fig.5、Fig.6（15552 MAC）为结构闸门 | 各子 README 的假设章节、代码中的 `ASSUMED` 注释、`maestro_lite/README.md` §2 |
| 4. 实现 | MAESTRO：`directives.py`（指令解析与 dataflow 定义）、`model.py`（枚举映射引擎与解析求值器）、`energy.py`、`lab2.py`；Karimi：`model/`（位并行黄金模型、指标、扫描、图像、偏置）、`rtl/`、`scripts/`、`tb/` | `maestro_lite/`、`karimi_mult/` |
| 5. 工具裁判 | Python 穷举黄金（压缩器 128 种输入、乘法器 65536 输入对）、Xcelium / VCS 穷举 RTL 仿真、Genus 综合、单元测试退出码、PDF 矢量解码；工具输出全部落盘到 `results/` | `maestro_lite/results/summary.json`、`karimi_mult/results/summary.json`、`karimi_mult/results/rtl_sim/`、`karimi_mult/results/synth/` |
| 6. 独立评审与修复 | 评审员在独立上下文按 `docs/verification_plan.md` 的判据逐条给证据与严重级，评审单写入 `verification/`；修复只处理 BLOCKER / MAJOR，复审闭环后签核 | `verification/maestro_review.md`、`verification/karimi_review.md`、`verification/README.md`（落盘情况以该目录为准） |
| 7. 检查点 | git 提交作为波次检查点；评审单引用被审提交短哈希 | git 历史 |

流程中坚持两条规则：生成者自测只作为证据，不构成通过；论文报告的数字与复现算出的数字分开表述，与 golden 对上才写“复现”，否则写成“在假设 X 下得到 Y”并给出偏差。

### 2.1 过程中的几个关键处理

- 论文与 digest 冲突时以论文原文为准。`research/digest_check.md` 记录了核查结果：`maestro_digest.md` 在 Fig.6(d) 输出表有一处转录错误（PE3-PE5 在 Time step 1 的 X' 应为 2），`karimi_digest.md` §4.4 “PP 分配到哪个盒子不影响指标”的论断被穷举否定（D1 MED 可随分配变化约 280-354）；digest 只作阅读索引，实现与文档以论文图、表和复算结果为准。
- 读图与网表还原：Karimi 的 Design #1 与 Design #2 只以点图给出，仅看正文无法还原。处理方式是用 PDF 矢量图元解码圆点、方框多边形、进位箭头与颜色，固定每个盒子的输入数、Cin 来源与输出去向，再用“只低估”性质与 ER 量级辅助排除歧义（ER 在不同 PP 分配间跨度约 5–6 pp，只作辅助判据；例如 Design #2 的 I3' 无进位箭头进入，Cin 接 0）。
- 缺失公式的处理：MAESTRO 的 `Get*` 函数没有闭式，先按论文文字定义实现最小语义，再用 Fig.4（72 MAC、4 步）、Fig.5 A-F、Fig.6（15552 MAC、Fig.6(d) 36 项全表核对）这些结构闸门固定语义；Table 3 的趋势与论文逐条对照，不一致处保留在 `trend_comparison.json` 与对照表中并分析原因。
- 黄金门调试不调参凑数：Table 4 的 MED 不匹配时，枚举 Cin 级联开关、逐列方向掩码、部分积交换与随机分配；已实现脚本（1024 种 Cin 级联开关、8192 种方向掩码、60 组随机分配、第 2 级级联开关、140 个单交换与完整两交换邻域共 9534 个唯一两交换分配）与独立复核 `research/karimi_golden_check.md` 均未找到同时匹配论文 D1 MED=297.9 与 ER=66.9 的分配（60 组随机分配下 D2−D1 差 74.8–79.4，论文 111.8 超出该范围；独立复核仅找到使 D2 单独匹配 Table 4 的非常规接线，D1+D2 联合表值在已探索的所有族中不可达），证据写入 `golden_gate_debug.json` 与 `research/karimi_golden_check.md` 两份可审计文件。
- 评审分工：numeric、structural、tool-replay、ppt、readme、prose 评审员各自在独立上下文只读审计，按 `docs/verification_plan.md` 的判据编号给出证据与严重级；生成者、修复者与评审员不共用上下文。

## 3. 环境

本地（Windows）：

- Python 3.14.4；numpy 2.4.6、scipy 1.18.0、matplotlib 3.10.9、Pillow 12.2.0、scikit-image 0.26.0、PyMuPDF（读取 PDF 矢量图）。MAESTRO 复现要求 Python 3.10+、numpy、matplotlib。
- 本地复现不需要联网，脚本不使用未固定种子的随机过程；`maestro_lite/run_all.py` 实测约 3.4 秒，`karimi_mult/run_all.py` 约 30 秒（实测 28–37 s）。

XLAB 节点（仅 Karimi 的 RTL 仿真与综合需要）：

- 登录：`ssh -p 11136 s2400012891@10.129.70.17`，每条 EDA 命令前先执行 `source /etc/profile.d/eda.sh`。
- 工具：Cadence Xcelium 21.09（`xrun`）、Synopsys VCS Q-2020.03-SP2-7（`vcs`）、Cadence Genus 19.17（`genus`）。
- 工艺库：GPDK045 typical corner，1.2 V，25 °C，文件 `~/ai-design-2026/lab2/lab2_2/build/dse/lib/aiarch_lab2_2.lib`（由 GPDK045 `typical.lib` 派生，477 cells）。
- 节点工作目录：`~/karimi_repro`（`sim_work` 用于 RTL 仿真，`synth` 用于综合）；未改动 `~/ai-design-2026/lab2/lab2_2` 下的任何 lab 文件。
- MAESTRO 的 lab2_2 九组配置是远端 EDA 运行结果的归档快照（`maestro_lite/data/lab2_2_configs.csv`），本仓库只做数据快照、白盒闭式复算与 ADP 复算，不重跑 lab2_2 的 RTL 与综合。

## 4. 论文给定内容与自设假设

### 4.1 MAESTRO

| 内容 | 来源 |
|---|---|
| `SpatialMap` / `TemporalMap` / `Cluster` 指令原语、指令顺序语义、Table 1 复用分类、Table 2 硬件实现、Fig.4 / Fig.5 / Fig.6 示例、Table 3 五种 dataflow 的指令列表 | 论文正文与图表 |
| 评估硬件配置：256 PEs、32 GBps NoC、16-bit 数据 | 论文 Fig.10 配置 |
| 窗口 / 步长定义、循环嵌套序、时间步为混合进制里程表迭代、单层 `Cluster` 折叠 | 假设（论文仅给语义描述，无形式化算法） |
| 不做省略指令推断；未提及维度按整维一次映射 | 假设（论文称“自动推断”但未给规则） |
| `GetNumPSums`、`GetNumOutputs`、`GetNumCaseOccurrences`、`GetDelay`、`GetComputeDelay` 的闭式；里程表相邻步缓存模型与进位深度分解；输出写回与空间归约开关；运行时用 `max(ingress, egress, compute)`、首步三者相加 | 假设（论文只给函数名与伪代码框架） |
| 能量常数 `E_mac=1.0, E_l1_rd=1.0, E_l1_wr=1.2, E_l2_rd=6.0, E_l2_wr=6.0`；1 GHz、每 PE 每拍 1 MAC、NoC 延迟 10 cycles | 假设（论文无任何数值能量常数） |
| 5 个 layer 形状：`early_r50c1`、`early_vgg16_c1`、`late_vgg16_c11`、`pointwise_1x1`、`depthwise_3x3` | 假设（论文未列被评测 DNN 的逐层形状） |
| Fig.11 / Fig.12 对照用的论文数值 | 读图值，标注在脚本常量与 JSON 中 |

### 4.2 Karimi 等

| 内容 | 来源 |
|---|---|
| Fig.2(b) 压缩器结构（2 FA + 1 HA + OR3）与方程；Table 1 真值表；Table 6 八个派生压缩器 NEDC；Table 3 / Table 4 综合与精度数值；Fig.8(d) 与 Fig.10(f) 的盒子、点阵与进位箭头结构；Eqs. (12)-(14) 图像锐化公式与 5×5 核（和 273） | 论文图与表，Fig.8 / Fig.10 结构经 PDF 矢量图元解码核对 |
| 三角图上的点与物理部分积 `A_i·B_j` 的对应关系：采用行序分配（三角行 r → 列内规范 PP，i 升序） | 假设（论文未规定；实测 MED 对分配敏感） |
| Design #2 中 I3' 与 S4' 的 Cin 接 0 | 假设（Fig.10(f) 无进位箭头进入；接 FA@7.Carry 会产生过估计） |
| 精确 4:2 压缩器约定：Cout 与 Carry 同权 2^(k+1)，Cout 为四个 PP 输入的三取二多数且与 Cin 无关，4:2@c 的 Cout 接 4:2@(c+1) 的 Cin | 假设（论文只说“精确”，未给布尔式） |
| 扫描子图 8(a,b,c,e,f,g)、10(a-d,e,g) 的盒子类型、行区间、Cin 来源与保留 PP | PDF 矢量解码（`fig_vector_decode.json`、`fig_structures.json`） |
| Dadda 基线：标准 8→6→4→3→2 高度 Dadda 树 + 16-bit 行波加法器；未实现 [40] 的 6:2 精确基线 | 假设（论文未给结构） |
| 综合流程：GPDK045 typical 1.2 V；虚拟时钟 10 ns、I/O delay 0、输入转换 0.1 ns、输出负载 0.01 pF；Genus `syn_generic/syn_map/syn_opt` medium effort；功耗取 Genus 无向量默认活动度 | 替代流程（论文为 Synopsys DC、45 nm、1 V，未给频率、翻转率、wireload 与库名） |
| 图像流水线：edge 复制边界 2 像素、逐通道 8-bit、`B=clip(round_half_up(N/273),0,255)`、`S=clip(round_half_up(I+1.5(I-B)),0,255)`、PSNR/SSIM 用 skimage（`channel_axis=2, data_range=255`，默认 `win_size=7`）；6 张两两互异的 scikit-image 彩色图（astronaut, coffee, chelsea, rocket, stereo_motorcycle 左视图, hubble_deep_field）缩放到 384×284 | 假设与替代图像（论文未给量化细节，LIS 数据库离线不可得） |
| 指标口径：ER 为 ED≠0 的输入对比例，NED = MED/65025；PDP/PDAP/PDAEP 按论文式 (9)-(11) 及论文标度复算（`PDAP_paper = PDP_fJ × Area / 1000`） | 论文定义（论文未给 ER 公式，由数值反推） |

## 5. 验证闸门的定义方式

闸门来自 `docs/verification_plan.md` §2，分三组，共 25 条：MAESTRO 的 M1-M9、Karimi 的 K1-K9、交付物的 D1-D7。每条闸门都绑定可复核的工具输出或文件，口头声明不计入证据。

| 闸门 | 判据要点 | 工具与证据 |
|---|---|---|
| M1, M8 | 脚本从零运行、无网络与本地绝对路径依赖；评审员按 README 重放 | `maestro_lite/run_all.py`、`results/summary.json`、评审单 |
| M2, M3, M4 | MAC 守恒；Fig.4 为 72 MAC / 4 步且与 Fig.4(e) 一致；Fig.5 A-F 复用分类 | `tests/test_model.py`、`results/fig4*`、`results/fig5*` |
| M5 | 五种 dataflow 的趋势与论文对齐（复用因子、NoC 带宽、自适应收益） | `results/dataflow_eval.csv/.json`、`trend_comparison.json` |
| M6 | lab2_2 九配置的白盒闭式周期复算、误差指标与 ADP 可复算 | `results/lab2_validation.csv/.json`（`analytic_cycles`、`whitebox_derived = true`） |
| M7, M9 | 单元测试退出码 0；数字可追溯到 `results/` 文件与生成命令 | 测试输出、README 与 JSON 对照 |
| K1, K2 | 3,3:2 压缩器 48/128、NEDC 0.08125、全部低估；Table 6 八个派生压缩器 NEDC | `model/compressor_model.py`、`results/summary.json` |
| K3 | Table 4 的 MED / NED / ER 对齐（297.9 / 409.7、4.58e-3 / 6.30e-3、66.9% / 94.5%） | `results/summary.json`、`golden_gate_debug.json` |
| K4 | RTL 对 65536 组输入与 Python 黄金逐位一致，Dadda 全量精确 | `tb/run_sim.sh`、`results/rtl_sim/compare_xrun.json`、`compare_vcs.json` |
| K5 | Fig.9 / Fig.11 趋势：PDAEP 最小在 4 个精确部件；截断列增加时 MED 上升、PDAP 下降 | `results/sweeps.json`、`sweeps_fig8.csv`、`sweeps_fig10.csv` |
| K6 | Genus 综合 Dadda / D1 / D2 与变体结果落盘，给出相对 Dadda 比例并注明电压与活动度差异 | `results/synth_summary.csv/.json`、`results/synth/run_*/` |
| K7, K8 | 图像锐化 PSNR/SSIM 与 256×256 ED 热图，替代图像显著标注；偏置与单边低估的穷举统计 | `results/image_metrics.*`、`bias_analysis.json`、`error_pattern_analysis.json` |
| K9 | README 重放通过，评审员独立重跑结果一致 | 评审单 |
| D1-D7 | PPT 页数 ≤10、幻灯片数字溯源、全新克隆重放、引用链接有效、仓库卫生、行文、git 历史 | python-pptx 计页、数字对照、重放日志、`docs/references.md`、扫描脚本、prose 评审、git 历史 |

判定规则：工具即裁判，Python 穷举、xrun / VCS、Genus、测试退出码、PPT 页数统计均为客观判据；评审员解释工具输出，不以人工判断替代运行；生成者不自审；发现按 BLOCKER / MAJOR / MINOR 分级，闭环需附新提交哈希与复跑输出。

严重级定义（引自 `docs/verification_plan.md`）：BLOCKER 为判据数值错误、工具未通过或数字无出处；MAJOR 为证据缺失、命令不可重放或趋势结论无数据支撑；MINOR 为表述与排版。修复引入新改动时，相关判据整项重审，不做局部豁免。

签核表覆盖 8 项：MAESTRO 数值与结构（M1-M7）、MAESTRO 工具重放（M6、M8）、Karimi 模型与黄金指标（K1-K3、K8）、Karimi RTL 与综合（K4-K6）、Karimi 应用与曲线（K5、K7）、PPT 页数与数字溯源（D1、D2）、README 全新克隆重放（D3、K9）、引用与仓库卫生与行文（D4-D7）。

## 6. 证据位置

| 内容 | 路径 |
|---|---|
| MAESTRO 结果总清单 | `maestro_lite/results/summary.json` |
| MAESTRO 结构复现 | `maestro_lite/results/fig4_summary.json`、`fig5_reuse_table.csv`、`fig6_summary.json`、`fig*_mapping.csv` |
| MAESTRO 数据流评估 | `maestro_lite/results/dataflow_eval.csv/.json`、`trend_comparison.json`、`adaptive_summary.csv` |
| MAESTRO lab2_2 白盒闭式复算 | `maestro_lite/results/lab2_validation.csv/.json`、`fig_lab2_pred_vs_measured.png`、`fig_lab2_pareto.png` |
| Karimi 结果总清单与证据索引 | `karimi_mult/results/summary.json`、`karimi_mult/results/README.md` |
| Karimi 黄金门与调试 | `karimi_mult/results/golden_gate_debug.json`、`research/karimi_golden_check.md` |
| Karimi RTL 仿真 | `karimi_mult/results/rtl_sim/compare_xrun.json`、`compare_vcs.json`、`golden/`、`dumps/`、`dumps_vcs/`、`logs/`、`manifest.json` |
| Karimi 综合 | `karimi_mult/results/synth_summary.csv/.json`、`karimi_mult/results/synth/run_*/`、`synth/synth_all.log` |
| Karimi 扫描、图像、偏置 | `karimi_mult/results/sweeps*.csv/json`、`image_metrics.csv/.json`、`bias_analysis.json`、`error_pattern_analysis.json` |
| 图与热图 | `maestro_lite/results/*.png`、`karimi_mult/results/plots/*.png`、`karimi_mult/results/images/*.png` |
| 论文资料与核查 | `docs/references.md`、`docs/related_work.md`、`research/` |

## 7. 关键发现与局限

MAESTRO：

- Tier-0 结构复现：Fig.4 为 4 个时间步、72 MAC，Fig.4(e) 一致；Fig.5 A-F 分类一致且每例 72 MAC；Fig.6 为 15552 MAC，Fig.6(d) 的 PE0–PE5 × t=0/1 Input/Weight/Output 共 36 项核对全部与论文印刷表一致（含 Cluster 1 t=1 Output X'=2）；该印刷格与 Fig.6(a) loop nest `x'=x−s`（→X'=1）的论文内部不一致已记录在 `fig6_summary.json` 的 `fig6d_note`；Table 3 的 25 组 layer × dataflow 全部满足 MAC 不变量。
- lab2_2 九配置白盒闭式复算：周期模型由 lab2_2 RTL FSM 语义导出（`summary.json` 键 `lab2_crosscheck` / `lab2_crosscheck_rows`，`analytic_cycles` / `analytic_err_pct`，`whitebox_derived: true`），逐项解释 9/9 实测周期（masked lanes / 分组 occupancy + EMIT drain），0% 偏差是构造性的，不是独立的 MAESTRO-directive 预测；真正的定量结果是 naive 峰值下界低估实测周期 5.26%–60.0%（平均 −30.6%，并行度越高越离谱）；面积 × 周期（ADP）复算最小为 `P_OC3_TK2_OVL`（10.04M，303 拍、33,151 µm²、slack 0.023 ns），快于它的 `P_OC3_TK9` 为 150 拍、95,090 µm²、ADP 14.26M、slack 0.000 ns，Pareto 前沿 8 个配置，与 lab2_2 归档分析复算一致。
- 数据流趋势只部分对齐：早层滤波复用的 YR-P / KC-P 比值方向与论文相反（0.028 对 15.17），晚层 YR-P 与 KC-P 的复用差 100% / −91.7%（论文 <11%），KC-P 的带宽需求不高于 C-P；自适应收益方向一致但幅度不同（运行时 −13.0% 对论文 37%，能量 −12.1% 对 10%）。原因在于论文缺少函数闭式、tile 取值与跨簇多播处理方式。
- 未实现：Fig.8 的逐 case 交叉乘积枚举、多层 cluster 递归、buffer 驱逐、DRAM、稀疏与非卷积算子；Fig.10-13 绝对值、Table 5、DSE 与 NVDLA 数字不做精确复现声明。

Karimi 等：

- 压缩器与 Table 6 完全一致（48/128、13/16、13/160；8 个派生 NEDC 全中）。
- Table 4 的 ER 数值匹配（66.954% 对 66.9%，94.446% 对 94.5%），但 ER 在不同 PP 分配间跨度约 5–6 pp，不作为分配正确性的强证据；MED / NED 偏高（D1 353.70 对 297.9，+18.7%；D2 428.53 对 409.7，+4.6%）。已实现脚本的系统搜索（1024 种 Cin 级联开关、8192 种方向掩码、60 组随机分配、第 2 级级联开关、140 个单交换与完整两交换邻域共 9534 个唯一两交换分配）与独立复核 `research/karimi_golden_check.md` 均未找到同时匹配 D1 MED 与 ER 的分配；60 组随机分配下 D2−D1 差 74.8–79.4，论文 111.8 超出该范围（独立复核仅找到 D2 单独匹配的非常规接线，D1+D2 联合表值在已探索的所有族中不可达），因此按图重建数值如实保留。
- RTL 穷举：15 个 RTL 设计（14 个近似变体 + 精确 Dadda 基线）在 Xcelium 上各 65536 向量逐位一致，VCS 对 Dadda / D1 / D2 同样通过；Dadda 精确失配 0，D1 失配 43879，D2 失配 61896。
- Genus 综合：相对 Dadda，D1 延迟 −30.5% / 面积 −11.4% / 功耗 −5.8%，D2 延迟 −34.5% / 面积 −45.1% / 功耗 −40.2%（论文为 D1 −32.5% / −24.4% / −35.8%，D2 −36.5% / −52.7% / −60.6%）；排序一致，延迟比例接近，面积与功耗降幅较小，绝对值因库、电压与活动度不同不可直接比较。
- 扫描趋势：PDAEP 最小值在 4 个精确部件（Design #1）；第 5 个部件 MED 突增 +41.6%（353.7→500.9）且延迟 1.121→0.914 ns；截断时 MED 严格单调升、PDAP 严格单调降；本流程 PDAEP 最小值移到 k=7，MED 绝对水平偏高 5-19%，D2/D1 的 MED 比为 1.21（论文 1.375）。
- 图像锐化（6 张两两互异替代图：astronaut, coffee, chelsea, rocket, stereo_motorcycle, hubble_deep_field）：D1 29.95 dB / 0.9686（去掉 hubble 后 5 图均值 27.92 dB），D2 24.19 dB / 0.9273（去掉 hubble 后 23.36 dB）；论文 Table 5 为 D1 28.29 dB / 0.9469、D2 22.47 dB / 0.8929；排序与量级一致，绝对值不可直接比较。
- 新发现：全部 14 个近似变体（+ 精确 Dadda 参照，不参与统计）100% 单边低估；常值偏置修正使 MED 降 9.6%（D1）/ 25.0%（D2）但 ER 升高且图像无净收益（D1 b=256 不做 DC 补偿时 PSNR 29.95→21.09 dB、SSIM 0.969→0.724，补偿后与未修正相同）；14 个近似变体上核加权 MED 与平均 PSNR 的 Spearman 相关最强，为 −0.824（p=0.0003），强于全局 MED/NED（−0.675，p=0.0081）、ER（−0.248，p=0.392）、MED_small_0_41（−0.064）与 MaxED（+0.586）；PP 分配敏感性解释了 MED 不匹配。
- 未实现：论文引用的 [13]-[21] 对比乘法器与图像结果、[40] 的 6:2 精确基线；综合条件缺失导致的 PPA 绝对值不可复算。

## 8. 可重复性检查

- 本地脚本确定性运行（随机过程固定种子）、无网络访问。`maestro_lite/run_all.py` 实测总耗时 3.36 秒（`fig4_fig5` 0.09 s、`dataflow_eval` 2.31 s、`lab2_validation` 0.91 s、`tests` 0.11 s，见 `maestro_lite/results/summary.json` 的 `run_time_seconds`），单元测试输出 `ALL TESTS PASSED`。
- `karimi_mult/run_all.py` 约 30 秒（实测 28–37 s），10 个步骤的 stdout/stderr 写入 `karimi_mult/results/logs/*.log`；第 0 步 `scripts/extract_figures.py` 在 `papers/karimi_approx_mult_arxiv2107.11881.pdf` 存在时用 PyMuPDF 重新解码论文矢量图。该 PDF 是工作副本，不随仓库分发；本机没有该 PDF 时，`run_all.py` 检测到仓库内已保存的 `results/fig_vector_decode.json` 与 `fig_structures.json` 后自动跳过第 0 步（打印 `[SKIP ...]`），其余步骤照常运行；只有解码结果也不存在时才会尝试调用 `extract_figures.py`。
- 节点相关的 RTL 仿真与综合证据已从 `~/karimi_repro` 拷回 `karimi_mult/results/rtl_sim/` 与 `results/synth/`；本地 `scripts/parse_synth.py` 以已拷回的综合报告为输入生成 `synth_summary.csv/.json`，本地重生成不会重新调用 EDA 工具。
- 结果文件清单：`maestro_lite/results/summary.json` 的 `result_files` 与 `karimi_mult/results/summary.json` 的 `evidence_files`；Karimi 各证据的说明见 `karimi_mult/results/README.md`。

## 9. 声明

- 论文 PDF 与文本抽取不随仓库分发，见 `docs/references.md`；引用页码对应 arXiv 版本（MAESTRO 15 页，Karimi 21 页），与出版社分页不同。
- 代码、文档与 PPT 在 AI 工具辅助下生成，生成内容需经独立评审与工具闸门检查；与论文不一致的结果均保留在结果文件与对照表中，未做修饰。
- 独立评审报告的结论以 `verification/maestro_review.md`、`verification/karimi_review.md` 为准，两份报告均于 2026-12-16 落盘，结论均为 PASS WITH FIXES（MAESTRO：无 BLOCKER，2 项 MAJOR、6 项 MINOR；Karimi：无 BLOCKER，2 项 MAJOR、8 项 MINOR、5 项 NOTE），并保持为修复前版本的审计记录。评审发现的问题已修复并同步：Fig.6(d) 补齐 PE0–PE5 × t=0/1 共 36 项核对并按印刷表映射（loop nest 差异记录在 `fig6d_note`）；lab2_2 改为白盒闭式复算表述；Karimi 改用 6 张两两互异替代图重算图像/偏置/相关性，并以 `assignment_study.py` 实际计算的两交换邻域与独立复核替换无证据的搜索说法。闸门清单与工具证据状态见 `verification/README.md`。
