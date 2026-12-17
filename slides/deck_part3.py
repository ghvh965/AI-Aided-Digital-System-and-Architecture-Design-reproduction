# -*- coding: utf-8 -*-
"""Deck part 3 — slides 07 (Paper 2 reproduction), 08 (Paper 2 findings), 09 (comparison), 10 (conclusions + refs)."""
from pathlib import Path
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from swiss_common import (
    IKB, INK, GREY, RULE, WHITE, PAPER, FONT_LAT, FONT_CJK,
    ML, MR, CW, RIGHT, SW, SH,
    new_slide, header, footer, label, caption, kpi, notes, add_text, rule, vrule, rect,
    picture, table, P, PR,
)

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"


# ---------------------------------------------------------------- slide 07 --
def s07_paper2_repro(prs):
    s=new_slide(prs)
    header(s,"06  /  KARIMI    乘法器复现","错误率接近论文，平均误差距离分别高出 18.7% 和 4.6%",title_size=26)
    label(s,ML,1.67,5.8,"误差对照（论文表 4）",size=13)
    rows=[["指标","论文","本次复现","差值"],["D1 ER","66.9%","66.954%","+0.054 pp"],["D2 ER","94.5%","94.446%","−0.054 pp"],["D1 MED","297.9","353.70","+18.7%"],["D2 MED","409.7","428.53","+4.6%"]]
    table(s,ML,2.08,[1.32,1.07,1.48,1.6],[0.47]*5,rows,size=12.6,head_color=GREY,name="errors")
    label(s,6.66,1.67,5.9,"相对精确 Dadda 乘法器的变化",size=13)
    rows=[["设计","延迟","面积","功耗"],["D1 论文","−32.5%","−24.4%","−35.8%"],["D1 复现","−30.5%","−11.4%","−5.8%"],["D2 论文","−36.5%","−52.7%","−60.6%"],["D2 复现","−34.5%","−45.1%","−40.2%"]]
    table(s,6.66,2.08,[1.56,1.44,1.44,1.46],[0.47]*5,rows,size=12.6,head_color=GREY,name="ppa")
    add_text(s,ML,4.65,5.48,1.0,"ER 表示错误率，pp 表示百分点。部分积的分配会改变 MED。已搜索的分配中，没有一组能同时匹配两款设计的 ER 和 MED。",size=12.6,color=GREY,line=1.32)
    add_text(s,6.66,4.65,5.90,1.0,"两组实验中 D2 的延迟、面积和功耗都最低。复现使用 Genus 和 1.2 V 工艺库，论文使用 DC 和 1 V 工艺库，功耗仅比较变化趋势。",size=12.6,color=GREY,line=1.32)
    rule(s,ML,5.87,CW,RULE)
    add_text(s,ML,6.08,CW,0.38,"每个设计穷举 65,536 对输入。Xcelium 的 15 个设计、VCS 的 3 个设计均与 Python 模型逐位一致。",size=14,bold=True,color=IKB)
    add_text(s,ML,6.54,CW,0.3,"15 个设计包括 14 个近似变体和 1 个精确基线。模型与 RTL 一致，仍需单独核对论文数值。",size=12,color=GREY)
    footer(s,7)
    notes(s,"压缩器 48/128 种输入出错，NEDC 为 0.08125。错误率只记录是否出错，MED 还反映误差大小。不同部分积分配的 ER 跨度约 5 至 6 个百分点。测试了 8192 种掩码和 9534 种不同的两交换方案，仍有偏差。Genus 使用无向量默认活动度。数据见 Karimi 表 4 与 karimi_mult/results/synth_summary.csv、metrics_all.json。")

def s08_paper2_findings(prs):
    s=new_slide(prs)
    header(s,"07  /  KARIMI    图像锐化实验","核加权 MED 与图像质量的相关性高于全局 MED",title_size=26)
    label(s,ML,1.66,5.45,"图像锐化结果（PSNR / SSIM）",size=13)
    rows=[["设计","论文表 5","本次复现"],["D1","28.29 dB / 0.9469","29.95 dB / 0.9686"],["D2","22.47 dB / 0.8929","24.19 dB / 0.9273"]]
    table(s,ML,2.08,[0.79,2.26,2.27],[0.49]*3,rows,size=12.2,head_color=GREY,name="image_table")
    add_text(s,ML,3.82,5.34,0.9,"复现使用 6 张不同的替代图像。两组实验中 D1 的图像质量均优于 D2，绝对数值受图像集影响。",size=13,line=1.35,color=GREY)
    label(s,6.42,1.66,6.11,"14 个近似变体的平均图像质量",size=13)
    picture(s,ASSETS/"fig_image_psnr_ssim.png",6.42,2.04,w=6.10)
    rule(s,ML,5.04,CW,RULE)
    add_text(s,ML,5.27,2.46,0.86,"−0.824",size=42,bold=True,color=IKB,font=FONT_LAT)
    add_text(s,3.27,5.34,9.24,0.84,"按高斯核系数加权后，MED 与 PSNR 的 Spearman 相关系数为 −0.824。全局 MED 为 −0.675，错误率为 −0.248。",size=15,line=1.32,bold=True)
    add_text(s,ML,6.39,CW,0.36,"所有变体的非零误差均为低估。样本量为 14，尚未检验三个相关系数之间的差异是否显著。",size=12.5,color=GREY)
    footer(s,8)
    notes(s,"锐化使用 5×5 高斯核。小系数出现频率高，因此按卷积核实际系数加权的误差更贴近本次应用。精确 Dadda 基线不参与相关分析。D1 的 65,536 对输入中有 43,879 对低估，其余精确。把偏置加回后，D1 的 MED 降低，但不补偿直流偏移时 PSNR 从 29.95 降至 21.09 dB。结果来自 karimi_mult/results/image_metrics.json 和 error_pattern_analysis.json。")

