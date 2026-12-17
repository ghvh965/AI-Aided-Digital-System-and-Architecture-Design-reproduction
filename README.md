# 数字电路与芯片架构论文评述及 AI 复现

**公开复现版**

选取 MAESTRO（MICRO 2019）与 Karimi 等（IJCTA 2023）两篇论文，分别复现数据流模型和近似乘法器。Codex 辅助完成实验复现、结果核验与报告整理。

## 快速运行

解压后在本目录打开终端，推荐使用 Python 3.11–3.14 和独立虚拟环境。首次安装依赖需要联网。

```bash
python -m pip install -r requirements.txt
python run_all.py
```

脚本依次执行两个项目。有一步失败就返回非零退出码。成功时依次显示 `ALL TESTS PASSED`、`ALL LOCAL STEPS DONE` 和 `BOTH LOCAL REPRODUCTIONS PASSED`。在 Windows、Python 3.14 环境中，两项合计通常约 40 秒，实际耗时取决于硬件。

- **MAESTRO** 的测试与结果见 `maestro_lite/results/summary.json`。卷积核周期采用 RTL 状态机白盒复算。
- **近似乘法器** 的误差和图像指标见 `karimi_mult/results/summary.json`。D1、D2 的 MED 分别比论文高 18.7% 和 4.6%。
- **演示文稿** 见 [10 页 PPTX](slides/Review_team12.pptx) 和 [PDF](slides/Review_team12.pdf)。

本地运行使用随包提供的图结构与综合报告，无需论文 PDF 或 EDA 许可证。它会重新生成模型结果、RTL 和黄金向量，并解析已有综合报告。若需保留提交快照，请在解压副本中运行。节点仿真与重新综合见第 3 节。历史复核记录中的文件名及哈希对应当时的版本。公开版已隐去个人信息。运行节点命令时，请将 xlab-user、xlab-host 和端口替换为自己的登录参数。

- 仓库地址（SSH）：`git@github.com:ghvh965/AI-Aided-Digital-System-and-Architecture-Design-reproduction.git`
- 仓库地址（HTTPS）：https://github.com/ghvh965/AI-Aided-Digital-System-and-Architecture-Design-reproduction

## 1. 选题

