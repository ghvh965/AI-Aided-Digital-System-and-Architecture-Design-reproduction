# Karimi et al. 近似 8-bit 乘法器复现 (from-scratch reproduction)

论文：F. Karimi, R. Fagih Mirzaee, A. Fakeri-Tabrizi, A. Roohi,
*"Design and evaluation of ultra-fast 8-bit approximate multipliers using novel multicolumn inexact compressors"*,
Int. J. Circuit Theory Appl. 51(7):3454-3479, 2023（arXiv:2107.11881）。

本目录全部内容均在 `karimi_mult/` 下从零实现；只读参考了 `papers/karimi_text.txt`、PDF 和 `research/karimi_digest.md`。
节点中间文件位于 XLAB 节点 `~/karimi_repro`（未改动其它目录、未运行 git）。

---

## 1. 论文要点回顾

- 提出 **multicolumn 3,3:2 非精确压缩器**：同时接收相邻两列的部分积（低列 a1..a3 权重 2^k，高列 b1..b3 权重 2^k+1）与 Cin；
  Fig. 2(b) 结构 = FA(b) + FA(a) + HA(Cin) + OR3，方程 `Sum = s_a ^ Cin; Carry = s_b | c_a | (s_a & Cin); Cout = c_b`。
  该压缩器**永远低估**（ED = exact − inexact ∈ {0, 2, 4}·2^k），48/128 输入组合出错，MEDC = 13/16，NEDC = 0.08125。
- 由它派生 7 种压缩器（Appendix I/Table 6：3,3:2 w/o Cin、3,2:2 w/o Cin、2,3:2、2,2:2、1,3:2、1,2:2、1,2:2 w/o Cin）。
- **Design #1（Fig. 8(d)）**：8×8 无符号乘法器，Stage #1 = 7 个非精确盒 + MSB 精确链（4:2@10→4:2@11→4:2@12(3PP)→FA@13）+ helper HA@3；
  Stage #2 = 4 个非精确盒（(2,1) 3,2:2 + (4,3)/(6,5)/(8,7) 3,3:2 级联）+ 6 位精确行波进位加法器（列 9..14）。共 2 级、无更多。
- **Design #2（Fig. 10(f)）**：在 Design #1 上截断 6 个最低列（列 1..6 各保留 1 个 PP 直接作 F_c，删 21 个 PP），
  Stage #1 增加精确 FA@7 并把 (7,6)/(6,5)/(5,4) 盒替换；Stage #2 只剩 1 个 3,3:2 盒 + 行波加法器。
- 论文报告（45 nm Synopsys DC，1 V）：Table 3/4 硬件与误差指标、Table 5 图像锐化（6 张 384×284 彩色图，5×5 核 G/273，
  `S = I + 1.5·(I − B)`）、Fig. 8/Fig. 10 两套设计空间扫描、Fig. 9 PDAEP 最小值在 4 个精确部件、Fig. 11 MED/PDAP 交叉选 D2。

---

## 2. 目录结构

