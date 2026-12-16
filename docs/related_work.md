# 相关工作与背景核查（related_work）

> 核查时间：2026-12。核查手段：Crossref REST API、arXiv API、官方项目页与 GitHub。文末“来源/链接”给出全部可核实出处；标注“未找到/未核实”的内容不得当作事实引用。事实基础：`research/maestro_digest.md`、`research/karimi_digest.md`。

## 1. MAESTRO（MICRO 2019）：影响与后续脉络

**发表与引用。** Hyoukjun Kwon 等，MICRO 2019，pp. 754–768，DOI 10.1145/3352460.3358252；Crossref 被引数 **296**（2026-12 索引），与“~296”一致。扩展版为 IEEE Micro 2020（Top Picks）vol. 40, pp. 20–29，DOI 10.1109/MM.2020.2985963，被引 206。预印本 arXiv:1805.02566v6（2020-05-11，标题含 “Using MAESTRO”）。

**开源与版本。** 代码：`github.com/georgia-tech-synergy-lab/maestro`（MIT 许可；README 称支持 GEMM 层及 PyTorch/Keras 前端）。论文所引项目页 `synergy.ece.gatech.edu/tools/maestro/` 已 301 重定向到 `gt-synergy-lab.github.io`，现官网为 `maestro.ece.gatech.edu`。**未检索到可核实的 “MAESTRO-X” 或 “MAESTRO v2” 正式论文/版本**，点评时不要使用该说法。

**相对前人解决了什么。** 此前数据流多以 compute-centric 循环嵌套描述（如 Eyeriss 的 22 维循环嵌套），映射与复用是隐式的、难以横向比较。MAESTRO 提出 data-centric 指令（`SpatialMap`/`TemporalMap`/`Cluster` + 指令顺序）作为 IR，把调度、tiling、映射统一为有序指令列表；并给出解析模型（Tensor/Cluster/Reuse Analysis + Performance/Cost Analysis 五个引擎）和复用分类（spatial/temporal × multicast/reduction），对 MAERI RTL 与 Eyeriss 报告值平均 3.9% 绝对误差，支撑 480M 设计点 DSE（2.5M 有效）。

**相关/后续工作（均已 Crossref 核实）。**
- Timeloop（ISPASS 2019，10.1109/ISPASS.2019.00042，被引 555）与 Accelergy（ICCAD 2019，10.1109/ICCAD45719.2019.8942149，被引 240）：MIT/NVIDIA 的“循环嵌套 + 映射器 + 能耗模型”路线；MAESTRO 原文即把 Accelergy 列为可替换能耗模型。二者是最主要的互补/竞争工具。
- Sparseloop（MICRO 2022，10.1109/MICRO56248.2022.00096，被引 76；arXiv:2205.05826）：将 Timeloop/Accelergy 推广到稀疏张量加速器。
- SCALE-Sim（arXiv:1811.02883，2018；SCALE-Sim V3：ISPASS 2025，10.1109/ISPASS64960.2025.00026）：同课题组（T. Krishna）的脉动阵列周期级仿真器。
- MARVEL（ACM TACO 2021，10.1145/3485137，被引 29）：为 MAESTRO data-centric 记法补一致性规则与映射优化。
- DeFiNES（HPCA 2023，10.1109/HPCA56546.2023.10071098，被引 38）与 ZigZag（IEEE TC 2021，10.1109/TC.2021.3059962，被引 170）：KU Leuven 的 memory-centric 分析模型路线。

## 2. 近似乘法器脉络

**Karimi 等（2023）。** F. Karimi, R. Faghih Mirzaee, A. Fakeri-Tabrizi, A. Roohi，*Int. J. Circuit Theory Appl.* 51(7): 3454–3479，2023-07（在线 2023-04-03），DOI 10.1002/cta.3613；Crossref 被引数 **10**（2026-12 索引），与“~10”一致。arXiv:2107.11881（v3 标题为 “Ultra-Fast, High-Performance 8x8 Approximate Multipliers by a New Multicolumn 3,3:2 Inexact Compressor and its Derivatives”，与期刊标题不同）。**未找到官方代码仓库**（未检索到作者公开的实现）。

