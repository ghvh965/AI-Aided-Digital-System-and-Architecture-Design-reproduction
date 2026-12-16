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
    s = new_slide(prs)
    header(s, "06 — PAPER 2 · 复现", "压缩器与 RTL 精确，乘法器 MED 偏高 +18.7%")

    # left — golden-gate table
    label(s, ML, 1.62, 6.35, "误差黄金门：压缩器精确，乘法器 MED 部分匹配")
    rows = [
        [P("检查项", color=GREY), P("论文", color=GREY), P("本复现", color=GREY), P("判定", color=GREY)],
        ["Table 1/6", "48/128；8 个 NEDC", "完全一致；NEDC 0.08125；全部低估", P("精确", color=IKB, bold=True)],
        ["D1 / D2 ER", "66.9% / 94.5%", "66.954% / 94.446%", P("数值匹配", color=IKB, bold=True)],
        ["D1 MED / NED", "297.9 / 4.58e-3", "353.70 / 5.44e-3（+18.7%）", P("不匹配", color=INK, bold=True)],
        ["D2 MED / NED", "409.7 / 6.30e-3", "428.53 / 6.59e-3（+4.6%）", P("不匹配", color=INK, bold=True)],
        ["RTL 穷举", "—", [P("65,536 向量：Xcelium 15/15、VCS 3/3 PASS"), P("（15 个 RTL 设计 = 14 近似 + Dadda）")],
         P("通过", color=IKB, bold=True)],
    ]
    table(s, ML, 1.92, [1.02, 1.45, 2.84, 1.04], [0.30, 0.30, 0.30, 0.30, 0.30, 0.46], rows,
          size=9.5, head_size=9.5, head_color=GREY, line=1.14, pad_l=0.06, pad_r=0.06,
          name="golden_gate_table")

    # left — sweeps and verdict
    rule(s, ML, 4.04, 6.35, RULE, 0.75)
    label(s, ML, 4.14, 6.35, "扫描与断言：趋势全部复现")
    add_text(s, ML, 4.40, 6.35, 1.35, [
        P("• PDAEP 最小在 4 个精确部件：3.97（论文 74.43，论文标度）；5 个起回升。", after=3),
        P("• 第 5 个部件：MED 353.7 → 500.9（+41.6%）；RCA 6→4 格，延迟 1.121 → 0.914 ns。", after=3),
        P("• 截断 k=1..7：MED 354.1 → 544.5 严格递增；PDAP 10.77 → 2.37 严格递减。", after=3),
        P("• D2（k=6）：MED 428.5（1.21×D1；论文 1.375×）；PDAP/D1 ≈ 0.371（论文 0.361）。"),
    ], size=10.5, color=GREY, line=1.26, name="sweeps")
    rule(s, ML, 5.88, 6.35, RULE, 0.75)
    add_text(s, ML, 5.98, 6.35, 0.7, [
        P("结论：压缩器 / RTL / 综合趋势全部复现；Table 4 仅 ER 数值匹配", after=1),
        P("（分配间跨度 5–6 pp，非强证据），MED 偏高 +18.7% / +4.6%；", after=1),
        P("本流程 PDAEP 最小移到 k=7，论文选 k=6。"),
    ], size=10.5, color=INK, line=1.26, name="verdict")

    # right — synthesis ratios table
    label(s, 7.45, 1.62, 5.133, "Genus GPDK045 综合：相对 Dadda 的比值")
    rows2 = [
        [P("设计", color=GREY), P("延迟", color=GREY), P("面积", color=GREY), P("功耗", color=GREY)],
        [PR([("D1 本复现", {"color": IKB})]), "−30.5%", "−11.4%", "−5.8%"],
        [PR([("D1 论文", {"color": GREY})]), "−32.5%", "−24.4%", "−35.8%"],
        [PR([("D2 本复现", {"color": IKB})]), "−34.5%", "−45.1%", "−40.2%"],
        [PR([("D2 论文", {"color": GREY})]), "−36.5%", "−52.7%", "−60.6%"],
    ]
    table(s, 7.45, 1.92, [1.55, 1.20, 1.20, 1.183], [0.30, 0.30, 0.30, 0.30, 0.30], rows2,
          size=10, head_size=10, head_color=GREY, line=1.16,
          aligns=[PP_ALIGN.LEFT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT],
          name="ppa_table")
    add_text(s, 7.45, 3.76, 5.133, 0.36,
             "GPDK045 typical 1.2 V vs 论文 DC 45 nm 1 V；排序 D2 < D1 < Dadda 一致，延迟比例接近；"
             "面积 / 功耗降幅小于论文（无向量默认活动度）。",
             size=9.5, color=GREY, line=1.24, name="ppa_note")

    # right — sweep figure
    _, ph = picture(s, ASSETS / "fig8_sweep.png", 7.45, 4.20, w=4.15)
    caption(s, 7.45, 4.20 + ph + 0.05, 4.30,
            "图｜Fig. 8(a)–(g) 精确部件扫描复现；Dadda 基线 0 mismatch，RTL 与 Python 黄金逐位一致。",
            size=9, h=0.32)
    footer(s, 7)
    notes(s, "复现结果分两半：压缩器真值表和 RTL 穷举完全对齐，15 个 RTL 设计全部通过，ER 66.954% 和 94.446% 也对上了；但 MED 偏高 18.7% 和 4.6%，只能判定部分匹配。"
             "右侧综合比值与论文同序，降幅小于论文，主要因为没有向量活动度。"
             "扫描趋势都复现：PDAEP 最小值在 4 个精确部件，第 5 个部件 MED 跳升 41.6%。")


