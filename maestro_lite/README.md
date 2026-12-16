# maestro_lite — MAESTRO (MICRO 2019) 的简化 Python 复现

**论文**：Hyoukjun Kwon, Prasanth Chatarasi, Michael Pellauer, Angshuman Parashar, Vivek Sarkar, Tushar Krishna,
*"Understanding Reuse, Performance, and Hardware Cost of DNN Dataflows: A Data-Centric Approach Using MAESTRO"*,
MICRO-52 (2019), DOI `10.1145/3352460.3358252`, arXiv `1805.02566v6`。

`maestro_lite/` 是**从零重写**的简化实现（只依据论文正文与 `research/maestro_digest.md`，未使用官方源码），
目标是可验证、可单元测试地复现论文的**结构性结论**（Figure 4/5/6、Table 1/2/3、Figure 11/12 的趋势），
并附上一份与 lab2_2 RTL 9 组配置的**交叉核对**（lab2_2 专用闭式周期复算 + 面积感知 ADP/Pareto 复算；不是独立预测，详见 §3.3）。
凡是论文没有给出的公式/常数，都在代码与本文档中明确标注为 **ASSUMED / 假设**，绝不冒充论文原文。

> 目录约束：本目录之外未改动仓库任何文件；未运行 git。

---

## 1. 快速开始

```bash
cd maestro_lite
python run_all.py                 # 依次运行 3 个示例脚本 + 单元测试 + 生成 results/summary.json（约 4 秒）
# 也可以单独运行：
python examples/run_fig4_fig5.py     # Tier-0: Figure 4 / 5 / 6（精确结构复现）
python examples/run_dataflow_eval.py # Tier-1/2: Table 3 五种 dataflow 在 5 个 layer 上的评估 + 3 张图
python examples/validate_lab2.py     # lab2_2 RTL 9 配置闭式周期复算/交叉核对 + 2 张图（非独立预测）
python tests/test_model.py           # 单元测试（纯 Python 运行器；也可 python -m pytest tests -q）
```

依赖：Python 3.10+、numpy、matplotlib（仅用于画图）。全部结果确定性地写入 `results/`。

### 产出文件清单（`results/`）

| 文件 | 内容 | 对应论文 |
|---|---|---|
| `fig4_mapping.csv`, `fig4_summary.json` | Fig.4 1D conv 每 PE/每时间步的 `x'`/`s` 集合、MAC 计数与 Fig.4(e) 断言 | Fig. 4 |
| `fig5_reuse_table.csv`, `fig5_mapping.csv` | Fig.5 A–F 六种 dataflow 的时间/空间复用分类、Table 1 查表、Table 2 硬件实现 | Fig. 5, Table 1/2 |
| `fig6_mapping.csv`, `fig6_summary.json` | Fig.6 row-stationary（2 cluster × 3 PE）时间步 0–1 的坐标表与 Fig.6(d) 全表 36 项比对（含 Cluster 1 t=1 X'=2）、MAC 不变量 | Fig. 6 |
| `dataflow_eval.csv/.json`, `trend_comparison.json`, `adaptive_summary.csv` | Table 3 五种 dataflow × 5 个 layer 的全部指标、与论文趋势的对照、adaptive vs static | Fig. 8/10/11/12, Table 3/4 |
| `fig_reuse_factors.png`, `fig_energy_breakdown.png`, `fig_runtime_energy.png` | 复用因子柱状图（log）、归一化能量堆叠图、运行时/能量对比图 | Fig. 11, Fig. 12, Fig. 10 风格 |
| `lab2_validation.csv/.json` | 9 个 lab2_2 配置的实测周期 vs naive 峰值下界 / 闭式复算、误差、面积感知指标、Pareto 前沿 | 附加交叉核对（非论文；闭式复算 lab2_2 备注） |
| `fig_lab2_pred_vs_measured.png`, `fig_lab2_pareto.png` | 实测-闭式复算/峰值下界散点图；面积-周期 Pareto 前沿 + ADP 图 | 附加交叉核对 |
| `summary.json` | 结果清单 + 关键数字（供 review PPT 引用） | — |

### 数据文件

`data/lab2_2_configs.csv`：从配套 lab2_2 仓库的 `results/lab2_2/dse_<cfg>/summary.json`
（`cell_area_um2`, `worst_slack_ns`, `cell_count`）与 `dse_<cfg>/frame_cycles.txt`（`average`）摘录的 9 组配置快照，
列：`config, P_OC, P_K, OVL, avg_cycles, area_um2, slack_ns, cells, provenance`。CSV 头部注释给出出处与固定 layer
（IN 5×6×2，OUT_C=3，K 3×3，STRIDE 1，PAD 1 → OUT 5×6）与 RTL 语义，保证仓库自包含。

### 代码结构