```
karimi_mult/
├─ README.md                 本文件
├─ Makefile / run_all.py     本地一键重生成（约 30 s，无需节点；若缺 ../papers PDF 则跳过步骤 0、复用已提交的图形解码 JSON）
├─ rtl/
│  ├─ comp_3x3_2.v           Fig. 2(b) 3,3:2 非精确压缩器（显式门级方程）
│  ├─ approx_comp_derived.v  comp_gen 参数化模块 + Table 6 七个派生压缩器 wrapper
│  ├─ exact_blocks.v         ha / fa / exact_42（标准 4:2：Cout 权重 2^(k+1)，与 Carry 同权）
│  ├─ mult_dadda_exact_8.v   标准 8×8 Dadda（高度 8→6→4→3→2，4 级 FA/HA）+ 16-bit 行波加法器（精确）
│  ├─ mult_apx_d1.v          Design #1 = Fig. 8(d) 结构网表（由 Python netlist 生成，逐行可读）
│  ├─ mult_apx_d2.v          Design #2 = Fig. 10(f) 结构网表
│  └─ generated/             Fig. 8(a,b,c,e,f,g) 与 Fig. 10(a,b,c,d,e,g) 扫描变体（Verilog，从 PDF 矢量解码网表生成）
├─ tb/
│  ├─ tb_mult.v              穷举 65536 向量 testbench：写 "a b f" 行 + 精确乘法比对
│  └─ run_sim.sh             节点上 Xcelium 全部 15 个 RTL 设计（14 个近似变体 + 精确 Dadda 基线）+ VCS（Dadda/D1/D2）+ 与 Python golden 逐行比较
├─ model/
│  ├─ compressor_model.py    Table 1/Table 6 真值表模型与验证
│  ├─ mult_model.py          位精确（65536-bit 大整数位并行）netlist 模型：Dadda 参考、D1/D2、Fig8/Fig10 全部变体；
│  │                         simulate() 同时驱动 Python 结果与 rtl_emit 的结构 Verilog（同一 netlist，结构一致）
│  ├─ metrics.py             全量误差指标、256×256 ED 图、直方图、操作数区间统计与图
│  ├─ sweeps.py              Fig. 8 / Fig. 10 扫描 + 综合结果合并 + 论文断言检查 + 曲线图
│  ├─ image_sharpen.py       图像锐化应用（6 张互异图，14 个近似变体 + 精确 Dadda 参照 + 偏置修正 + 舍入敏感性）
│  └─ bias_analysis.py       新发现：单边偏差/常值偏置修正、操作数幅度误差轮廓、误差图样 vs PSNR 相关性
├─ scripts/
│  ├─ rtl_emit.py            Netlist -> 结构 Verilog
│  ├─ gen_rtl.py             生成全部 RTL、golden 向量、rtl_sim/manifest.json
│  ├─ extract_figures.py     PDF 矢量图元解码（Fig. 8/10 点/框/箭头）
│  ├─ assignment_study.py    黄金门调试：PP 分配敏感性/级联开关/随机分配/全部 140 单交换 + 两交换邻域穷举
│  ├─ synth_genus.tcl        独立 Genus TCL（read_hdl/elaborate/约束/syn_generic/syn_map/syn_opt/report_*）
│  ├─ run_synth_all.sh       节点上顺序综合 16 个模块
│  ├─ parse_synth.py         解析报告 -> synth_summary.csv/json（PDP/PDAP/PDAEP 与论文同口径）
│  ├─ compare_golden.py      节点/本地通用 golden vs RTL dump 比较脚本（Py3.6 兼容）
│  └─ make_summary.py        汇总 results/summary.json
└─ results/                  证据（详见 results/README.md）
   ├─ summary.json           总清单（评审 PPT 用）
   ├─ rtl_sim/               golden/ dumps/ dumps_vcs/ logs/ compare_*.json manifest.json
   ├─ synth/                 run_*/ 报告 + synth_all.log；synth_summary.csv/json
   ├─ metrics_all.json, sweeps*.csv/json, image_metrics.*, bias_analysis.json, error_pattern_analysis.json
   ├─ fig_vector_decode.json, fig_structures.json, golden_gate_debug.json
   ├─ plots/*.png, images/*.png, pdf_pages/*.png
```

---

## 3. 环境

- 本地：Windows + Python 3.14.4；numpy 2.4.6、scipy 1.18.0、matplotlib 3.10.9、Pillow 12.2.0、scikit-image 0.26.0、PyMuPDF（读取 PDF 矢量图）。
- XLAB 节点：`ssh -p 11136 s2400012891@10.129.70.17`（每条 EDA 命令前置 `source /etc/profile.d/eda.sh`）。
  - Cadence Xcelium 21.09 (`xrun`)，Synopsys VCS Q-2020.03-SP2-7 (`vcs`)，Cadence Genus 19.17 (`genus`)。
  - GPDK045 库：`~/ai-design-2026/lab2/lab2_2/build/dse/lib/aiarch_lab2_2.lib`
    （由 `/opt/eda/Cadence/INNOVUS211/.../GPDK045/timing/typical.lib` 派生，typical corner，1.2 V，25 °C，477 cells；manifest 见同目录 `library_manifest.json`）。

---

## 4. 如何运行

### 4.1 本地 Python（无需节点，约 30 s）
```bash
cd karimi_mult
python run_all.py            # 或 make all
# 单独步骤：
python scripts/extract_figures.py    # PDF 矢量解码（需要 ../papers/karimi_approx_mult_arxiv2107.11881.pdf）
python model/compressor_model.py     # Table 1 / Table 6 真值表
python scripts/gen_rtl.py            # RTL + golden 向量 + manifest
python model/metrics.py              # 全量指标 + 热图/直方图/操作数曲线
python model/sweeps.py               # Fig8/Fig10 曲线 + 断言检查
python model/image_sharpen.py        # 图像锐化 PSNR/SSIM
python model/bias_analysis.py        # 偏置/误差图样新发现
python scripts/assignment_study.py   # 黄金门 PP 分配调试研究（含两交换邻域穷举）
python scripts/parse_synth.py        # 解析已拷回的综合报告
python scripts/make_summary.py       # results/summary.json
```
说明：`run_all.py` 的步骤 0 仅在存在 `../papers/karimi_approx_mult_arxiv2107.11881.pdf` 时重跑矢量解码；
若该 PDF 缺失（例如仅拷贝 `karimi_mult/` 目录），步骤 0 自动跳过并复用已提交的
`results/fig_vector_decode.json` 与 `results/fig_structures.json`，其余步骤照常完成（exit 0）。