# ---------------------------------------------------------------- slide 08 --
def s08_paper2_findings(prs):
    s = new_slide(prs)
    header(s, "07 — PAPER 2 · 应用与新发现", "误差单边低估：核加权 MED 与图像质量相关性最强")

    # left — image sharpening table + note
    label(s, ML, 1.62, 6.85, "图像锐化 ｜ Table 5 对照（6 张互异替代图 384×284）")
    rows = [
        [P("方法", color=GREY), P("论文 Table 5", color=GREY), P("本复现（6 互异图）", color=GREY), P("5 图均值*", color=GREY)],
        [PR([("Design #1", {"color": IKB})]), "28.29 dB / 0.9469", "29.95 dB / 0.9686", "27.92 dB"],
        [PR([("Design #2", {"color": IKB})]), "22.47 dB / 0.8929", "24.19 dB / 0.9273", "23.36 dB"],
    ]
    table(s, ML, 1.92, [1.20, 1.75, 2.25, 1.65], [0.30, 0.34, 0.34], rows,
          size=10.5, head_size=10, head_color=GREY, line=1.16, pad_l=0.10, pad_r=0.08,
          name="image_table")
    add_text(s, ML, 2.98, 6.85, 0.36,
             "S = I + 1.5(I − B)（5×5 高斯核，和 273）；*去掉 hubble。6 张替代图两两互异："
             "astronaut / coffee / chelsea / rocket / stereo_motorcycle / hubble_deep_field。",
             size=9.5, color=GREY, line=1.24, name="sharp_note")

    # left — three numbered findings separated by hairlines
    blocks = [
        ("a", "单边低估与常值偏置：14 个近似变体 100% 低估", [
            P("14 个近似变体（+ 精确 Dadda 参照）100% 只低估；b=median(ED) 附近：", after=1),
            P("MED 降 D1 −9.6%（353.7→319.7）/ D2 −25.0%，ER 升至 86.5% / 99.7%；", after=1),
            P("D1 无 DC 补偿 PSNR 29.95→21.09 dB，补偿后无净收益。"),
        ]),
        ("b", "核加权 MED 与图像 PSNR 相关性最强（n=14 近似变体）", [
            P("核加权 MED Spearman −0.824（p=0.0003），强于全局 MED/NED −0.675（p=0.0081）、ER −0.248（p=0.392）、MED_small_0_41 −0.064 与 MaxED +0.586。", after=1),
            P("D1/D2 在 ≤41 的 MED 差 2.7×，PSNR 29.95 vs 24.19 dB。"),
        ]),
        ("c", "PP 分配敏感性：图未规定 A_iB_j→点，MED 无法与 ER 同时复现",
         "按行序分配 ER 数值匹配 66.95% / 94.45%（分配间跨度 5–6 pp，非强证据）；8192 种掩码下 D1 MED 280–354；"
         "已实现脚本系统搜索（含 9534 唯一两交换）+ 独立复核均未找到同时匹配 D1+D2 的分配（随机分配下 D2−D1 仅 74.8–79.4，论文 111.8）。"),
    ]
    ys = [3.46, 4.50, 5.54]
    for (letter, head, body), y in zip(blocks, ys):
        rule(s, ML, y, 6.85, RULE, 0.75)
        add_text(s, ML, y + 0.06, 0.36, 0.42, letter, size=24, color=IKB, font=FONT_LAT, bold=True, line=1.0)
        add_text(s, ML + 0.42, y + 0.09, 6.43, 0.26, head, size=12, color=INK, bold=True)
        add_text(s, ML + 0.42, y + 0.36, 6.43, 0.66, body, size=10.5, color=GREY, line=1.22)

    # right — one exhibit: PSNR / SSIM by variant
    label(s, 7.95, 1.62, 4.633, "图 ｜ 14 个近似变体 × 6 张互异替代图")
    _, ph = picture(s, ASSETS / "fig_image_psnr_ssim.png", 7.95, 1.92, w=4.633)
    caption(s, 7.95, 1.92 + ph + 0.05, 4.633,
            "图｜14 个近似变体在 6 张互异替代图上的平均 PSNR / SSIM（红 D1、橙 D2；精确 Dadda 参考未画入）。",
            size=9.5, h=0.36)
    kpi(s, 7.95, 4.40, 4.633, "−0.824",
        "核加权 MED 与 PSNR 的 Spearman ρ（n=14，p=0.0003）；全局 MED −0.675 · ER −0.248 · MaxED +0.586。",
        vsize=60, lsize=11, lh=0.44)
    rule(s, 7.95, 6.00, 4.633, RULE, 0.75)
    add_text(s, 7.95, 6.10, 4.633, 0.5,
             "D2 在 ≤41 的 MED 相对误差 26.3%（D1 为 9.8%）：小操作数误差被高斯核系数放大。",
             size=10.5, color=GREY, line=1.26)
    footer(s, 8)
    notes(s, "应用侧我们换成 6 张两两互异的替代图：D1 29.95 dB、D2 24.19 dB，比论文的 28.29 和 22.47 更好看，但不是同一图像集，只能当趋势。"
             "三个新发现：14 个近似变体 100% 只低估；核加权 MED 与 PSNR 的 Spearman 相关 −0.824，明显强于全局 MED 和 ER；"
             "PP 分配不唯一，ER 即便对上了，MED 也无法同时复现，靠 9534 个两交换搜索也没找到。")