| 文件 | 作用 |
|---|---|
| `maestro_lite/directives.py` | `SpatialMap/TemporalMap/Cluster` 数据类、解析器（含 `Sz(R)` 符号尺寸）、Table 1/2 查表、Fig.4/5/6 与 Table 3 的 dataflow 定义 |
| `maestro_lite/model.py` | ① 字面枚举映射引擎 `enumerate_mapping` + `reuse_classification`（Fig.4/5/6）；② 因子化解析求值器 `evaluate_dataflow`（Table 3 × 2D conv） |
| `maestro_lite/energy.py` | 相对能量常数（假设）与 `energy_breakdown` / `normalized_energy` |
| `maestro_lite/lab2.py` | lab2_2 输出驻留加速器的 naive 峰值下界与 occupancy/drain 闭式周期复算（与 lab2_2 RTL FSM 备注等价）、Pareto/ADP 工具 |
| `examples/*.py`, `tests/test_model.py`, `run_all.py` | 脚本、测试、总入口 |

---

## 2. 论文没写、我们显式假设的内容（重要）

### 2.1 指令语义与映射引擎（Tier-0，`enumerate_mapping`）

论文给的是语义描述（Sec. 3.1–3.2），没有给形式化算法。`maestro_lite` 采用的语义：

* **窗口/步长**：`Map(size, offset) dim` 把 `dim` 的索引空间切成窗口，窗口长度 `size`，相邻窗口起点相差 `offset`；
  每步"新产生/唯一"的索引数 = `min(size, offset)`。`offset < size` 即**重叠 = halo**（论文明确用于输入激活 X/Y），
  `offset == size` 时窗口即分块。
* **循环序**：指令列表自上而下 = 循环嵌套由外到内；最内层循环变化最快；**时间步** = 除"PE 索引"外的所有循环变量的混合进制里程表迭代。
  PE 级 `SpatialMap` 的 PE 索引同时并行，其折叠（`offset` 块数超过 PE 数）是时间循环。
* **Cluster(k)**：`Cluster` 之上的指令映射到 `num_pes // k` 个逻辑簇；之下的指令映射到簇内 k 个 PE；
  没有 `Cluster` 的"扁平" dataflow 视为 1 个簇（全部 PE 在簇内，`SpatialMap` 直接作用于 PE）。
  仅支持单层 `Cluster`（Figure 5F、Fig.6、Table 3 都是单层；纸上的 `Cluster(3, L)` 第二参数未解释，未实现）。
* **省略指令推断**：论文说"自动推断"但没给规则（digest §2.4）。`maestro_lite` **不做推断**：所有被映射的维度都必须显式给出；
  未提及的维默认"整维一次映射"（等价于 `size=D, offset=D` 的 temporal 映射）。
* Fig.6 的 `Y`/`X` 按输入坐标解释（输出坐标倾斜 `y' = y - r`, `x'` 按 Fig.6(d) 打印表：`x' = (x_start - s_start)·(cluster+1)`，见 `model.fig6_output_coords` 与 §3.1 说明），因此 Fig.6(d) 的输入行/列与输出行/列都由枚举器直接给出。

### 2.2 解析求值器（Tier-1/2，`evaluate_dataflow`）

论文 Fig. 8 只给了外层更新规则，`GetNumPSums / GetNumOutputs / GetNumCaseOccurrences / GetDelay / GetComputeDelay`
均**未给出公式**（digest §4.11）。本实现的对应假设：

* **迭代空间**：输出空间 `K, C, R, S, Y', X'`（`Y'/X'` 即代码里的 `Y/X`，`Y'=(Y-R)/stride+1`）。
  对每个指令 `(size, offset)`：每步唯一块 `U=offset`，数据窗口 `W=size`（截断到维度大小）。
  输入激活窗口长度 = `(u_Y-1)*stride + r_chunk`（行）与 `(u_X-1)*stride + s_chunk`（列）。
* **层级组合**：`Cluster(k)` 上=簇级，下=PE 级；PE 级 `SpatialMap(1,1) C` 的活跃 PE 数 = `min(k, ceil(W/offset))`
  （例如 KC-P 在 C=3 的早层只用 3/64 个 PE——这就是 occupancy 损失）。
* **时间复用**：用**里程表相邻步缓存**（相当于 MAESTRO 的 unit-step temporal reuse）：同一簇（或 PE）在相邻时间步需要的数据窗口
  与上一步有交集时不重复取，只取差集；当影响该张量的循环回绕（outer loop 重新开始）时，按"上一步=回绕前最后状态"计算重叠。
  对张量的每个维度独立构造窗口序列，再用进位深度分解（carry-depth DP）精确求和：
  `ingress(T) = Σ_t vol(t) − Σ_t vol(t ∩ t−1)`（按循环里程表的进位结构分解成闭式项）。
* **空间复用**：簇级窗口取簇内 PE 窗口的**并集**（默认开启 `spatial_multicast`）；关闭开关则退化为按 PE 求和。
  **不建模跨 cluster 的组播**（每个 cluster slot 各自取数；同一时间只有部分 slot 活跃时按 slot 类别精确统计，空闲 slot 不计）。
* **输出写回（egress）**：当输出的 key（`K,Y',X'` 窗口）相对上一步发生变化（或全初始化首步）时写出当前输出块；
  默认开启 `spatial_reduction`（多个 PE 的部分和先归约再写出，写回量 = 唯一输出块）；关闭开关时每个 PE 各自写回部分和（写回量 = MACs）。
  `L2RdSum = egress − 唯一输出元素数`（输出 chunk 被再次访问时的重读，如 YX-P 的 C 内层循环、KC-P 晚层的 C 分块）。
  这一步是对论文伪代码（每个 tensor 统一 `upstream_buffer_write += egress`）的**工程化解释**。