**相关近似算术工作（均 Crossref 核实）。**
- 近似压缩器：Momeni 等，IEEE TC 64(4), 2015，10.1109/TC.2014.2308214（被引 600，系统分析近似 4:2 等压缩器）；Akbari 等，IEEE TVLSI 25(4): 1352–1361, 2017，10.1109/TVLSI.2016.2643003（被引 318，双质量 4:2 压缩器，可动态配置精度乘法器）。
- RoBA：Rehman 等，IEEE TVLSI 25(2), 2017，10.1109/TVLSI.2016.2587696（被引 187，舍入式近似乘法器）。
- EvoApprox8b：DATE 2017，10.23919/DATE.2017.7926993（被引 325）；EvoApproxLib 一系：Mrazek 等，IEEE JETCAS 10(4), 2020，10.1109/JETCAS.2020.3032495（被引 72，含 CNN 分类器应用）。
- Proc. IEEE 108(12), 2020：Liu/Lombardi/Schulte，“Approximate Computing: From Circuits to Applications”，10.1109/JPROC.2020.3033361（被引 51）。注意：它是该期近似计算专辑的 5 页导论（2103–2107），不是长篇综述，引用时勿称“survey”。

**应用相关性（仅据已核实文献）。** 已核实文献的应用集中在图像处理/DSP（Karimi 的图像锐化、RoBA）、CNN 分类器（EvoApproxLib）与精度可配置电路；**未核实到商用授权或产品化证据**，勿断言“已商用”。

## 3. 点评素材（可用于 PPT 的批判性评价）

**MAESTRO — 优势**
1. 表示创新：三类指令 + 顺序 + `Cluster` 简洁表达五类数据流变换（指令顺序、空/时映射、映射尺寸、聚类、tiling），可作为循环嵌套与硬件之间的 IR；复用分类（表 1/2）有教学与设计指导价值。
2. 解析、可解释、够快：对 MAERI RTL（VGG16，64 PE）与 Eyeriss 报告值（AlexNet，168 PE）平均 3.9% 绝对误差；480M→2.5M 的 DSE 给出自适应数据流 37% 运行时/10% 能耗潜力、NoC 带宽瓶颈、缓冲并非越大越好等结论。
3. 开源（MIT）且形成生态，被 MARVEL、DeFiNES 等沿用/扩展。

**MAESTRO — 不足**
1. 关键算法无闭式：`GetNumPSums`、`GetCaseOccurrences`、`GetDelay`、`GetComputeDelay`、`GetPSumFwdDelay`、省略指令推断规则均未写明；能量常数、NoC 延迟取值、面积/功耗回归系数未公开（作者自述细节在开源库）。
2. 内部数字不一致（可作提问点）：1029–4116× 加速比与“10 ms vs 7.2–28.8 h”不自洽（对应约 25 s）；摘要 2.5M 有效设计点 vs 图 13(c) 四组之和约 0.87M；YR-P CONV2 的 DSE 速率 3239.77/s 与 23.68 min 不符；图 8 伪代码中 `GetNumPSums` 误用、`cluster_output_traffic` 命名不一致；表 5 表头、表 3 引用编号等排版错误。
3. 验证面窄：仅 2 个加速器、一组网络划分、单一“平均绝对误差”指标；Eyeriss 用论文报告值而非实测；未建模 DRAM 能耗/延迟；边界情形与多簇层级仅给递归思路。
4. 复现含义：仅结构级目标（图 4/5/6、表 1/2、复用因子与 NoC 带宽趋势）可无假设复现；图 10–13 的绝对数值依赖缺失常数。

**Karimi et al. — 优势**
1. 结构创新：跨相邻两列的 multicolumn 3,3:2 非精确压缩器（2 FA + 1 HA + OR）及 7 个衍生压缩器，把部分积累加压缩为两级（少一级）；两级设计空间搜索（MSB 精确链 1..7 → Design #1 取 4；截断列 1..7 → Design #2 取 6 列）选型清晰。
2. 评测较完整：穷举 65536 输入对求 MED/NED/ER；给出 PDP/PDAP/PDAEP 复合指标；对比 2 个精确基线 + 9 个近似乘法器；附图像锐化应用评估。
3. 有方法论洞见：指出误差“模式”（空间分布）而不仅 MED/ER 决定图像质量（[15] 与 [21] 的 MED/ER 接近但图像差异大），并以 256×256 |ED| 热图支撑；质疑压缩器级 FOM1/FOM2 不能预测乘法器级表现。
4. 可复算性强：表 1 的 128 行真值、MEDC=13/16、NEDC=0.08125 与表 6 八个衍生压缩器均可用解析式复核。