### 4.2 RTL 穷举仿真（节点，Xcelium + VCS）
```bash
# 本地暂存到节点 scratch 目录 ~/karimi_repro/sim_work（布局见 tb/run_sim.sh 头部注释：
# 需 rtl/、tb/tb_mult.v、golden/<variant>.txt、scripts/compare_golden.py 位于同一工作目录）
ssh -p 11136 <node> 'mkdir -p ~/karimi_repro/sim_work/{rtl/generated,tb,scripts,golden}'
scp -P 11136 rtl/*.v <node>:karimi_repro/sim_work/rtl/
scp -P 11136 rtl/generated/*.v <node>:karimi_repro/sim_work/rtl/generated/
scp -P 11136 tb/tb_mult.v tb/run_sim.sh <node>:karimi_repro/sim_work/tb/
scp -P 11136 scripts/compare_golden.py <node>:karimi_repro/sim_work/scripts/
scp -P 11136 results/rtl_sim/golden/*.txt <node>:karimi_repro/sim_work/golden/
# 节点上：
source /etc/profile.d/eda.sh
cd ~/karimi_repro/sim_work && bash tb/run_sim.sh
# 典型命令（每个变体）：
xrun -64bit -q -clean -define DUT_MOD=mult_apx_d1 rtl/comp_3x3_2.v rtl/approx_comp_derived.v \
     rtl/exact_blocks.v rtl/mult_apx_d1.v tb/tb_mult.v -l logs/xrun_mult_apx_d1.log
python3 scripts/compare_golden.py golden dumps compare_xrun.json
```
结果：15 个 RTL 设计（14 个近似变体 + 精确 Dadda 基线）Xcelium 全部 bit-exact PASS（每变体 65536 向量）；
VCS 对 Dadda/D1/D2 同样 PASS；Dadda `EXACT_MISMATCHES=0`；D1 RTL 的精确乘法失配数 43879 = 66.954%×65536（与模型 ER 一致）。

### 4.3 Genus 综合（节点）
```bash
# 节点上 ~/karimi_repro/synth：
source /etc/profile.d/eda.sh
bash scripts/run_synth_all.sh      # 顺序综合 16 个模块（约 2 分钟），每个 run_<name>/
# 单独一个设计：
TOP=mult_apx_d1 RTL_FILES='rtl/comp_3x3_2.v rtl/approx_comp_derived.v rtl/exact_blocks.v rtl/mult_apx_d1.v' \
LIB=$HOME/ai-design-2026/lab2/lab2_2/build/dse/lib/aiarch_lab2_2.lib OUTDIR=run_d1 CLK_PERIOD=10.0 \
genus -no_gui -files scripts/synth_genus.tcl -log run_d1/genus
```
报告拷回 `results/synth/run_*/`，本地 `python scripts/parse_synth.py` 生成 `synth_summary.csv/json`。

---

## 5. 黄金门结果（Golden gate）：论文数值 vs 本复现

### 5.1 压缩器级（完全一致）
| 项目 | 论文 | 本复现 | 状态 |
|---|---|---|---|
| Table 1 行数/错误组合 | 32 组 / 48 of 128 | 32 / 48/128（3/8） | **完全一致** |
| MEDC / max error / NEDC | 0.8125 / 10 / 0.08125 | 13/16 / 10 / 13/160 | **完全一致** |
| 误差取值 | ED∈{−2,−4}（表中符号） | inexact−exact∈{−2,−4}×44/4 组；exact−inexact≥0 | **一致**（并确认符号约定：式(3) 与 Table 1 打印符号相反） |
| Table 6 八个派生压缩器 NEDC | 0.08125, 0.0555, 0.03125, 0.10156, 0.07143, 0.13542, 0.1, 0.0625 | 13/160, 1/18, 1/32, 13/128, 1/14, 13/96, 1/10, 1/16 | **全部一致**（0.0555 为 1/18 的截断打印） |
| 所有派生压缩器只低估 | 是 | 是（100%） | 一致 |