* **L1/L2 访问计数**（对应 Fig. 8/12 的类别）：
  `L1Rd_input = L1Rd_weight = MACs`（每个 MAC 读 1 输入 + 1 权重）；
  `L1Wr = L2Rd_input + L2Rd_weight + egress`（从 L2 取入写 L1 + 输出部分和写 L1）；
  `L2Rd = ingress(I) + ingress(W) + L2RdSum`；`L2Wr = egress`。
* **MAC 数**：严格等于 `N·K·C·Y'·X'·R·S`（深度卷积为 `N·C·Y'·X'·R·S`），测试中对 5 个 dataflow × 5 个 layer 全部校验 `inv=1.000`
  （即论文 Fig. 8 的 MAC 累加不变量）。
* **运行时模型（假设，论文未给公式）**：
  * `compute_delay = psums_per_cluster / active_pes / macs_per_pe_per_cycle`（每 PE 每拍 1 个 MAC）；
  * `ingress/egress_delay = 传输元素数 × data_bytes / NoC_BW + noc_latency_cycles`（全芯片共享 32 GBps）；
  * 稳态双缓冲：`outstanding = max(ingress, egress, compute)`；第一步（full-init，Fig. 8 的例外分支）：三者相加；
  * 按"进位深度类"（哪一级循环进位、哪些循环回绕）对每类取平均 volume × 出现次数求和——是对 MAESTRO
    Init/Steady/Edge 迭代 case 交叉乘积的**聚合近似**，不逐 case 枚举。
* **NoC 带宽**：给出两个口径（论文没有定义公式）：
  `noc_bw_req_gbps = L2↔簇总流量字节数 / 理想满算力时间(macs/num_pes 拍)`（"要跑满峰值算力所需带宽"）；
  `noc_bw_used_gbps = 总流量 / 实际运行时间`。
* **Buffer 需求**：按 Fig. 8 的 `2×Max(...)` 最坏情况公式，给出每张量 upstream/downstream 需求（元素数；`buffer_req_elems`，未进 CSV 主表）。
* **深度卷积**：按论文 Tensor Analysis 的耦合约定（输出/权重与输入通道 C 耦合，K 维退化）实现 `Layer.depthwise=True`：
  张量维度为 I:(C,Y,X)、W:(C,R,S)、O:(C,Y,X)，K 维大小为 1（KC-P 的 `SpatialMap K` 因此无并行可分配）。这是**代理模型**。

### 2.3 硬件与能量常数（假设，论文只给了 256 PEs / 32 GBps / Cacti 28nm 定性描述）

| 项 | 取值 | 来源 |
|---|---|---|
| PEs / NoC | 256 PEs, 32 GBps | 论文 Fig. 10 配置 |
| 数据类型/时钟/每 PE 每拍 MAC/latency | 2 B (16-bit), 1 GHz, 1, 10 cycles | **假设**（论文未给） |
| `E_mac, E_l1_rd, E_l1_wr, E_l2_rd, E_l2_wr` | 1.0, 1.0, 1.2, 6.0, 6.0 | **假设**（论文无任何数值能量常数；28nm 常见量级） |
| 能量归一化基准 | 同 layer 的 C-P MAC 能量 = `macs × E_mac` | 论文 Fig. 12 口径 |

### 2.4 Layer 形状（假设：论文没有列出被评测 DNN 的逐层形状）

| id | 类型 | 形状（MAESTRO 风格 valid conv） | 说明 |
|---|---|---|---|
| `early_r50c1` | early | N=1, C=3, K=64, Y=X=230, R=S=7, stride=2 → 112×112 | ResNet50 CONV1（含 pad 3 的 224→230 输入）；对应论文 Fig. 11 的 Early Layer |
| `early_vgg16_c1` | early | N=1, C=3, K=64, Y=X=224, R=S=3, stride=1 → 222×222 | VGG16 CONV1；对应 Fig. 12 左图 |
| `late_vgg16_c11` | late | N=1, C=512, K=512, Y=X=14, R=S=3, stride=1 → 12×12 | VGG16 CONV11/13 类；对应 Fig. 11/12 的 Late Layer |
| `pointwise_1x1` | pointwise | N=1, C=256, K=64, Y=X=56, R=S=1 | ResNet50 bottleneck 1×1 |
| `depthwise_3x3` | depthwise | N=1, C=32, Y=X=112, R=S=3, depthwise → 110×110 | MobileNetV2 风格 3×3 DW（代理） |

---

## 3. 结果汇总

### 3.1 Tier-0：精确结构复现（全部通过单元测试）

* **Figure 4**（`X'=12, S=6, 3 PEs`，`SpatialMap(2,2) X' ; TemporalMap(3,3) S`）：
  4 个时间步；总 MAC = **72** = 12×6；每 PE 每步 6 个部分和。
  Time step 0：PE0/P1/P2 = `x'={0,1}/{2,3}/{4,5}, s={0,1,2}`；Time step 1 同 `x'`，`s={3,4,5}`——与 **Fig. 4(e) 完全一致**；
  Time step 2–3 为外层折叠 `x'=6..11`（对应 Fig. 4(c) 省略的 `TemporalMap(6,6) X'`）。