| 论文 | 完整引用 | 年份 | 层次 |
|---|---|---|---|
| MAESTRO | H. Kwon, P. Chatarasi, M. Pellauer, A. Parashar, V. Sarkar, and T. Krishna, "Understanding Reuse, Performance, and Hardware Cost of DNN Dataflows: A Data-Centric Approach Using MAESTRO," in *Proc. 52nd Annual IEEE/ACM International Symposium on Microarchitecture (MICRO '52)*, pp. 754-768, 2019. DOI: 10.1145/3352460.3358252. arXiv:1805.02566 | 2019 | 体系结构 / 数据流建模 |
| Karimi 等 | F. Karimi, R. Faghih Mirzaee, A. Fakeri-Tabrizi, and A. Roohi, "Design and evaluation of ultra-fast 8-bit approximate multipliers using novel multicolumn inexact compressors," *International Journal of Circuit Theory and Applications*, vol. 51, no. 7, pp. 3454-3479, 2023. DOI: 10.1002/cta.3613. arXiv:2107.11881 | 2023 | 数字电路 / 近似乘法器 |

选题理由：两篇论文均在 2018-2026 年范围内，分别代表体系结构评估方法和数字电路近似算术设计。两者都有可写成硬闸门的 golden 数值（MAESTRO 的 72 MAC、4 个时间步、15552 MAC；Karimi 的 48/128 压缩器错误模式、Table 4 的 MED/ER），也都在正文里缺少足以独立复算的公式、常数或连接关系，适合检验 AI 辅助复现能把哪些结论做实、哪些只能如实标注假设与偏差。

## 2. 仓库结构

| 路径 | 内容 |
|---|---|
| `README.md` | 本文件，评分入口：选题、运行方法、结果摘要、对照与声明 |
| `docs/` | `review_notes.md` 书面阅读报告（review 备份）；`reproduction_method.md` 复现方法；`verification_plan.md` 验证计划与判据；`references.md` 引用与链接核查；`related_work.md` 相关工作 |
| `research/` | `maestro_digest.md`、`karimi_digest.md` 论文精读摘要；`digest_check.md` 事实核查；`karimi_golden_check.md` 独立黄金值核查 |
| `maestro_lite/` | MAESTRO 简化 Python 复现：`maestro_lite/`（模型）、`examples/`、`tests/`、`data/`、`results/`、`README.md` |
| `karimi_mult/` | Karimi 等近似乘法器复现：`model/`、`rtl/`、`tb/`、`scripts/`、`results/`、`README.md` |
| `slides/` | 评审 PPT：`slides/Review_team12.pptx`（PDF 版 `slides/Review_team12.pdf`），页数不超过 10 页 |
| `verification/` | 验证与评审记录：`README.md`（验证说明与闸门清单）；独立评审报告 `maestro_review.md`、`karimi_review.md` 置于此目录 |

`papers/` 是本机工作副本（两篇论文的 arXiv PDF 与文本抽取），已被 `.gitignore` 排除，不随仓库分发。

## 3. 如何运行

复现分两部分：本地 Python 部分（MAESTRO 模型；Karimi 模型、指标、图像、汇总）不需要节点；节点 EDA 部分（Karimi 的 RTL 穷举仿真与 Genus 综合）可选，仓库已附带结果证据。

### 3.1 环境要求

- 本地：Python 3.10+（Karimi 复现实测使用 Windows + Python 3.14.4），依赖 numpy、scipy、matplotlib、Pillow、scikit-image；`karimi_mult/scripts/extract_figures.py` 另需 PyMuPDF。参考版本：numpy 2.4.6、scipy 1.18.0、matplotlib 3.10.9、Pillow 12.2.0、scikit-image 0.26.0。
- 节点（可选）：XLAB 节点 `ssh -p 11136 xlab-user@xlab-host`，登录后每条 EDA 命令前先执行 `source /etc/profile.d/eda.sh`。工具为 Cadence Xcelium 21.09（`xrun`）、Synopsys VCS Q-2020.03-SP2-7（`vcs`）、Cadence Genus 19.17（`genus`）；GPDK045 库 `~/ai-design-2026/lab2/lab2_2/build/dse/lib/aiarch_lab2_2.lib`（typical corner，1.2 V，25 °C，477 cells）。
- 本地复现不需要联网，脚本不使用未固定种子的随机过程（结果可重复）。`karimi_mult/run_all.py` 第 0 步会在 `papers/karimi_approx_mult_arxiv2107.11881.pdf` 存在时重新解码论文矢量图；论文 PDF 不在仓库内分发，若本机没有该 PDF，脚本会自动跳过第 0 步并直接使用仓库内已保存的解码结果（`results/fig_vector_decode.json`、`fig_structures.json`），其余步骤照常运行。

### 3.2 MAESTRO（本地 Python，约 3-4 秒）

```bash
cd maestro_lite
python run_all.py
```

单独步骤：

```bash
python examples/run_fig4_fig5.py      # Tier-0：Fig.4 / Fig.5 / Fig.6
python examples/run_dataflow_eval.py  # Tier-1/2：Table 3 五种 dataflow × 5 个 layer
python examples/validate_lab2.py      # lab2_2 RTL 9 配置白盒闭式复算/交叉核对
python tests/test_model.py            # 14 项单元测试（也可 python -m pytest tests -q）
```

预期输出：依次打印各步结果，末尾输出 `ALL TESTS PASSED` 并写入 `maestro_lite/results/summary.json`（实测总耗时约 3.4 秒）。生成文件包括 `fig4_summary.json`、`fig5_reuse_table.csv`、`fig6_summary.json`、`dataflow_eval.csv/.json`、`trend_comparison.json`、`lab2_validation.csv/.json` 和 5 张 PNG 图，完整清单见 `maestro_lite/results/summary.json`。

### 3.3 Karimi（本地 Python，约 30 秒，实测 28–37 s）

```bash
cd karimi_mult
python run_all.py        # 或 make all
```

单独步骤：

```bash
python scripts/extract_figures.py    # 第 0 步：PDF 矢量图元解码（读取 papers/ 下的 PDF）
python model/compressor_model.py     # Table 1 / Table 6 真值表
python scripts/gen_rtl.py            # RTL + golden 向量 + manifest
python model/metrics.py              # 全量误差指标 + 热图/直方图
python model/sweeps.py               # Fig.8 / Fig.10 扫描 + 断言检查
python model/image_sharpen.py        # 图像锐化 PSNR/SSIM
python model/bias_analysis.py        # 偏置与误差图样分析
python scripts/assignment_study.py   # PP 分配敏感性调试
python scripts/parse_synth.py        # 解析已拷回的综合报告
python scripts/make_summary.py       # results/summary.json
```

预期输出：每步打印 `[OK ...]` 与耗时，末尾打印 `ALL LOCAL STEPS DONE in ... s`，并更新 `karimi_mult/results/summary.json`、`results/logs/*.log`、`results/metrics_all.json`、`results/sweeps*.csv/json`、`results/image_metrics.*`、`results/bias_analysis.json`、`results/error_pattern_analysis.json`、`results/golden_gate_debug.json` 与 `results/plots/*.png`。证据索引见 `karimi_mult/results/README.md`。

### 3.4 RTL 穷举仿真（XLAB 节点，可选）

`karimi_mult/tb/tb_mult.v` 对每个变体穷举 65536 组输入；`tb/run_sim.sh` 在节点上对 15 个 RTL 设计（14 个近似变体 + 精确 Dadda 基线）运行 Xcelium，对 Dadda、Design #1、Design #2 加跑 VCS，并用 `scripts/compare_golden.py` 与 Python 黄金向量逐行比较。节点工作目录为 `~/karimi_repro/sim_work`（见 `tb/run_sim.sh` 头部注释）。

```bash
# 本地：同步到节点 scratch 目录（<node> 换成 xlab-user@xlab-host；布局见 tb/run_sim.sh 头部注释）
ssh -p 11136 <node> 'mkdir -p ~/karimi_repro/sim_work/{rtl/generated,tb,scripts,golden}'
scp -P 11136 rtl/*.v <node>:karimi_repro/sim_work/rtl/
scp -P 11136 rtl/generated/*.v <node>:karimi_repro/sim_work/rtl/generated/
scp -P 11136 tb/tb_mult.v tb/run_sim.sh <node>:karimi_repro/sim_work/tb/
scp -P 11136 scripts/compare_golden.py <node>:karimi_repro/sim_work/scripts/
scp -P 11136 results/rtl_sim/golden/*.txt <node>:karimi_repro/sim_work/golden/
# 节点上：
ssh -p 11136 xlab-user@xlab-host
source /etc/profile.d/eda.sh
cd ~/karimi_repro/sim_work && bash tb/run_sim.sh
```

单个变体的典型命令（与 `tb/run_sim.sh` 内一致）：

```bash
source /etc/profile.d/eda.sh
xrun -64bit -q -clean -define DUT_MOD=mult_apx_d1 rtl/comp_3x3_2.v rtl/approx_comp_derived.v \
     rtl/exact_blocks.v rtl/mult_apx_d1.v tb/tb_mult.v -l logs/xrun_mult_apx_d1.log
python3 scripts/compare_golden.py golden dumps compare_xrun.json
```

`~/karimi_repro/sim_work` 需包含 `rtl/`、`tb/tb_mult.v`、`golden/<variant>.txt`、`scripts/compare_golden.py`，见 `tb/run_sim.sh` 头部注释。预期输出：每个变体打印 `SIM_DONE VECTORS=65536 EXACT_MISMATCHES=...`，驱动脚本末尾打印 `SIM_DRIVER_DONE failed=0`；比较结果写入 `compare_xrun.json`（15 个 RTL 设计全部 `bit_exact_pass=true`、0 mismatch）与 `compare_vcs.json`（Dadda / D1 / D2 全部通过）。本仓库 `karimi_mult/results/rtl_sim/` 已保存 golden 向量、RTL 输出转储、日志与比较结果。

### 3.5 Genus 综合（XLAB 节点，可选）

```bash
# 节点上（~/karimi_repro/synth，目录内需有 rtl/ 与 scripts/）：
source /etc/profile.d/eda.sh
bash scripts/run_synth_all.sh      # 顺序综合 16 个模块（约 2 分钟），每个 run_<name>/
# 单独一个设计：
TOP=mult_apx_d1 RTL_FILES='rtl/comp_3x3_2.v rtl/approx_comp_derived.v rtl/exact_blocks.v rtl/mult_apx_d1.v' \
LIB=$HOME/ai-design-2026/lab2/lab2_2/build/dse/lib/aiarch_lab2_2.lib OUTDIR=run_d1 CLK_PERIOD=10.0 \
genus -no_gui -files scripts/synth_genus.tcl -log run_d1/genus
```

报告拷回本地 `karimi_mult/results/synth/run_*/` 后，运行：

```bash
cd karimi_mult
python scripts/parse_synth.py
```

预期输出：`synth_all.log` 末尾为 `ALL_SYNTH_DONE`，每个 `run_*/stdout.log` 末尾有 `SYNTH_DONE TOP=...`；本地解析生成 `results/synth_summary.csv/.json`。本仓库 `results/synth/` 已包含 16 个模块（Dadda、D1、D2、Fig.8 与 Fig.10 的 12 个扫描变体、comp_3_3_2）的报告。

## 4. 提交物对应

| 提交物 | 位置 |
|---|---|
| 复现代码与说明 | 本仓库：`maestro_lite/`（`README.md`、`run_all.py`、`results/`）与 `karimi_mult/`（`README.md`、`run_all.py`、`results/`） |
| Review PPT（不超过 10 页） | `slides/Review_team12.pptx`（PDF 版 `slides/Review_team12.pdf`） |
| 书面 review 备份 | `docs/review_notes.md`（引用与链接核查见 `docs/references.md`，相关工作见 `docs/related_work.md`） |
| 复现方法与验证 | `docs/reproduction_method.md`、`docs/verification_plan.md`、`verification/README.md` |

## 5. 复现结果摘要

### 5.1 MAESTRO（`maestro_lite/results/summary.json`）

| 项目 | 结果 | 证据 |
|---|---|---|
| Tier-0 Fig.4 | 4 个时间步，总 MAC = 72，逐 PE / 时间步索引集与 Fig.4(e) 一致 | `results/fig4_summary.json` |
| Tier-0 Fig.5 A-F | 六种 dataflow 的时空复用分类与论文一致，每例 72 MAC（步数 24/24/24/24/12/12；F 为 2 簇 × 3 PE） | `results/fig5_reuse_table.csv` |
| Tier-0 Fig.6 | 15552 MAC = 2·4·6·6·6·3·3；Fig.6(d) 的 PE0–PE5 × t=0/1 Input/Weight/Output 共 36 项核对全部与论文印刷表一致（含 Cluster 1 t=1 Output X'=2） | `results/fig6_summary.json` |
| MAC 不变量 | 5 个 layer × 5 种 dataflow 全部 `macs_invariant_ok = True` | `results/dataflow_eval.csv` |
| lab2_2 RTL 周期复算（白盒交叉核对） | 9/9 实测周期被 lab2_2 专用闭式逐项解释（构造性一致，非独立 MAESTRO 预测）；naive 峰值下界低估 −5.26%~−60.0%（平均 −30.6%） | `results/lab2_validation.csv` |
| ADP 选型 | Pareto 前沿 8 个配置（`P_OC2_TK2` 被支配）；ADP 最小为 `P_OC3_TK2_OVL`（303 拍、33151 µm²、ADP 10.04M），快于它的 `P_OC3_TK9` 为 150 拍、95090 µm²、ADP 14.26M、slack 0.000 ns | `results/lab2_validation.json` |
| 数据流趋势 | 部分一致，逐条见下表 | `results/trend_comparison.json` |

说明：评审发现的问题已修复（Fig6(d) 已补 PE3–5 t=1 输出核对并修正映射；lab2 交叉验证改为白盒复算表述），详见 `verification/maestro_review.md` 与 `maestro_lite/README.md` 修订记录。Fig.6(d) 的 36 项核对（PE0–PE5 × t=0/1，Input/Weight/Output 全列）全部对上论文印刷表，含 Cluster 1 t=1 Output X'=2；该印刷格与 Fig.6(a) 循环嵌套 `x'=x−s`（→X'=1）的论文内部不一致已记录在 `fig6_summary.json` 的 `fig6d_note` 与 `maestro_lite/README.md`。lab2 闭式周期模型由 lab2_2 RTL FSM 语义导出（`lab2_crosscheck` / `analytic_cycles` / `whitebox_derived: true`），9/9 一致是构造性的，不能当作独立预测；真正的定量结果是 naive 峰值下界低估实测周期 5.26%–60.0%（平均 −30.6%），以及面积感知 ADP（area×cycles）复算：Pareto 前沿 8 个配置，ADP 最小 `P_OC3_TK2_OVL` 10.04M 对吞吐最快 `P_OC3_TK9` 14.26M（95,090 µm²、slack 0.000 ns），面积感知视角选 OVL 而非 TK9。

数据流趋势对照（论文数值为读图值，对照细节见 `maestro_lite/README.md` §3.2）：

| 论文声称 | 论文数值 | 本复现 | 判定 |
|---|---|---|---|
| 早层 YR-P 相对 KC-P 复用更高 | 激活 5.8×，滤波 15.17× | 激活 2.0×（方向一致）；滤波 0.028×（`early_r50c1`）/ 0.012×（VGG16 形状），方向相反 | 部分一致 |
| 晚层 YR-P 与 KC-P 复用几乎相同 | 差 <11% | 激活 +100%，滤波 −91.7% | 不一致 |
| KC-P / YX-P 带宽需求高，YR-P 低 | 读图：早层 KC-P≈250，YX-P≈20，YR-P≈5 | `bw_req` 排序中 YX-P 在 5 个 layer 均排前二、3 个 layer 最高（早层 259.5 / 297.4，depthwise 281.1），YR-P 从不最高；KC-P 在多数 layer 不高于 C-P（两者持平；pointwise 层 KC-P 520.2 略高于 C-P 514.2） | 部分一致 |
| 晚层能量由 L2 读写主导，C-P 最高 | 读图：CONV11 C-P≈910 最高 | 晚层 C-P 最高 17.40（其余 5.60-7.40），C-P 的 L2 占比 0.69；早层 C-P 不是最高（YX-P 7.18 最高） | 晚层一致，早层顺序不同 |
| 自适应优于任一静态 dataflow | 运行时 −37%，能量 −10% | 运行时 −13.0%（对静态最优 X-P），能量 −12.1%（对静态最优 KC-P） | 方向一致，幅度不同 |

### 5.2 Karimi 等（`karimi_mult/results/summary.json`）

| 项目 | 结果 |
|---|---|
| Table 1 压缩器 | 32 组、48/128 出错、ED∈{2,4}（44/128 与 4/128）、MEDC 13/16 = 0.8125、实测最大绝对误差 4，归一化分母 10、NEDC 13/160 = 0.08125，与论文一致，非零误差均为低估 |
| Table 6 派生压缩器 | 8 个 NEDC 全部一致：0.08125 / 0.0555 / 0.03125 / 0.10156 / 0.07143 / 0.13542 / 0.1 / 0.0625 |
| Table 4 精度 | ER 数值匹配：D1 66.954%（论文 66.9%），D2 94.446%（论文 94.5%），但 ER 在不同 PP 分配间跨度约 5–6 pp，不构成分配正确性的强证据；MED 偏高：D1 353.70 对 297.9（+18.7%），D2 428.53 对 409.7（+4.6%）；NED 5.44e-3 / 6.59e-3 对 4.58e-3 / 6.30e-3；过估计次数 0 |
| RTL 穷举 | 15 个 RTL 设计（14 个近似变体 + 精确 Dadda 基线）Xcelium 各 65536 向量逐位一致（0 mismatch），VCS 对 Dadda / D1 / D2 同样通过；Dadda 精确失配 0，D1 精确失配 43879（= 66.954% × 65536） |
| Genus 综合（相对 Dadda） | D1 延迟 −30.5% / 面积 −11.4% / 功耗 −5.8%；D2 延迟 −34.5% / 面积 −45.1% / 功耗 −40.2%（论文 D1 为 −32.5% / −24.4% / −35.8%，D2 为 −36.5% / −52.7% / −60.6%） |
| 设计空间扫描 | PDAEP 最小值在 4 个精确部件（Design #1）复现；第 5 个部件 MED 突增 353.7→500.9（+41.6%）、延迟 1.121→0.914 ns；截断列增加时 MED 严格单调升（354.08→544.50）、PDAP 严格单调降 |
| 图像锐化（6 张互异替代图） | D1 29.95 dB / SSIM 0.9686；D2 24.19 dB / SSIM 0.9273（论文 Table 5 均值 D1 28.29 dB / 0.9469，D2 22.47 dB / 0.8929）；去掉 hubble 后 5 图均值 D1 27.92 dB / D2 23.36 dB |

新发现（论文未给出的定量结果）：

- 单边低估：全部 14 个近似变体（+ 精确 Dadda 参照，ED≡0，不参与统计）在全部 65536 输入对上 没有出现过估计，非零误差均为低估；D1 有符号误差均值 353.70，D2 为 428.53。
- 常值偏置修正：`b = median(ED)` 可降 MED 但抬高 ER。D1 取 b=256 时 MED 353.7→319.7（−9.6%），ER 66.95%→86.54%；D2 取 b≈246-248 时 MED 428.5→321.6（−25.0%），ER 94.45%→99.7%。图像上无净收益：不做 DC 补偿直接加偏置时 D1 PSNR 29.95→21.09 dB、SSIM 0.969→0.724（b=256）；在分子处做 DC 补偿后与未修正结果相同（29.95 dB）。
- 误差图样比全局 MED 更能解释图像质量：14 个近似变体上核加权 MED 与平均 PSNR 的 Spearman 相关最强，为 −0.824（p=0.0003），强于全局 MED/NED（−0.675，p=0.0081）、ER（−0.248，p=0.392）、MED_small_0_41（−0.064）与 MaxED（+0.586）；D1 与 D2 全局 MED 仅差 1.21 倍，核加权 MED 差 1.44 倍（165.4 对 237.9），相对误差在小操作数区为 9.8% 对 26.3%，对应 PSNR 29.95 对 24.19 dB。
- PP 分配敏感性解释 MED 不匹配：论文未规定三角图上的点与物理部分积 `A_i·B_j` 的对应关系。8192 种逐列方向掩码下 D1 的 MED 在 280–354 之间、ER 在 61.86–66.95% 之间；已实现脚本的系统搜索（1024 种 Cin 级联开关、8192 种方向掩码、60 组随机分配、第 2 级级联开关、140 个单交换与完整两交换邻域共 9534 个唯一两交换分配）与独立复核 `research/karimi_golden_check.md` 均未找到同时匹配论文 D1 MED=297.9 与 ER=66.9 的分配；60 组随机分配下 D1/D2 的 MED 相关系数 0.999，D2−D1 的 MED 差 74.8–79.4，而论文为 111.8（证据见 `results/golden_gate_debug.json`）。

## 6. 复现 vs 论文对照

| 论文项目 | 本复现 | 判定 | 原因 / 说明 |
|---|---|---|---|
| MAESTRO Fig.4：72 MAC、4 步、Fig.4(e) | 完全一致 | 精确匹配 | 结构可由指令语义直接枚举 |
| MAESTRO Fig.5 A-F 分类、Fig.6（15552 MAC；Fig.6(d) 36 项核对全一致） | 分类与 MAC 精确一致；Fig.6(d) 输出映射按论文印刷表对齐（含 Cluster 1 t=1 Output X'=2），该印刷格与 loop nest `x'=x−s`（→X'=1）的论文内部不一致已披露 | 精确匹配 | 论文印刷表与循环嵌套在图内不一致，见 `fig6d_note` 与 §5.1 说明 |
| MAESTRO MAC 不变量（Table 3，25 组） | 全部成立 | 精确匹配 | 与 dataflow 无关 |
| MAESTRO Fig.11/12 复用、带宽、能量趋势 | 部分一致（见 §5.1 表） | 部分匹配 | 论文未给 `GetNumPSums` 等函数公式、`Sz(R)/Sz(S)` 取值、跨簇多播与缓冲模型，本模型按文字定义补假设并如实报告差异 |
| MAESTRO Fig.10-13 绝对值、Table 5、DSE（480M 点、NVDLA 2.16× 等） | 未复现 | 未复现 | 缺能量常数、逐层形状、tile 大小与 28 nm 面积/功耗回归系数 |
| MAESTRO lab2_2 RTL 周期复算与 ADP 选型 | 白盒闭式逐项解释 9/9 实测周期（构造性一致，非独立预测）；naive 峰值下界低估 −5.26%~−60.0%；ADP 选 `P_OC3_TK2_OVL` 10.04M（最快 TK9 14.26M、slack 0.000 ns） | 论文外补充（白盒复算） | 配置数据为 lab2_2 归档快照，周期模型由 lab2_2 RTL FSM 语义导出（`whitebox_derived: true`）；Pareto 前沿与 ADP 结论同 lab2_2 归档分析复算一致 |
| Karimi Table 1 / Table 6 压缩器 | 完全一致 | 精确匹配 | 128 种输入穷举 |
| Karimi Table 4 ER | 66.954% / 94.446% | ER 数值匹配（偏差 ≤0.06 pp），但分配间跨度约 5–6 pp，非强证据 | 与 RTL 失配数 43879 / 61896 一致 |
| Karimi Table 4 MED / NED | D1 +18.7%，D2 +4.6% | 未匹配（如实保留） | 论文未给 PP 到盒子的连接关系；已实现脚本的系统搜索（方向掩码、Cin 开关、随机分配、单交换与完整两交换邻域）与独立复核 `research/karimi_golden_check.md` 均未找到同时匹配 D1+D2 Table 4 的分配；60 组随机分配下 D2−D1 仅 74.8–79.4，论文为 111.8 |
| Karimi RTL 穷举（15 个 RTL 设计 = 14 近似 + 精确 Dadda） | 全部 bit-exact PASS | 精确匹配 | Xcelium 15 个设计，VCS 3 个关键设计 |
| Karimi Fig.9 / Fig.11 趋势 | PDAEP 最小在 4、第 5 部件 MED 突增、截断 MED 单调升 / PDAP 单调降均复现；本流程 PDAEP 最小在 k=7 | 部分匹配 | MED 绝对水平偏高 5-19%，D2/D1 的 MED 比 1.21 对论文 1.375，PDAP 比 0.371 对 0.361；论文按 5 与 6 之间的交点选 D2，本流程 k=6→7 时 PDAP 降到 ×0.57 而 MED 仅升 ×1.27，故 PDAEP 最小移到 k=7 |
| Karimi Genus 比例（相对 Dadda） | D1 −30.5% / −11.4% / −5.8%；D2 −34.5% / −45.1% / −40.2% | 部分匹配（排序一致） | GPDK045 1.2 V 对论文 DC 45 nm 1 V；Genus 19.1 无向量默认活动度；延迟比例接近，面积与功耗降幅小于论文 |
| Karimi 图像锐化 | D1 29.95 dB / 0.9686；D2 24.19 dB / 0.9273 | 部分匹配（替代图像） | 原 LIS 数据库离线不可得，改用 6 张两两互异的 scikit-image 384×284 彩色图（astronaut, coffee, chelsea, rocket, stereo_motorcycle, hubble_deep_field）；排序与量级一致 |

## 7. AI 工具与多智能体流程

复现由多个 AI agent 分工完成，角色、判据与闭环规则写在 `docs/verification_plan.md`：

- Planner：读两篇论文的自写 digest，确定规格、假设清单与客观闸门。
- Generator：按规格实现模型、脚本、RTL、结果图与文档，分别产出 `maestro_lite/` 与 `karimi_mult/`。
- Debugger：只修复评审单中的 BLOCKER / MAJOR，逐条附复现命令。
- Reviewer：在独立上下文中只读审计（数值、结构、工具重放、PPT、README、行文），评审单写入 `verification/`。
- Sign-off：在全新克隆上按 README 与工具闸门重放，汇总签核；BLOCKER / MAJOR 未清零不签核。

判定以工具为准：Python 穷举黄金模型（压缩器 128 种输入、乘法器 65536 输入对）、Xcelium / VCS 仿真、Genus 综合、单元测试退出码、python-pptx 页数统计；生成者自测不构成通过，git 提交作为检查点。详见 `docs/verification_plan.md` 与 `verification/README.md`。

## 8. 局限与声明

- 诚实声明：README 与子目录文档中的每个数字都来自 `maestro_lite/results/summary.json`、`karimi_mult/results/summary.json` 及对应结果文件；论文没有给出的公式、常数与结构均标注为假设，未冒充论文原文。
- 未复现内容：MAESTRO 的 Table 5、Fig.13 DSE、NVDLA 2.16× / 10.6× / 65% 等数字，以及 Fig.10-13 的绝对值；Karimi 的 Table 4 MED/NED、论文引用的 [13]-[21] 对比乘法器及其图像结果、6:2 精确基线。原因见上表与各子 README。
- 论文 PDF：`papers/` 下的 PDF 与文本抽取是本机工作副本，`.gitignore` 已排除，本仓库不重新分发出版社或 arXiv PDF；需要原文请使用 `docs/references.md` 中的 DOI 与 arXiv 链接。
- 代码许可：本仓库未附带 LICENSE 文件，复现代码与文档版权归原作者所有，仅用于本课程作业与评审。MAESTRO 官方仓库为 MIT 许可（https://github.com/maestro-project/maestro），本仓库未使用其源码，仅依据论文与自写摘要重写；Karimi 等未公开代码仓库。
- AI 使用声明：本仓库的代码、文档与评审 PPT 在 AI 工具辅助下生成，生成内容经独立评审员与工具闸门检查；凡是工具未通过或与论文不一致的结果均如实保留在结果文件与对照表中。

## 9. 参考链接

- MAESTRO DOI：https://doi.org/10.1145/3352460.3358252
- MAESTRO arXiv：https://arxiv.org/abs/1805.02566
- MAESTRO 项目主页：https://maestro.ece.gatech.edu/
- MAESTRO 官方仓库：https://github.com/maestro-project/maestro
- Karimi 等 DOI：https://doi.org/10.1002/cta.3613
- Karimi 等 arXiv：https://arxiv.org/abs/2107.11881
- 本仓库：https://github.com/ghvh965/AI-Aided-Digital-System-and-Architecture-Design-reproduction
- 引用核对与相关工作来源：`docs/references.md`、`docs/related_work.md`