### 5.2 乘法器级（Table 4）— **部分匹配，如实记录**
| 指标 | 论文 D1 | 本复现 D1 | 偏差 | 论文 D2 | 本复现 D2 | 偏差 |
|---|---|---|---|---|---|---|
| MED | 297.9 | **353.70** | +18.7% | 409.7 | **428.53** | +4.6% |
| NED | 4.58e-3 | **5.44e-3** | +18.7% | 6.30e-3 | **6.59e-3** | +4.6% |
| ER (%) | 66.9 | **66.954** | +0.05 pp（匹配） | 94.5 | **94.446** | −0.05 pp（匹配） |
| MaxED | n/r | 4240 | — | n/r | 4226 | — |
| 过估计次数 | — | 0 | 全部低估 | — | 0 | 全部低估 |

**调试结论（详见 `results/golden_gate_debug.json`）**：
1. 图 8(d)/图 10(f) 的网表按 PDF 矢量图元逐点解码（每个盒子的列/行、每个进位箭头、每个 pass/保留 PP），与 digest 规格一致；所有 64 个 PP 精确记账；RTL 与 Python 位精确一致。
2. 论文未规定三角形"点"与物理部分积 `A_i·B_j` 的对应关系。digest 认为该分配无关紧要，但本复现实测 **MED 对分配敏感；ER 相对稳定但并非不敏感**：8192 种逐列方向掩码下 D1 MED 280.37–353.70、ER 61.86–66.95；60 组随机分配下 D1 MED 281.34–360.20、ER 62.51–65.23（D2 ER 95.12–95.92）。由于 ER 在不同分配间跨度约 5–6 个百分点、论文 ER 值落在该范围内，**ER 匹配（66.954 vs 66.9，论文打印 1 位小数）不作为分配正确性的强证据**。
3. 采用图面自然"行序"分配（三角行 r → 列内第 k=r−|c−7| 个规范 PP，i 升序 = 标准阵列列序；全列反转 = A↔B 转置，指标相同）得到上表数值：ER 与论文几乎相同，MED 偏高。
4. 系统搜索（`scripts/assignment_study.py`，结果全部自动写入 `results/golden_gate_debug.json`）：1024 种 Cin 级联开关、8192 种方向掩码、60 组随机分配、第 2 级级联开/关、140 个单交换、以及**完整两交换邻域**（140 个单交换的全部 19460 个有序对乘积，去重后 9534 个唯一两交换分配；连同 140 单交换与行序共 9675 个唯一分配）。**所有已探索分配/结构中无一同时匹配论文 D1 的 MED=297.9 与 ER=66.9（0 个）**：ER 在 66.9±0.06 内的分配共 2449 个，其中最优（两交换）MED=337.86（仍比 297.9 高 13.4%）；最接近 297.9 的分配 MED=297.84 对应 ER=65.10%；MED 在 297.9±8 内的 124 个分配 ER 为 64.41–65.98%。未实现"非对称盒端口互换"搜索（旧版本提及但无对应代码/证据，已删除该说法）。
5. 交叉一致性：60 组随机分配下 D1 与 D2 的 MED 相关系数 0.9991，D2−D1 的 MED 差为 74.78–79.42；论文的 D2−D1=111.8（Fig. 11 截断曲线也显示论文 MED 随截断上升更快）超出这 60 组随机分配的范围（独立复核 `research/karimi_golden_check.md` 的更大规模穷举/退火搜索同样只得到约 75–80）。该独立复核还报告存在使 D2 单独匹配 Table 4 三元组的非常规接线（该接线下 D1 为 332.07 / 64.35%），因此严格表述为：**Table 4 的 D1+D2 联合表值在已探索的所有族中不可达**。据此判断：论文 Table 4 的 D1/D2 MED/NED（或 Fig. 8(d)/10(f 的某处实现细节/后处理）与其图面网表+统一 PP 分配存在不一致；本复现如实保留按图重建的数值并给出完整证据。

---

## 6. 设计空间扫描（Requirements 2 & 3）

### 6.1 Fig. 8(a)-(g) 精确部件链扫描（1..7 个 precise components）
| 子图 | n | MED（本/论文D1参照） | ER% | 面积 µm² | 延迟 ns | PDAP* | PDAEP*（本） | 论文 Fig.9 PDAEP |
|---|---|---|---|---|---|---|---|---|
| 8(a) | 1 | 1130.24 | 71.12 | 389.25 | 1.128 | 11.40 | 12.89 | 235 |
| 8(b) | 2 | 727.97 | 70.08 | 393.69 | 1.109 | 11.25 | 8.19 | 143 |
| 8(c) | 3 | 459.34 | 68.75 | 390.50 | 1.126 | 11.34 | 5.21 | 97 |
| **8(d)=D1** | **4** | **353.70**（论文 297.9） | 66.95 | 392.91 | 1.121 | 11.21 | **3.97 (最小)** | **74.43 (最小)** |
| 8(e) | 5 | 500.90 | 70.38 | 391.50 | **0.914** | 8.92 | 4.47 | 94 |
| 8(f) | 6 | 470.46 | 69.00 | 394.00 | 0.915 | 8.83 | 4.15 | 90 |
| 8(g) | 7 | 451.56 | 66.02 | 393.30 | 0.914 | 8.90 | 4.02 | 88 |

- **PDAEP 最小值在 4 个精确部件（Design #1）**：✔ 复现（数值形状 12.9→3.97→回升到 4.47/4.15/4.02 与论文 235→74.43→94/90/88 的"4 处最小、5 起回升"一致）。
- **第 5 个部件 MED 突增**：✔（353.7→500.9，+41.6%）；机理同样复现：行波加法器从 6 格缩为 4 格，关键路径延迟 1.121→0.914 ns（−18.5%）。
- **MED 高权重位脊线**：8(e)-(g) 的 5 级 Stage-2 盒把误差引到列 9 以上，MED 不回落到 D1 水平。

### 6.2 Fig. 10(a)-(g) 截断扫描（k=1..7，k=6 即 Design #2）
| 子图 | k | MED（本） | 论文 Fig.11 MED（数字化） | ER% | 面积 µm² | 延迟 ns | PDAP* | PDAEP* |
|---|---|---|---|---|---|---|---|---|
| 10(a) | 1 | 354.08 | ~300.2 | 70.88 | 384.70 | 1.121 | 10.77 | 3.81 |
| 10(b) | 2 | 355.30 | ~306.2 | 76.28 | 370.34 | 1.121 | 10.08 | 3.58 |
| 10(c) | 3 | 358.77 | ~315.0 | 81.89 | 344.33 | 1.121 | 8.86 | 3.18 |
| 10(d) | 4 | 366.73 | ~330.9 | 87.07 | 319.33 | 1.108 | 7.45 | 2.73 |
| 10(e) | 5 | 385.95 | ~355.8 | 91.23 | 284.76 | 1.120 | 5.96 | 2.30 |
| **10(f)=D2** | **6** | **428.53**（论文 409.7） | 409.7（Table 4 锚定） | 94.45 | 243.35 | 1.056 | 4.16 | 1.78 |
| 10(g) | 7 | 544.50 | ~509.0 | 96.56 | 193.02 | 0.980 | 2.37 | 1.29 |

- **MED 随截断列数严格单调递增**：✔（论文曲线同样单调递增；但论文上升更快，k=1→7 放大 1.70×，本实现 1.54×，且绝对 MED 偏高 5–19%）。
- **PDAP 严格单调递减**：✔。
- **D2 位置**：D2 (k=6) 仍是"精度-硬件"折中点；本流程 D2/D1 的 PDAP 比 0.371 略高于论文 0.361（整体下降并未更快），但 k=6→7 时 PDAP 降到 ×0.57 而 MED 仅升 ×1.27，故 PDAEP 最小值落在 k=7（论文选择 D2 的依据是 Fig. 11 中 MED 与 PDAP 在 5–6 之间交叉 + 硬件效率）。
- 规范化对比：本实现 D2/D1 MED=1.21（论文 1.375）；论文 Table 4 中 D2 相对 D1 的 PDAP 比 0.361，本流程 0.371（接近）。

### 6.3 Genus 综合（GPDK045 typical 1.2 V；相对精确 Dadda）
| 设计 | Cells | 面积 µm² | 延迟 ns | Pdyn µW | Pleak µW | PDP fJ | PDAP* | MED | PDAEP* |
|---|---|---|---|---|---|---|---|---|---|
| Dadda exact | 136 | 443.37 | 1.613 | 27.02 | 0.018 | 43.6 | 19.3 | 0 | 0 |
| **Design #1** | 193 | 392.91 | 1.121 | 25.44 | 0.018 | 28.5 | 11.2 | 353.7 | 3.97 |
| **Design #2** | 108 | 243.35 | 1.056 | 16.17 | 0.011 | 17.1 | 4.16 | 428.5 | 1.78 |
| comp_3_3_2（单独） | 11 | 24.98 | 0.302 | 1.71 | 0.001 | 0.5 | — | — | — |

（*PDAP/PDAEP 为论文口径：PDP[fJ]×Area/1000、再×MED/1000；物理 SI 值见 `synth_summary.json` 的 `PDAP_SI_x1e-30`。）

| 相对 Dadda | 本复现（Genus GPDK045 1.2 V） | 论文（DC 45 nm 1 V） |
|---|---|---|
| D1 延迟 / 功耗 / 面积 | **−30.5% / −5.8% / −11.4%** | −32.5% / −35.8% / −24.4% |
| D2 延迟 / 功耗 / 面积 | **−34.5% / −40.2% / −45.1%** | −36.5% / −60.6% / −52.7% |

**迁移结论**：方向与排序全部一致（D2 < D1 < Dadda：延迟、面积、功耗、PDP、PDAP；D1/D2 延迟比例与论文几乎吻合 −30.5% vs −32.5%、−34.5% vs −36.5%）；面积与功耗的**绝对比例幅度小于论文**（Dadda 在本流程被 Genus 映射得更紧凑 443 µm²；功耗为 Genus 无向量默认活动度模型，论文电源电压为 1 V DC，但未给切换率/工作频率/线负载，本流程库为 GPDK045 typical 1.2 V）。绝对数值（论文 Dadda 1.26 ns/1040 µm²/582 µW，D1 0.85/786/373.9，D2 0.80/492/229.31）不可直接对比，仅比例/排序有意义。

---

## 7. 图像锐化应用（Section IV-B, Table 5）

- 精确算法：5×5 高斯核 G（和 273）计算 B；每个 tap×像素乘积用 8×8 乘法器（精确参考 vs 近似）；`S = I + 1.5(I − B)`；
  RGB 三通道 8-bit；`B = clip(round_half_up(Σ/273),0,255)`，`S = clip(round_half_up(I+1.5(I−B)),0,255)`，边界 2 像素 edge 复制；PSNR/SSIM 相对"精确锐化图"（SSIM 用 skimage，`channel_axis=2, data_range=255`，win_size=7 默认）。
- 图像集：论文的 Local Image Sharpness Database 无法离线下载（curl 无外网），改用 6 张**两两互异**的 scikit-image RGB 图（astronaut, coffee, chelsea, rocket, stereo_motorcycle 左视图, hubble_deep_field）缩放至 384×284。注意 `skimage.data.cat()` 与 `skimage.data.chelsea()` 字节完全相同，故不使用 `cat`，改用 `stereo_motorcycle()[0]`（500×741×3 的彩色照片）；`image_sharpen.py` 启动时断言 6 张源图与 6 张缩放图的 SHA-256 两两不同（哈希值存于 `image_metrics.json`）。**绝对值与 Table 5 有差异，但排序与量级一致**。

| 方法 | 论文 Table 5 均值（6 图） | 本复现均值（6 张互异替代图） | 备注 |
|---|---|---|---|
| Design #1 | PSNR 28.29 dB / SSIM 0.946871 | **29.95 dB / 0.9686** | 去掉最平滑的 hubble 图后其余 5 图均值 27.92 dB（与论文 28.29 很接近） |
| Design #2 | PSNR 22.47 dB / SSIM 0.892929 | **24.19 dB / 0.9273** | 去掉 hubble 后 5 图均值 23.36 dB |
| 精确参考 | ∞ / 1 | ∞ / 1 | 同流水线精确乘法 |

逐图（本复现）：
- D1 PSNR：astronaut 26.63, coffee 27.72, chelsea 27.46, rocket 30.26, stereo_motorcycle 27.56, hubble 40.07；SSIM 0.9558–0.9924。
- D2 PSNR：astronaut 22.60, coffee 23.39, chelsea 22.97, rocket 24.83, stereo_motorcycle 23.02, hubble 28.35；SSIM 0.8949–0.9503。
- 舍入敏感性（floor 除法/截断）：D1 29.74 dB/0.9680，D2 24.07 dB/0.9263（与主流水线差 <0.25 dB）。
- 全部 14 个近似变体 + 精确 Dadda 参照（PSNR ∞/SSIM 1）的 PSNR/SSIM 已计算；第 8 节相关性分析使用 14 个近似变体（Dadda 误差恒为 0，不参与）。
- 256×256 ED 热图（`results/plots/fig_heatmap_ED_D1_D2.png`）：误差随操作数高位呈块状分布；|ED| 在小操作数（左/下边界）区域较低（较暗，16×16 角均值 D1 11.3、D2 52.5，远低于全局 353.7/428.5），但该区域的相对误差更高，且 D2 由于截断误差在小操作数处显著更差（见第 8 节）。

---

## 8. 新发现（New findings）

### 8.1 单边偏差与常值偏置修正
- 全部 14 个近似变体（精确 Dadda 参照 ED≡0）在全部 65536 输入上 **100% 只低估**（exact−approx ≥ 0，过估计=0；D1 mean signed=+353.70，std 500.56；D2 mean=+428.53，std 502.17），与压缩器单元性质一致；论文 Table 1 的 ED 符号（inexact−exact）与式 (3) 相反。
- 给近似乘积加常值 b（`approx' = approx + b`）：MED 在 b=median(ED) 处最小——D1 b=256 时 MED 353.7→319.7（**−9.6%**），但 ER 66.95%→86.5%（原先精确的结果变成偏差 256）；D2 b≈246–248 时 MED 428.5→321.6（**−25.0%**），ER 94.45%→99.7%。
- 图像应用验证：不做 DC 补偿直接改乘积，25 个 tap 的偏置累加使模糊图偏移 ~25b/273 灰阶，PSNR 崩塌（D1 29.95→21.09 dB，SSIM 0.969→0.724 @b=256）；若在分子处减去 25b 做 DC 补偿，锐化结果与未修正时**完全相同**（29.95 dB / 0.969）。说明：固定偏置修正在纯误差指标上"免费"改善 MED，但在卷积/模糊类应用中偏置被 25 个 tap 相干累加，必须付出补偿逻辑，且对图像质量没有净收益——误差的*图样*而非仅均值决定应用效果。

### 8.2 操作数幅度误差轮廓与图像质量（验证论文"误差图样比 MED/ER 更重要"）
- D1 vs D2：全局 MED 仅 1.21×（353.7 vs 428.5），但小操作数 ≤41（即高斯核 tap 范围）MED 为 2.69×（41.1 vs 110.5），核加权 MED（25 个 tap 值 × 像素 0..255 的期望 |ED|）为 1.44×（165.4 vs 237.9），相对误差在小操作数区 9.8% vs 26.3%；对应图像 PSNR 29.95 vs 24.19 dB。D2 截断丢掉的部分积对小乘积造成**系统性相对误差**，这正是 D2 图像质量大幅劣化（但仍远好于论文中 [14,15,20] 等暗图）的原因。
- 用 14 个近似变体作为"误差图样库"（精确 Dadda 参照不参与，n=14）计算与平均 PSNR 的秩相关（Spearman，括号内为 p 值）：
  - 核加权 MED：**−0.824**（p=0.0003，相关性最强）；全局 MED/NED：−0.675（p=0.0081）；ER：−0.248（p=0.392）；MED_small_0_41：−0.064（p=0.828）；corr(|ED|, product)：+0.341（p=0.233）；MaxED：+0.586（p=0.028）。注：n=14 时核加权 MED 与全局 MED 的强弱差异未做显著性检验，故称"最强"而非严格"最佳预测"。
  - 反例：f8(a) 全局 MED 1130（是 f8(c) 459 的 2.46×）但平均 PSNR 仅低 0.18 dB（26.83 vs 27.01 dB，全局 MED 严重高估质量差异）；f8(b) MED 728 但 PSNR 26.86 > f8(g) 452→24.63 dB。即全局 MED/ER 不能排序应用质量，**核加权的操作数分布误差**与 PSNR 相关性最高——为论文的定性论断给出定量支持。

---

## 9. 假设与歧义（Assumptions / ambiguities）

1. **PP→三角点分配**（最重要）：图只规定每列点数与盒子行区间；本实现按"三角行 r 对应列内规范 PP k=r−|c−7|（i 升序）"。该选择与全列反转（A↔B 转置）指标相同；其它分配会改变 MED（见 §5.2）。
2. **Design #2 Cin 细节**：I3'（3,3:2 @(8,7) r2–4）与 S4'（Stage2 @(8,7)）在 Fig. 10(f) 中没有进位箭头进入 → Cin 接 0（等价于 3,3:2 without Cin 功能）；把 FA@7.Carry 同时接到 I3'.Cin 会产生过估计且 ER/MED 变差，与"只低估"的压缩器性质矛盾，故排除。
3. **精确 4:2 约定**：标准 4:2（Cout 与 Carry 同为 2^(k+1)，Cout=maj(x1,x2,x3) 与 Cin 无关），4:2@c 的 Cout 接 4:2@(c+1) 的 Cin（权重正好 2^(c+1)）；整条精确链在 Python 模型中数值守恒。
4. **扫描子图解码**：Fig. 8(a,b,c,e,f,g)、Fig. 10(a–e,g) 的盒子类型/行区间/Cin 来源/精确 3 输入条位置均由 PDF 矢量图元+箭头解码（`results/fig_vector_decode.json`, `fig_structures.json`）；例如 Fig. 10(d) 精确条@5 的输出 Carry 接 I6.Cin、Fig. 10(e) 精确条@6 的 Carry 接 I3.Cin 等均按箭头还原。
5. **Dadda 基线**：论文未给结构；本实现为标准 8→6→4→3→2 高度 Dadda 树 + 16-bit 行波加法器（精确）。未实现 [40] 的 6:2 精确基线。
6. **综合**：GPDK045 typical 1.2 V（论文 1 V DC）；虚拟时钟 10 ns、I/O delay 0、0.1 ns 输入转换、0.01 pF 负载；`report_power` 用 Genus 无向量默认活动度（Genus 19.1 legacy UI 无 `set_switching_activity`，也未被要求使用 SAIF）。详细流程见 `summary.json` 的 `synthesis.flow`。
7. **图像流水线**：论文未给量化/舍入/边界/SSIM 参数；本实现采用 edge 复制边界、逐通道、`round_half_up` 量化 B 与 S、skimage 默认 SSIM；替代图像集（6 张互异 scikit-image 图，非原数据库；见 §7）。
8. **指标定义**：ER = ED≠0 的输入对比例（%）；NED = MED/65025（65025=255²）；PDP/PDAP/PDAEP 按论文式 (9)-(11) 及论文的数值标度复算（`PDAP_paper=PDP_fJ·Area/1000`，与物理 SI 差 10⁶，两个都存于 JSON）。

---

## 10. 局限（Limitations）

- Table 4 的 D1/D2 MED/NED 未能精确匹配（+18.7%/+4.6%）；ER 匹配 ≤0.06 pp，但 ER 在不同 PP 分配间跨度约 5–6 pp，因此不作为分配正确性的强证据。已做系统调试与分配敏感性研究，在所有已探索族中未找到同时满足论文 MED 与 ER 的分配/结构（独立复核 `research/karimi_golden_check.md` 佐证）；不伪造数值，如实记录并给出可审计证据。
- 扫描变体的 MED 绝对水平也相应偏高（+5–19%），但所有趋势断言（PDAEP 最小在 4、5 处 MED 突增、截断 MED 单调升/PDAP 单调降、D2 位于 k=6）均复现；论文 Fig. 11 的曲线在 k=6 锚定于 D2=409.7（Table 4）。
- 综合面积/功耗的绝对数值及比例幅度与论文不同（工具/库/电压/活动度不同：论文 45 nm DC 1 V；本流程 GPDK045 1.2 V，无向量默认活动度）；动态功耗不是论文口径的可比绝对量。
- 图像实验使用 6 张互异替代图（非论文数据库），绝对 PSNR/SSIM 与 Table 5 有差异（排序和量级一致；去掉 hubble 的 5 图均值 27.92 dB 与论文 28.29 dB 接近）。
- 未实现论文引用的 [13]-[21] 对比乘法器与其图像结果（Table 4 中仅验证了 D1/D2 与基线的比例/趋势）。

---

## 11. 关键结果速查（评审 PPT 用，均见 `results/summary.json`）

- 压缩器 Table 1/Table 6：**完全一致**（48/128、13/160、8 个 NEDC 全中）。
- Table 4：**ER 匹配**（D1 66.954% vs 66.9%；D2 94.446% vs 94.5%）；**MED/NED 不匹配**（D1 353.70 vs 297.9；D2 428.53 vs 409.7）。
- RTL 仿真：15 个 RTL 设计（14 个近似变体 + 精确 Dadda 基线）Xcelium 65536 向量 bit-exact 全 PASS；VCS Dadda/D1/D2 全 PASS；Dadda exact 0 mismatch。
- 综合相对 Dadda：D1 延迟 −30.5% / 面积 −11.4% / 功耗 −5.8%；D2 −34.5% / −45.1% / −40.2%（论文 −32.5%/−24.4%/−35.8% 与 −36.5%/−52.7%/−60.6%）。
- Sweeps：PDAEP 最小恰在 4 个精确部件（Design #1）✔；第 5 个部件 MED 突增 +41.6% 且延迟下降 1.121→0.914 ns ✔；截断 MED 单调递增 ✔、PDAP 单调递减 ✔。
- 图像锐化（6 张互异替代 384×284 图）：D1 **29.95 dB / SSIM 0.9686**（论文 28.29 / 0.9469）；D2 **24.19 dB / SSIM 0.9273**（论文 22.47 / 0.8929）。
- 新发现：全部 14 个近似变体 100% 单边低估；常值偏置 b=median(ED) 可降 MED 9.6%（D1）/25.0%（D2）但 ER 升高、图像无净收益；小操作数（核 tap）加权 MED 与图像 PSNR 秩相关 −0.824（p=0.0003，n=14），强于全局 MED（−0.675）与 ER（−0.248），定量支持"误差图样比 MED/ER 更重要"。