def s09_comparison(prs):
    s = new_slide(prs)
    header(s, "08 — 综合对照", "两篇论文对照：结构可复现，数值有边界，评估口径决定结论")
    rows = [
        [P("维度", color=GREY),
         PR([("MAESTRO（MICRO 2019）", {"color": INK}), ("　体系结构", {"color": GREY, "bold": False, "size": 10.5})]),
         PR([("Karimi et al.（IJCTA 2023）", {"color": INK}), ("　数字电路", {"color": GREY, "bold": False, "size": 10.5})])],
        ["领域 / 焦点", "体系结构：DNN 数据流统一表示；复用 / 性能 / 成本解析模型 + DSE 设计空间探索",
         "数字电路：多列非精确压缩器 + 8×8 近似乘法器 + 图像锐化应用"],
        ["论文产出", "3 类指令 + 5 引擎；DSE 工具；MAERI RTL / Eyeriss 报告值验证",
         "1 个基础 + 7 个派生压缩器；2 个两级乘法器；Table 3/4/5"],
        ["复现产物", "maestro_lite：Python 模型（无 RTL）；Fig. 4–6、Table 3×5、lab2",
         [P("karimi_mult：Python 黄金模型 + 15 个 RTL 设计"), P("（14 近似 + Dadda）；RTL 仿真、Genus 综合与图像")]],
        ["复现保真度", "结构 Tier-0 精确；数值 / 趋势部分一致（未与官方源码对照）",
         [P("压缩器和 RTL 一致，ER 接近；Table 4 MED +18.7% / +4.6%；"), P("PPA 仅比比例。")]],
        ["关键结果与新发现",
         [P("lab2_2 白盒闭式复算（非独立预测）逐项解释 9/9 周期；"),
          P("naive 下界低估 −5.26%~−60.0%；"),
          P("ADP 选 OVL 10.04M vs 最快 TK9 14.26M")],
         [P("14 个近似变体无过估计；核加权 MED 与 PSNR 相关最强"),
          P("（−0.824，p=0.0003）；所测分配未同时匹配 ER 和 MED")]],
        ["可复现性障碍", "关键函数无闭式；能量常数 / 层形状 / tile 未给；论文内部数字不一致",
         "图-only 网表；PP 映射 / Cin 细节未定义；综合与图像预处理条件缺失"],
    ]
    table(s, ML, 1.66, [1.80, 5.016, 5.017], [0.40, 0.56, 0.42, 0.56, 0.56, 0.82, 0.42], rows,
          size=11, head_size=11.5, head_color=GREY, line=1.2, pad_l=0.12, pad_r=0.12,
          name="compare_table")

    # lessons as one running paragraph
    rule(s, ML, 5.58, CW, RULE, 0.75)
    label(s, ML, 5.68, 6.0, "经验教训 · LESSONS LEARNED")
    NB = "\u00a0"
    lessons = [
        ("01" + NB + "缺失处写明假设｜", "公式、常数、PP 连线不臆造，严格区分论文报告与自算结果。  "),
        ("02" + NB + "工具即裁判｜", "穷举 65,536 向量、Xcelium、VCS、Genus、页数检查，只认输出。  "),
        ("03" + NB + "独立 reviewer｜", "numeric / structural / tool-replay / prose 分角色只读审计，发现真实结构与数值错误。  "),
        ("04" + NB + "诚实报告不匹配｜", "不硬凑 297.9 / 5.8×，保留差异、证据与原因。  "),
        ("05" + NB + "可追溯与冻结｜", "每波次 git 检查点，评审单引用短哈希，证据落盘 results/。"),
    ]
    runs = []
    for a, b in lessons:
        runs.append((a, {"color": INK, "bold": True}))
        runs.append((b, {}))
    add_text(s, ML, 5.94, CW, 0.85, [PR(runs)], size=11, color=GREY, line=1.3, name="lessons")
    footer(s, 9)
    notes(s, "把两篇放在一起看：一篇是体系结构层的建模与 DSE，一篇是电路层的近似算术与 PPA，但复现方法论一致。"
             "共同的保真度规律是结构层精确、数值层有边界。"
             "下面五条经验教训，是我们这次流程里真正起作用的部分。")