* **Figure 5 A–F**（`fig5_reuse_table.csv`，每例总 MAC 均为 72；F 为 6 PE = 2 簇 × 3）：

| Case | 名称 | 步数 | 时间复用（模型分类） | 空间复用（模型分类） | 与论文图注 |
|---|---|---|---|---|---|
| A | Output-Stationary | 24 | T: output reduction | S: weight multicast | 一致 |
| B | Weight-Stationary | 24 | T: weight multicast | S: weight multicast | 一致 |
| C | Collaborative OS | 24 | T: output reduction | S: output reduction | 一致 |
| D | Collaborative WS | 24 | T: weight multicast | S: output reduction | 一致 |
| E | Tiled Collaborative WS | 12 | T: weight multicast + **input multicast (partial)** | S: output reduction | 一致（如 input X=3 被 PE1 在 t=0,1 复用） |
| F | Clustered Tiled Collaborative WS | 12/簇 | T: weight multicast | S: output reduction | 一致（簇间分 X'、簇内分 S） |

  Table 1 查表逻辑（`table1_reuse(spatial_dim, temporal_dim)`）在同脚本中逐条打印到 `table1_lookup` 列，**仅作教学对照，不与分类器结果做断言核对**：论文 Table 1 的组合条目与 Fig. 5 给出的 1D 复用文字在这 6 个用例上并不一一对应（属论文自身两种表述的口径差异；`table1_reuse()` 本身忠实转写 Table 1 打印内容，测试中核对的是查表项）。分类器结论以模型输出的 `temporal_reuse` / `spatial_reuse` 两列为准；Table 2 硬件实现建议也写入表内。
* **Figure 6**（row-stationary，6 PE = 2×3，N=2,K=4,C=6,Y=X=8,R=S=3）：
  两簇共 15552 MAC = 2·4·6·6·6·3·3（**不变量精确成立**）；
  PE0/PE3 在 t=0 的输入窗口为 **Y=0 / Y=1、X=0–2**（**倾斜**：PE3 r=0 读 Y=1 → 输出 y'=1），PE0 的 X 窗口 t=0 为 0–2、t=1 为 1–3；
  K=0–1、C=0–2、R 每 PE 固定（0/1/2）、S=0–2。**与论文 Fig. 6(d) 打印表全表 0 处不一致**：脚本对 PE0–PE5 × time step 0/1 的 Input/Weight/Output 三张表共 **36 项**（每项含该表全部打印列）逐项比对（期望值按 PDF 第 8 页渲染图逐格转录），含 Cluster 1（PE3–PE5）t=1 的 Output **X'=2**（Cluster 0 为 X'=0/1，Cluster 1 为 X'=0/2）。
  注：论文 Fig. 6(a) 的 loop nest（`x = stride*x1 + x0`, `s = x0` → `x' = x - s = x1`）对两簇在 t=1 都会给出 X'=1；Fig. 6(d) 打印的 Cluster 1 t=1 X'=2 与 loop nest 存在 1 处**论文图内部不一致**。本实现按 Fig. 6(d) 打印表对齐（`x' = (x_start - s_start)·(cluster+1)`），并在 `fig6_summary.json` 的 `fig6d_note` 中说明。

### 3.2 Tier-1/2：Table 3 五种 dataflow 的评估（256 PE, 32 GBps, 16-bit）

完整数据见 `results/dataflow_eval.csv`（25 行 = 5 layer × 5 dataflow，全部 `macs_invariant_ok = True`）。
全部 5 个 layer 的复用因子、带宽、运行时与归一化能量摘录（`bw_req` = 流量/满算力时间，`bw_used` = 流量/实际运行时）：