**Karimi et al. — 不足**
1. 精度代价明显：Design #1 MED=297.9、ER=66.9%；Design #2 MED=409.7、ER=94.5%，均劣于 [18]（MED 87.1）与 [19]（MED 0.17，接近精确）；相对最快近似乘法器 [14] 速度优势约 11%，但误差更大——属“速度为先”的取舍。
2. 报告瑕疵：表 1 的 ED 符号与式 (3) 定义相反；PDAP/PDAEP 的单位标度比物理单位小 10^6（复现须按论文缩放）；ER 无公式；综合条件（工艺库、时钟、翻转率、wireload）缺失，动态功耗不可精确复现；FOM1 对数底未说明；图 7 初始设计部分连线不可辨；图 9/11 逐点数值缺失。
3. 关键约定需反推：压缩器命名（首数字对应高列 b）、“Design #1” Stage-2 级联 Cin、Design #2 保留单积项是否直接输出 F0–F6 等，由表 4 基准值反推，存在歧义。
4. 应用验证单薄：仅固定 5×5 高斯核（和 273）图像锐化、6 幅 384×284 图像；中间取整/截断细节未说明；未做神经网络推理实验，“边缘 AI 有效”缺直接证据。

**一句话对比。** MAESTRO 以近 300 次引用定义了一种表示与工具生态，Karimi 等被引 10 次，属成熟压缩器族内的“速度优先”创新；评价尺度应分别为方法论影响力/可复现性 与 精度-开销折中/实验规范性。

## 4. 已核实链接

| 项 | 链接 | 状态 |
|---|---|---|
| MAESTRO (MICRO 2019) | https://doi.org/10.1145/3352460.3358252 | 已核实（Crossref，被引 296） |
| MAESTRO (IEEE Micro 2020) | https://doi.org/10.1109/MM.2020.2985963 | 已核实（Crossref，被引 206） |
| MAESTRO arXiv | https://arxiv.org/abs/1805.02566 | 已核实（v6，2020-05-11） |
| MAESTRO 官网 | https://maestro.ece.gatech.edu/ | 已核实（原项目页已重定向） |
| MAESTRO 代码 | https://github.com/georgia-tech-synergy-lab/maestro | 已核实（MIT 许可） |
| MAESTRO-X / v2 | — | **未找到可核实来源** |
| Karimi et al. (2023) | https://doi.org/10.1002/cta.3613 | 已核实（Crossref，被引 10） |
| Karimi et al. arXiv | https://arxiv.org/abs/2107.11881 | 已核实（v3 标题与期刊版不同） |
| Karimi 官方代码 | — | **未找到** |

## 来源/链接

**MAESTRO 侧**
- https://doi.org/10.1145/3352460.3358252 （Crossref 元数据：标题、pp. 754–768、is-referenced-by-count=296）
- https://doi.org/10.1109/MM.2020.2985963 （IEEE Micro 2020，vol. 40，pp. 20–29，被引 206）
- https://arxiv.org/abs/1805.02566 （arXiv API 核实 v6）
- https://maestro.ece.gatech.edu/ ；https://synergy.ece.gatech.edu/tools/maestro/ → https://gt-synergy-lab.github.io/
- https://github.com/georgia-tech-synergy-lab/maestro （README、MIT 许可）
- https://doi.org/10.1109/ISPASS.2019.00042 （Timeloop，被引 555）
- https://doi.org/10.1109/ICCAD45719.2019.8942149 （Accelergy，被引 240）
- https://doi.org/10.1109/MICRO56248.2022.00096 ；https://arxiv.org/abs/2205.05826 （Sparseloop，被引 76）
- https://arxiv.org/abs/1811.02883 （SCALE-Sim，2018）；https://doi.org/10.1109/ISPASS64960.2025.00026 （SCALE-Sim V3，2025）
- https://doi.org/10.1145/3485137 （MARVEL，ACM TACO 2021，被引 29）
- https://doi.org/10.1109/HPCA56546.2023.10071098 （DeFiNES，HPCA 2023，被引 38）
- https://doi.org/10.1109/TC.2021.3059962 （ZigZag，IEEE TC 2021，被引 170）

**近似计算侧**
- https://doi.org/10.1002/cta.3613 （Karimi 等，Crossref：51(7):3454–3479，2023-07，被引 10）
- https://arxiv.org/abs/2107.11881 （Karimi 等 arXiv）
- https://doi.org/10.1109/TC.2014.2308214 （Momeni 等，近似压缩器，被引 600）
- https://doi.org/10.1109/TVLSI.2016.2643003 （Akbari 等，双质量 4:2 压缩器，被引 318）
- https://doi.org/10.1109/TVLSI.2016.2587696 （RoBA，被引 187）
- https://doi.org/10.23919/DATE.2017.7926993 （EvoApprox8b，被引 325）
- https://doi.org/10.1109/JETCAS.2020.3032495 （EvoApproxLib / Libraries of Approximate Circuits，被引 72）
- https://doi.org/10.1109/JPROC.2020.3033361 （Proc. IEEE 108(12), 2020，pp. 2103–2107，被引 51）