# ---------------------------------------------------------------- slide 10 --
def s10_conclusions(prs):
    s = new_slide(prs)
    header(s, "09 — 结论与文献 · CONCLUSIONS", "两篇论文的关键结构得到验证，部分数值仍有偏差")
    cols = [
        ("01", "结构可精确复现",
         "MAESTRO 的 MAC 总数守恒。Karimi 压缩器的真值表与论文一致，14 个近似变体均未出现过估计。"),
        ("02", "数值复现有边界", [
            P("公式、常数、PP 连线、综合条件缺失时，只能诚实报告趋势与差异：", after=1),
            P("复用 2.0× vs 5.8×、filter 0.028× vs 15.17×、", after=1),
            P("MED +18.7% / +4.6%，不硬凑论文数字。"),
        ]),
        ("03", "误差图样与口径决定结论", [
            P("核加权 MED 与 PSNR 的 Spearman −0.824（p=0.0003）最强，优于全局 MED −0.675、ER −0.248；", after=1),
            P("ADP 选 OVL（10.04M）而非最快 TK9（14.26M）；未补偿直流偏移时 PSNR 下降（29.95 → 21.09 dB）。"),
        ]),
    ]
    for (num, head, body), x in zip(cols, [ML, 4.78, 8.81]):
        rule(s, x, 1.68, 3.77, INK, 1.25)
        add_text(s, x, 1.80, 3.77, 0.56, num, size=34, color=IKB, font=FONT_LAT, line=1.0)
        add_text(s, x, 2.42, 3.77, 0.3, head, size=15, color=INK, bold=True)
        add_text(s, x, 2.78, 3.77, 1.15, body, size=11.5, color=GREY, line=1.3)
    rule(s, ML, 4.14, CW, RULE, 0.75)
    add_text(s, ML, 4.24, CW, 0.6,
             "局限与下一步｜MAESTRO：层形状、tile 尺寸、能量 / 延迟常数为假设，未与官方开源实现逐项对照，Table 5 / Fig. 13 未复现。"
             "Karimi：综合 GPDK045 1.2 V vs 论文 45 nm 1 V，功耗仅比比例；图像为 6 张互异替代图（LIS 离线不可得）；"
             "PP 分配与 Cin 级联含反推成分，Table 4 MED 差异已系统排查未闭环。"
             "下一步：官方源码对照、原 LIS 图像集与更多 PP 分配证据，把 ADP / 核加权 MED 纳入后续 DSE 与近似算术评估。",
             size=9.5, color=GREY, line=1.26, name="limits")
    label(s, ML, 4.94, 6.0, "参考文献与资源 · REFERENCES")
    left_refs = [
        "[1] H. Kwon, P. Chatarasi, M. Pellauer, A. Parashar, V. Sarkar, T. Krishna. “Understanding Reuse, Performance, and Hardware Cost of DNN Dataflows: A Data-Centric Approach Using MAESTRO.” MICRO 2019, pp. 754–768. DOI: 10.1145/3352460.3358252；arXiv:1805.02566.",
        "[2] F. Karimi, R. Faghih Mirzaee, A. Fakeri-Tabrizi, A. Roohi. “Design and evaluation of ultra-fast 8-bit approximate multipliers using novel multicolumn inexact compressors.” IJCTA 51(7): 3454–3479, 2023. DOI: 10.1002/cta.3613；arXiv:2107.11881.",
        "[3] MAESTRO 项目页：https://maestro.ece.gatech.edu/；官方仓库：https://github.com/maestro-project/maestro",
    ]
    right_refs = [
        "[4] 本组复现仓库：github.com/ghvh965/AI-Aided-Digital-System-and-Architecture-Design-reproduction",
        "[5] 相关脉络：Timeloop（ISPASS 2019，DOI: 10.1109/ISPASS.2019.00042）；Accelergy（ICCAD 2019，DOI: 10.1109/ICCAD45719.2019.8942149）；EvoApproxLib（IEEE JETCAS 2020，DOI: 10.1109/JETCAS.2020.3032495）。",
        "[6] 书目与链接核查：Crossref / arXiv / OpenAlex / GitHub API，2026-12-16；Crossref 被引：MAESTRO 296、Karimi 10。",
    ]
    add_text(s, ML, 5.20, 5.70, 1.60, [P(r, after=4) for r in left_refs], size=9, color=GREY, line=1.28, name="refs_left")
    add_text(s, 6.88, 5.20, 5.70, 1.60, [P(r, after=4) for r in right_refs], size=9, color=GREY, line=1.28, name="refs_right")
    footer(s, 10)
    notes(s, "收尾讲三点：结构可精确复现，数值复现有边界，误差图样与评估口径决定结论。"
             "偏置修正没有免费午餐，D1 不做 DC 补偿时 PSNR 从 29.95 掉到 21.09 dB；ADP 口径下 OVL 胜过最快的 TK9。"
             "局限和下一步也列在这里，参考文献在下方两栏，欢迎提问。")

SLIDES = [s07_paper2_repro, s08_paper2_findings, s09_comparison, s10_conclusions]