# ---------------------------------------------------------------- slide 09 --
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
         [P("压缩器 / ER / RTL 精确；Table 4 MED +18.7% / +4.6%；"), P("PPA 仅比比例。")]],
        ["关键结果与新发现",
         [P("lab2_2 白盒闭式复算（非独立预测）逐项解释 9/9 周期；"),
          P("naive 下界低估 −5.26%~−60.0%；"),
          P("ADP 选 OVL 10.04M vs 最快 TK9 14.26M")],
         [P("14 个近似变体全部只低估；核加权 MED 与 PSNR 相关最强"),
          P("（−0.824，p=0.0003）；PP 分配无法同时复现 Table 4")]],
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
    header(s, "09 — 结论与文献 · CONCLUSIONS", "结论：结构可精确复现，数值复现有边界，工具即裁判")
    cols = [
        ("01", "结构可精确复现",
         "MAESTRO Fig. 4/5/6 与 Karimi 压缩器 / ER / RTL 均对齐；MAC 守恒（inv=1.000）与 14 个近似变体 100% 单边低估是最好的实现自检。"),
        ("02", "数值复现有边界", [
            P("公式、常数、PP 连线、综合条件缺失时，只能诚实报告趋势与差异：", after=1),
            P("复用 2.0× vs 5.8×、filter 0.028× vs 15.17×、", after=1),
            P("MED +18.7% / +4.6%，不硬凑论文数字。"),
        ]),
        ("03", "误差图样与口径决定结论", [
            P("核加权 MED 与 PSNR 的 Spearman −0.824（p=0.0003）最强，优于全局 MED −0.675、ER −0.248；", after=1),
            P("ADP 选 OVL（10.04M）而非最快 TK9（14.26M）；偏置修正无免费午餐（29.95 → 21.09 dB）。"),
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