| layer | dataflow | 激活复用 | 滤波复用 | bw_req (GB/s) | bw_used (GB/s) | 运行时 (cycles) | E_norm |
|---|---|---:|---:|---:|---:|---:|---:|
| early_r50c1 | C-P | 3.42 | 12544 | 153.1 | 1.8 | 3.93e7 | 5.15 |
| early_r50c1 | X-P | 11.72 | 12544 | 54.2 | 16.9 | 1.47e6 | 3.84 |
| early_r50c1 | YX-P | 2.67 | 8.0 | 259.5 | 1.0 | 1.21e8 | 6.65 |
| early_r50c1 | YR-P | 6.85 | 348.4 | 83.2 | 0.6 | 6.97e7 | 4.21 |
| early_r50c1 | KC-P | 3.42 | 12544 | 153.1 | 1.8 | 3.96e7 | 5.15 |
| early_vgg16_c1 | C-P | 2.97 | 49284 | 191.2 | 1.8 | 3.51e7 | 5.69 |
| early_vgg16_c1 | X-P | 8.84 | 49284 | 114.8 | 23.4 | 1.63e6 | 5.06 |
| early_vgg16_c1 | YX-P | 2.40 | 7.9 | 297.4 | 0.6 | 1.77e8 | 7.18 |
| early_vgg16_c1 | YR-P | 5.95 | 579.8 | 124.9 | 0.4 | 1.15e8 | 4.98 |
| early_vgg16_c1 | KC-P | 2.97 | 49284 | 191.2 | 1.4 | 4.59e7 | 5.69 |
| late_vgg16_c11 | C-P | 1.00 | 1.0 | 1024.1 | 15.7 | 8.64e7 | 17.40 |
| late_vgg16_c11 | X-P | 6.61 | 144.0 | 137.9 | 4.8 | 3.82e7 | 5.60 |
| late_vgg16_c11 | YX-P | 2.25 | 6.0 | 313.0 | 1.1 | 3.75e8 | 7.40 |
| late_vgg16_c11 | YR-P | 5.14 | 12.0 | 170.7 | 1.0 | 2.36e8 | 5.73 |
| late_vgg16_c11 | KC-P | 2.57 | 144.0 | 203.6 | 3.7 | 7.31e7 | 5.87 |
| pointwise_1x1 | C-P | 1.00 | 3136 | 514.2 | 12.2 | 8.43e6 | 10.23 |
| pointwise_1x1 | X-P | 1.00 | 3136 | 1024.2 | 13.2 | 1.56e7 | 23.38 |
| pointwise_1x1 | YX-P | 1.00 | 8.0 | 578.0 | 0.5 | 2.21e8 | 11.13 |
| pointwise_1x1 | YR-P | 2.00 | 56.0 | 521.1 | 0.3 | 3.15e8 | 13.31 |
| pointwise_1x1 | KC-P | 1.00 | 3136 | 520.2 | 3.1 | 3.37e7 | 10.39 |
| depthwise_3x3 | C-P | 2.95 | 12100 | 230.7 | 11.7 | 2.69e5 | 6.24 |
| depthwise_3x3 | X-P | 8.68 | 12100 | 115.9 | 18.5 | 8.54e4 | 4.63 |
| depthwise_3x3 | YX-P | 2.39 | 7.9 | 281.1 | 0.9 | 4.29e6 | 6.95 |
| depthwise_3x3 | YR-P | 2.95 | 142.4 | 234.3 | 0.4 | 8.61e6 | 6.29 |
| depthwise_3x3 | KC-P | 2.95 | 12100 | 230.7 | 11.7 | 2.69e5 | 6.24 |

**与论文声称的趋势逐条对照（诚实版）**：

| # | 论文声称 | 论文数值 | 本模型结果 | 判定 |
|---|---|---|---|---|
| a | 早层 YR-P 相对 KC-P 的复用更高 | 激活 5.8×，滤波 15.17× | 激活 **2.0×**（一致方向）；滤波 **0.028×**（`early_r50c1`）/0.012×（VGG16 形状）——方向相反 | **部分一致 / 滤波不一致** |
| b | 晚层 YR-P 与 KC-P 复用几乎相同 | 差 < 11% | 激活 +100%，滤波 −91.7% | **不一致** |
| c | KC-P / YX-P NoC 带宽需求高，point-wise 下 YX-P 极高，YR-P 低 | 读图：early KC-P≈250, YX-P≈20, YR-P≈5；PW YX-P≈260, YR-P≈12 | `bw_req` 排序：early_r50c1 YX-P(259.5) > C-P=KC-P(153.1) > YR-P(83.2) > X-P(54.2)；late C-P(1024) > YX-P(313) > KC-P(204) > YR-P(171) > X-P(138)；point-wise X-P(1024) > **YX-P(578)** > YR-P(521) ≈ KC-P(520) ≈ C-P(514) | **部分一致**：YX-P 在所有 layer 的 `bw_req` 都排前二（3/5 个 layer 最高）且 point-wise 极高（578 GB/s）✓；YR-P 从不最高、早层偏低 ✓；但 **KC-P 并非最高**（与 C-P 持平，因 K 跨 4 簇划分+K-pass 重扫），`bw_used` 口径下排序又完全不同（YR-P 在全部 5 层最低；C-P 仅在晚层 `late_vgg16_c11`（15.7 GB/s）最高，其余 4 层均由 X-P 最高） |
| d | 晚层能量由 L2 读写主导，C-P 能量最高 | 读图：CONV11 C-P≈910 最高；L2 占绝大部分 | 晚层 **C-P 最高 ✓**（17.4 vs 5.6–7.4），C-P 的 L2 占比 0.69，其余 0.41–0.50；早层 C-P 不是最高（YX-P 7.18 最高，YR-P 4.98 最低） | **部分一致**（晚层 C-P 最高、L2 主导；早层顺序不同） |
| e | 按算子选最优 dataflow（adaptive）优于任何静态 dataflow | 运行时 −37%，能量 −10% | 等权 4 类算子：运行时 **−13.0%**（静态最优 X-P），能量 **−12.1%**（静态最优 KC-P） | **一致方向**（能量降幅接近，运行时降幅小于论文） |

（说明：上表 BW 排序由 `trend_comparison.json` 的 `c_bw_ranking` 给出，按 `noc_bw_req_gbps` 降序；论文数值均为读图值。）

