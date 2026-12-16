> 注：本文是生成前制定的验证计划与判据基线；实际执行结果、独立评审与复核记录见 `verification/README.md` 及各评审报告。

# 复现验证计划

适用范围：MAESTRO（MICRO 2019）与 Karimi et al.（IJCTA 2023）双论文复现及交付物（PPT、代码、README）。基线现状：`maestro_lite/` 为空待生成；`karimi_mult/` 已有 `model/`（压缩器与乘法器黄金模型）及 `results/pdf_pages/`；`verification/` 待建立，所有评审与签核记录均落盘于此目录。

## 1. 角色与职责

| 角色 | 实例 | 职责 | 产出/落盘 | 硬约束 |
|---|---|---|---|---|
| Planner | planner-agent | 读 `research/*_digest.md`，写规格 spec JSON 与 vPlan（假设、门限、目录约定） | `docs/spec_*.json`、`docs/vplan_*.md` | 不写实现 |
| Generator | maestro-gen、karimi-gen | 按 vPlan 实现模型、脚本、RTL、结果图，完成 Wave-G 自测 | `maestro_lite/`、`karimi_mult/` 及各自 `results/` | 不评审本人产出 |
| Debugger | fix-agent | 只修复评审单中的 BLOCKER/MAJOR，逐条附复现命令 | 修复提交 | 不关闭评审项，不签核 |
| Reviewer | numeric / structural / tool-replay / ppt / readme / prose，各自独立上下文 | 只读审计，按判据逐条给证据与严重级，写评审单 | `verification/R*-*.md` | 不与生成者同上下文；不改产物 |
| Sign-off | signoff-engineer | 全新克隆重放 README 与工具门限，汇总签核 | `verification/SIGNOFF.md` | BLOCKER/MAJOR 未清零即拒签 |

判定规则：
- 工具即裁判：Python 穷举黄金模型、xrun/VCS 仿真、Genus 综合、测试退出码、PPT 页数统计均为客观判据；评审员解释工具输出，不得以人工判断替代运行。
- 生成者不自审：Wave-G 自测仅作证据，不构成通过。
- git 提交即检查点：每波次结束提交一次；评审单必须引用被审提交短哈希，未提交改动不进入评审。

结构化输入链：Planner 的 spec JSON 记录每项判据的常量（如 72 MAC、48/128、MED 297.9）、原文页码与假设清单；vPlan 经 Planner 自查与 Sign-off 预审后交付 Generator，规格变更须单独提交并写明原因。评审与签核只对照 vPlan 与 spec 的现行版本，不采信生成过程的口头说明。

## 2. 客观判据清单

以下判据均由脚本、仿真或综合工具的输出复核，每项证据须在提交中给出文件路径或命令；口头声明不计入证据。

### 2.1 MAESTRO（`maestro_lite/`）

| 编号 | 判据 | 证据 |
|---|---|---|
| M1 | 全新检出后脚本从零运行成功，无网络与本地绝对路径依赖 | 运行日志 |
| M2 | MAC 守恒：任意数据流总 MAC = N·K·C·Y'·X'·R·S，与数据流无关 | 单元测试、results CSV |
| M3 | Fig.4 例：总 MAC = 72、时间步 = 4，逐 PE/时间步索引集与原文 Fig.4(e) 一致 | 单元测试、`results/fig4*` |
| M4 | Fig.5 A–F 时空复用分类与原文一致（E 为部分时间复用输入，F 为 2 簇×3 PE） | `results/fig5*`、对照表 |
| M5 | 数据流评估 CSV 与图齐全，趋势对齐原文：早期层 YR-P 激活/权重复用较 KC-P 高 5.8×/15.17×；后期层两者差 <11%；NoC 带宽趋势；自适应较最优静态数据流运行时间降约 37%、能耗降约 10% | `results/fig10-11*`、趋势对照表 |
| M6 | lab2_2 RTL 验证：由内嵌 CSV 计算逐配置“模型 vs 实测周期”表并报告误差指标（逐项误差、平均绝对误差），数值可复算 | `results/validation*`、计算脚本 |
| M7 | 单元测试全通过（退出码 0） | 测试日志 |
| M8 | 评审员按 README 命令重放成功 | 评审单 |
| M9 | 无编造数字：README 与报告每个数字可追溯到 `results/` 文件及生成命令 | 数字—文件对照表 |

### 2.2 Karimi（`karimi_mult/`）