**为什么 (a)(b)(c) 与论文不一致（分析）**：
论文没有给出 Fig. 11 复用因子/带宽的精确公式、`Sz(R)/Sz(S)` 的实际取值（tile 大小）、以及缓冲容量/跨簇多播的处理方式。
本模型的复用因子按论文的文字定义（"local accesses per fetch" = MACs / L2 取数元素数，按里程表相邻步缓存 + 簇内并集）计算，
因此：(i) 晚层 VGG16-CONV11 中 YR-P 每个有效 cluster slot 只分到 1 行 Y'（85 个 cluster slot 仅 12 个活跃），
权重在 X 的 12 个时间步内保持不变 → 复用 12；而 KC-P/X-P 的权重在 Y×X 扫描期间都不变 → 复用 = 12×12 = 144，与论文晚层 ~150 的读图值吻合；
(ii) 早层 KC-P 的 K 跨 4 个 cluster 划分、C 只有 3 个通道（64-PE 簇中仅 3 个 PE 活跃），但权重在每个 K-pass 内跨完整 Y×X 扫描不变 → 复用巨大（12544），
而 YR-P 的 K/C 分块更细（2/块）且 85 个簇不共享权重取数 → 复用仅 348。若假设跨簇权重组播（未在基准模型中开启），YR-P 与 KC-P 的早层滤波复用会相等（均 ≈12544），仍无法得到 15.17×。
这提示论文 Fig. 11 的复用因子很可能使用了不同的定义/分块实例化（例如更细的 `Sz(R)`/`Sz(S)` tile、或不同的 L2 fetch 统计口径），
在论文未给出的前提下无法唯一还原；本仓库如实报告差异而不硬凑数值。

### 3.3 与 lab2_2 RTL 的交叉核对（闭式复算，非独立预测；`results/lab2_validation.csv`）

> **诚实说明（重要）**：本节的 occupancy+drain 公式是**针对 lab2_2 RTL FSM 语义的白盒闭式周期复算**，
> 与 `347c81ab/report/notes/lab22_cycle_model.md` §1.3/§1.5 的周期公式代数等价（`T = S·[G·IN_C·⌈NTAPS/P_K⌉ + OUT_C]`，
> OVL 为 `NGROUPS·Cg + active_last`），**不是**从 MAESTRO 指令/映射引擎推导出的独立预测（`maestro_lite/lab2.py`
> 不解析任何 MAESTRO 指令，只按 `P_OC/P_K/OVL` 与 layer 尺寸计算）。因此 9/9 的 0.000% 偏差是**构造性的**，
> 不能当作对 MAESTRO 完整模型的独立验证。真正的定量结果有三项：(i) naive 峰值 MAC 下界系统性低估实测周期
> −5.26%~−60.00%（平均绝对误差 30.6%）；(ii) 闭式分解逐项解释了每组实测周期（masked lanes/分组 occupancy + EMIT drain）；
> (iii) 面积感知 ADP 与 Pareto 前沿是对 `347c81ab/report/notes/lab22_dse_analysis.md` §4 的复算核对（一致）。
> 原始 9 配置实测快照的出处见 `data/lab2_2_configs.csv` 头部注释。

固定 layer：IN 5×6×2，OUT_C=3，K 3×3，STRIDE 1，PAD 1 → OUT 5×6（30 像素，90 输出，**1620 MACs**）。
RTL 语义（来自 lab2_2 审计备注 `lab22_cycle_model.md`）：输出驻留；每像素按 `P_OC` 分组（`G=⌈OUT_C/P_OC⌉`，第 g 组有效通道 `active_c=min(P_OC, OUT_C-g·P_OC)`）；
每组 CALC = `IN_C·⌈K_H·K_W/P_K⌉` 拍（9 个抽头对 P_K=2/5 有余数，被 mask 的尾抽头仍占 1 拍）；EMIT = `active_c` 拍（每输出 1 beat）；
非 OVL 变体 CALC/EMIT 串行；OVL 变体双 bank 重叠，`cycles = 30 × CALC + active_last`（最后一次 EMIT 的 drain 需暴露）。

* **naive 峰值下界** `⌈MACs/(P_OC·P_K)⌉`：忽略边界、被 mask 的 lane、occupancy 与 EMIT/drain；
* **闭式复算（occupancy+drain）**：`30·Σ_g(CALC+active_c)`（OVL 为 `30·CALC+active_last`）；与实测逐项一致是构造性的。

| config | 实测 | 闭式复算 | 复算误差 | naive | naive 误差 | lane 利用率 | 面积 (µm²) | ADP (M µm²·cyc) | 相对 ADP | slack (ns) | Pareto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| P_OC1 | 1710 | 1710 | 0.000% | 1620 | −5.26% | 94.7% | 14198.3 | 24.28 | 1.000 | 2.467 | ★ |
| P_OC2 | 1170 | 1170 | 0.000% | 810 | −30.77% | 69.2% | 16009.6 | 18.73 | 0.772 | 2.441 | ★ |
| P_OC3 | 630 | 630 | 0.000% | 540 | −14.29% | 85.7% | 18147.0 | 11.43 | 0.471 | 2.273 | ★ |
| P_OC3_TK2 | 390 | 390 | 0.000% | 270 | −30.77% | 69.2% | 30123.4 | 11.75 | 0.484 | 0.521 | ★ |
| P_OC3_TK3 | 270 | 270 | 0.000% | 180 | −33.33% | 66.7% | 39591.9 | 10.69 | 0.440 | 0.002 | ★ |
| P_OC3_TK5 | 210 | 210 | 0.000% | 108 | −48.57% | 51.4% | 58228.1 | 12.23 | 0.504 | 0.000 | ★ |
| P_OC3_TK9 | 150 | 150 | 0.000% | 60 | −60.00% | 40.0% | 95090.1 | 14.26 | 0.587 | 0.000 | ★ |
| P_OC2_TK2 | 690 | 690 | 0.000% | 405 | −41.30% | 58.7% | 25149.5 | 17.35 | 0.715 | 0.005 | 被支配 |
| P_OC3_TK2_OVL | 303 | 303 | 0.000% | 270 | −10.89% | 89.1% | 33151.4 | **10.04** | 0.414 | 0.023 | ★ |

（表中“复算误差”恒为 0.000% 是构造性的：闭式与 RTL FSM 周期公式等价；`lab2_validation.csv` 的列名为
`analytic_cycles` / `analytic_err_pct`，并带 `whitebox_derived=True`。）

**结论**：闭式复算与 9 组实测周期逐项一致（逐项给出 masked lane/分组与 EMIT drain 的解释）。
真正有信息量的对照是 naive 峰值下界：它在 `P_OC·P_K>1` 或含 EMIT drain 时系统性低估，
低估幅度从 P_OC1 的 −5.26% 到 TK9 的 −60.00%（平均绝对误差 30.6%；并行度越高、被 mask 的 lane 与 EMIT 占比越大，naive 越离谱）。
这说明“峰值 MAC 吞吐下界”不能替代考虑 masked lanes/分组 occupancy 与 EMIT drain 的周期核算——后者正是 MAESTRO 式迭代 case/occupancy 建模所强调的效应；
但再次强调：本小节的闭式是 lab2_2 RTL FSM 的专用公式，不是 MAESTRO 指令/映射引擎给出的独立预测。

**面积感知指标（复算，与 lab2_2 备注一致）**：`ADP = area × cycles`（10 ns 定频下若功耗 ∝ 面积，则 ADP ∝ 单帧能量，即无面积模型时的能量代理）。
9 个配置的 (area, cycles) Pareto 前沿 = **8 个配置**（除 `P_OC2_TK2` 被 `P_OC3` 支配），与
`347c81ab/report/notes/lab22_dse_analysis.md` §4 的前沿（8 个）**一致**；ADP 数值也与该备注 §4 的 `AT = area×cycles` 表一致
（OVL 10.045M 最小、TK9 14.264M、P_OC2_TK2 被支配）。这属于对既有 lab2_2 分析的**复算核对，不是本仓库的新发现**。
按 ADP 最小选型：**`P_OC3_TK2_OVL`**（ADP 10.04M，303 拍，33,151 µm²，slack 仅 0.023 ns）优于最快的 `P_OC3_TK9`
（150 拍但 95,090 µm²、ADP 14.26M，比 OVL 高 42%，且 slack = 0.000 ns 已贴边）；次低为 `P_OC3_TK3`（10.69M，仅比 OVL 高 6.4%，
但 slack 仅 0.002 ns）。
**MAESTRO 论文的解析模型只有能量/活动计数、没有面积模型**（面积只出现在 DSE 工具里且 28nm 回归系数未给出），
因此纯能量视角会倾向"最快/访问最少"的 TK9 类设计；把面积纳入（ADP）后，OVL 这类"双缓冲隐藏 EMIT"的低开销改动才是性价比最优点。
时序裕量核对（以 `lab2_validation.csv` 为准）：TK5/TK9 的 slack 为 0.000 ns（P_K 深度的串行加法链在 10 ns 下已无余量）；
正的时序裕量出现在 P_OC1/2/3、P_OC3_TK2、P_OC3_TK2_OVL，以及极小的 P_OC3_TK3（0.002 ns）与 P_OC2_TK2（0.005 ns）。

---

## 4. 局限性