| 编号 | 判据 | 证据 |
|---|---|---|
| K1 | 压缩器模型：3,3:2 错误模式 48/128，ED 仅 −2/−4，MEDC = 0.8125，NEDC = 0.08125，错误全为低估 | 模型自测、`results/table1*` |
| K2 | Table 6 八个派生压缩器 NEDC 全部复现：0.08125 / 0.0555 / 0.03125 / 0.10156 / 0.07143 / 0.13542 / 0.1 / 0.0625 | `results/table6*` |
| K3 | Design #1/#2 黄金指标对齐 Table 4：MED 297.9 / 409.7，NED 4.58e-3 / 6.30e-3，ER 66.9% / 94.5% | `results/table4*` |
| K4 | RTL（xrun，具备时加 VCS）穷举 65536 组输入，与 Python 黄金逐位一致；Dadda 全量精确 | 仿真日志、比对脚本 |
| K5 | 扫描曲线复现 Fig.9/Fig.11 趋势：PDAEP 在 4 个精确分量处最小；截断列数增加时 MED 上升、PDAP 下降，交点位于 5 与 6 之间 | `results/sweep*`、曲线图 |
| K6 | Genus 综合 Dadda/D1/D2（及变体）结果落盘，给出相对原文 Table 3/4 的比值；注明 1.2 V vs 1.0 V、功耗活动因子假设，结论只比排序与比值 | `results/synth/*`、README |
| K7 | 图像锐化 PSNR/SSIM（D1/D2）、256×256 误差热图齐全；未用原文数据库图像时显著标注替代说明，不与 Table 5 直接比绝对值 | `results/sharpening*` |
| K8 | 偏置发现：穷举 65536 对有符号误差均值与分布，证实单边低估及其与 ER 的关系 | `results/bias*` |
| K9 | README 重放通过，评审员独立重跑结果一致 | 评审单 |

### 2.3 交付物（`slides/`、README、仓库）

| 编号 | 判据 | 证据 |
|---|---|---|
| D1 | 评审 PPT ≤10 页（python-pptx 计页并记录） | 页数统计日志 |
| D2 | 幻灯片每个数字均出现在仓库 `results/` 且一致 | 数字—文件对照表 |
| D3 | 全新克隆按 README 命令逐条重放成功 | 重放日志 |
| D4 | 引用与链接有效（MAESTRO DOI 10.1145/3352460.3358252、Karimi DOI 10.1002/cta.3613、arXiv 编号） | 链接检查记录 |
| D5 | 仓库卫生：无本机绝对路径、无密钥、不重新分发论文 PDF/文本、不提交 `__pycache__` 与 EDA 临时文件 | 扫描脚本输出 |
| D6 | 中文行文无模板化/AI 腔（空泛排比、机械“首先/其次/最后”、过度破折号与总结套话），术语前后一致 | prose 评审单 |
| D7 | git 历史干净：提交信息可读、Wave 检查点齐全、无大二进制与生成垃圾 | git 历史摘要 |

## 3. 验证流程

1. Wave-G（生成）：generator 按 vPlan 实现并自测，提交后在 `verification/` 写自测摘要 `G_*.md`，标注“自测，不构成通过”。
2. Wave-R（独立评审）：各 reviewer 在独立上下文审同一提交，输出 `verification/R1_<角色>.md`。每条发现含编号、严重级、判据编号、证据（路径+行号或命令输出）、复现命令。
3. 修复：fix-agent 只处理 BLOCKER/MAJOR，逐条引用发现编号提交；MINOR 可批量处理。
4. Wave-R2（复审）：原 reviewer 复查修复提交，输出 `R2_<角色>.md`；未闭环项持续修复复审，直至 BLOCKER = 0、MAJOR = 0。
5. 签核：signoff-engineer 在全新克隆上按第 4 节逐项执行，填表并提交 `verification/SIGNOFF.md`。

严重级定义：BLOCKER = 判据数值错误、工具未通过、数字无出处；MAJOR = 证据缺失、命令不可重放、趋势结论无数据支撑；MINOR = 表述与排版。

闭环规则：每个发现须在复审单中附新提交哈希与复跑输出方可关闭，不得以“已人工确认”结项；修复引入新改动时，相关判据整项重审，不做局部豁免。

`verification/` 文件约定：`G_*.md`、`R1_*.md`、`R2_*.md`、`SIGNOFF.md`；文件头写明被审提交短哈希与日期。

## 4. 签核表模板

| # | 签核项 | 判据 | 角色 | 产物提交 | 产物 SHA-256 | 日期 | 结论 |
|---|---|---|---|---|---|---|---|
| 1 | MAESTRO 数值与结构门限 | M1–M7 | numeric / structural | ______ | ______ | ____-__-__ | [ ] 通过 [ ] 不通过 |
| 2 | MAESTRO 工具重放（RTL/CSV/README） | M6、M8 | tool-replay / readme | ______ | ______ | ____-__-__ | [ ] 通过 [ ] 不通过 |
| 3 | Karimi 模型与黄金指标 | K1–K3、K8 | numeric | ______ | ______ | ____-__-__ | [ ] 通过 [ ] 不通过 |
| 4 | Karimi RTL 穷举与综合 | K4–K6 | tool-replay / structural | ______ | ______ | ____-__-__ | [ ] 通过 [ ] 不通过 |
| 5 | Karimi 应用与曲线 | K5、K7 | numeric | ______ | ______ | ____-__-__ | [ ] 通过 [ ] 不通过 |
| 6 | PPT 页数与数字溯源 | D1、D2 | ppt | ______ | ______ | ____-__-__ | [ ] 通过 [ ] 不通过 |
| 7 | README 全新克隆重放 | D3、K9 | readme | ______ | ______ | ____-__-__ | [ ] 通过 [ ] 不通过 |
| 8 | 引用、仓库卫生、行文 | D4–D7 | prose / structural | ______ | ______ | ____-__-__ | [ ] 通过 [ ] 不通过 |

最终签核：BLOCKER = ____，MAJOR = ____；结论 [ ] 通过 [ ] 不通过；签署（signoff-engineer）：__________；日期：____-__-__。