1. **不是完整 MAESTRO**：未实现 Fig. 8 的逐 case（Init/Steady/Edge 交叉乘积）枚举、多层 cluster 递归、buffer 容量约束下的数据驱逐（本文假设 L1 无限、只保留上一步窗口）、DRAM 访问、稀疏性、非卷积算子（FC/转置卷积等）。
2. **能量常数、延迟公式、layer 形状、tile 尺寸（`Sz`）都是假设**；Fig. 10/12 的绝对数值（以及 Fig. 11 的复用/带宽绝对数值）**不做精确复现声明**；论文图中的数值均为**读图值**（plot read-off），不是论文打印的数字，已在脚本 `PAPER_FIG11/PAPER_FIG12` 常量与 JSON 中标注。
3. **Table 5、Fig. 13 DSE、NVDLA 2.16×/10.6×/65% 等未复现**（需要论文未给的面积/功耗回归系数与 DSE 搜索粒度）。
4. **深度卷积**采用 K 维退化的代理模型；真实 MAESTRO 的 depthwise 耦合方式未在论文写明。
5. **Tier-1/2 的复用因子/带宽/能量趋势只有部分与论文一致**（见 §3.2 对照表），原因已在 §3.2 分析；引用这些数字时请连同对照表一起引用。
6. **Fig. 6(d) 的 Cluster 1 / time step 1 Output X'=2 是论文图自身的不一致**：论文 Fig. 6(a) loop nest 的 `x'=x−s` 对两簇在 t=1 均给出 X'=1，而 Fig. 6(d) 打印表把该格印为 X'=2（digest 曾误抄为 1）。本实现按 Fig. 6(d) 打印表对齐（0 mismatches），并在 `fig6_summary.json` 的 `fig6d_note` 中明确记录这一论文内部不一致；其余 35 项 Input/Weight/Output 行与打印表逐格一致。
7. **lab2_2 的 9 组配置快照来自已有 EDA 运行（Genus/xrun）的归档汇总；本仓库只做数据快照与闭式复算，不重跑 RTL/综合。** §3.3 的 occupancy+drain 周期公式是 lab2_2 RTL FSM 的专用闭式（与 `347c81ab/report/notes/lab22_cycle_model.md` §1.3/§1.5 等价），**不是 MAESTRO 指令/映射驱动的独立预测**，其 0.000% 偏差是构造性的，不能视为对 MAESTRO 完整模型的独立验证；ADP/Pareto 结论是对 `347c81ab/report/notes/lab22_dse_analysis.md` §4 的复算核对，不是新发现。

---

## 5. 可重复性

* 所有脚本纯本地运行（无网络、无随机数），`run_all.py` 实测总耗时约 3–4 秒（含绘图与 14 项单元测试）。
* `tests/test_model.py` 覆盖：指令解析、符号尺寸/Cluster 解析、Table 1 查表、Fig.4 映射与 MAC=72、Fig.5 A–F 分类、
  Fig.6 坐标（含 Fig.6(d) 打印输出映射，如 Cluster 1 t=1 X'=2）与 MAC 不变量、Table 3 五种 dataflow × 5 个 layer 的 MAC 不变量、
  解析器单调性（关闭多播/归约不降能量）、lab2_2 九配置闭式周期复算与 Pareto/ADP 断言。
* `results/summary.json` 汇总了全部关键数字与结果文件清单，供 review PPT 直接引用；lab2 结果以 `lab2_crosscheck` / `lab2_crosscheck_rows`
  命名（含 `whitebox_derived: true`、`cycle_model_kind`、`analytic_*` 标签与 `analytic_cycles_note`），Fig.6 部分含 `fig6d_checks: 36`、
  `fig6d_paper_table_matched: true` 与 `fig6d_cluster1_t1_output_X: "{2}"`。

---

## 6. 修订记录（2026-12-16 review fixes）

* **M1（Fig. 6(d) 输出映射）**：`model.fig6_output_coords()` 按论文 PDF 第 8 页 Fig. 6(d) 打印表对齐输出坐标（含 Cluster 1 / t=1 Output **X'=2**）；`run_fig4_fig5.py` 的检查从 12 项抽样扩展为 PE0–PE5 × t=0/1 的 Input/Weight/Output 全表 **36 项**逐项核对（0 mismatches），`fig6_mapping.csv`、`fig6_summary.json`、`summary.json`、`test_fig6_row_stationary` 同步更新；`fig6_summary.json` 显式注明该格与 loop nest (`x'=x−s` → X'=1) 的论文内部不一致。
* **M2（lab2_2 框架）**：lab2 周期模型重新定性为 **lab2_2 专用闭式复算/交叉核对**（与 `lab22_cycle_model.md` §1.3/§1.5 等价，0% 偏差为构造性，非独立 MAESTRO 预测）；CSV/JSON 列名由 `model_cycles/model_err_pct` 改为 `analytic_cycles/analytic_err_pct` 并加 `whitebox_derived: true`、`cycle_model_kind`、`analytic_cycles_note`；`summary.json` 的键改为 `lab2_crosscheck` / `lab2_crosscheck_rows`；README、`lab2.py`、`validate_lab2.py` 的措辞同步修正；保留真实结果（naive 低估 −5.26%~−60.00%、均值 −30.6%；9/9 闭式分解；ADP/Pareto 复算一致）。
* **MINOR**：README 正时序裕量列表补上 P_OC3_TK3（0.002 ns）与 P_OC2_TK2（0.005 ns）；`bw_used` 排序限定“C-P 仅晚层最高、其余层 X-P 最高、YR-P 全层最低”；修正 Fig.6 输入窗口笔误（Y=0 / Y=1）；Table 1 `table1_lookup` 改为“仅打印教学对照、未与分类器断言核对”；“新发现”改为对 `lab22_dse_analysis.md` §4 的复算核对并补充 ADP 次低点 TK3（+6.4%，slack 0.002 ns）说明；`run_all.py` 文档移除不存在的 `--no-plots` 说明。
