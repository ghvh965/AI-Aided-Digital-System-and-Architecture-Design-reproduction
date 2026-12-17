# -*- coding: utf-8 -*-
"""Deck part 2 — slides 04 (Paper 1 reproduction), 05 (Paper 1 vs paper + lab2), 06 (Paper 2 review)."""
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


# ---------------------------------------------------------------- slide 04 --
def s04_paper1_repro(prs):
    s = new_slide(prs)
    header(s, "03 — PAPER 1 · 复现", "maestro_lite 精确复现结构，趋势部分一致")

    # left — exhibit figure + caption + explicit assumptions
    label(s, ML, 1.62, 6.6, "TIER-0 结构复现：Fig. 4 / 5 / 6 与 Table 3")
    _, ph = picture(s, ASSETS / "fig_reuse_factors.png", ML, 1.94, w=6.6)
    caption(s, ML, 1.94 + ph + 0.06, 6.6,
            "图｜maestro_lite 复用因子：5 种 dataflow × 5 个 layer 的激活 / filter 复用（对数坐标，模型结果）；与论文 Fig. 11 仅作趋势对照。",
            h=0.32)
    rule(s, ML, 4.76, 6.6, RULE, 0.75)
    label(s, ML, 4.86, 6.6, "评估模型（Tier-1/2）与显式假设", size=10.5)
    add_text(s, ML, 5.10, 6.6, 1.2, [
        P("• 从零实现：directive 解析 + 字面枚举 / 因子化求值 + 能量 / 带宽模型；未用官方源码。", after=3),
        P("• 配置：256 PE · 32 GBps · 16-bit；层形状、tile 尺寸、能量常数、延迟公式均标 ASSUMED。", after=3),
        P("• 输出：25 组评估（5×5）· dataflow_eval.csv · trend_comparison.json · lab2_validation.csv。"),
    ], size=10.5, color=GREY, line=1.28)

    # right — 2x2 KPI grid
    x1, x2, cw2 = 7.75, 10.233, 2.35
    kpi(s, x1, 1.66, cw2, "72", [P("MAC，4 步；与 Fig. 4(e) 一致"), P("x'=12、S=6")], vsize=44, lh=0.46)
    kpi(s, x2, 1.66, cw2, "6/6", "Fig. 5：A–F 六种 dataflow 时空复用分类全部一致", vsize=44, lh=0.46)
    rule(s, 7.75, 2.96, 4.833, RULE, 0.75)
    kpi(s, x1, 3.08, cw2, "15,552", "Fig. 6(d) 36/36 项核对全一致；MAC 不变量成立", vsize=44, lh=0.46)
    kpi(s, x2, 3.08, cw2, "14/14", "测试通过；run_all.py 3.4 s", vsize=44, lh=0.46)
    rule(s, 7.75, 4.38, 4.833, RULE, 0.75)
    add_text(s, 7.75, 4.52, 4.833, 1.95, [
        P("Tier-0 判定：确定性枚举，不依赖能量 / 延迟假设。", size=12, color=INK, bold=True, after=6),
        P("• Table 3 MAC 守恒 N·K·C·Y'·X'·R·S：5 dataflow × 5 layer 全部 inv=1.000。", after=4),
        P("• Fig. 6(d) 含 Cluster 1、t=1、X'=2；与 loop nest x'=x−s 差异已披露。", after=4),
        P("• Tier-1/2 的 25 组评估（5×5）仅作趋势对照，绝对数值不宣称复现。"),
    ], size=11, color=GREY, line=1.3)
    footer(s, 4)
    notes(s, "这一页是确定性复现：Fig. 4 四步 72 MAC、Fig. 5 的 A–F 全部一致、Fig. 6 15,552 MAC 且 36 项核对全中，MAC 守恒全部为 1.000。"
             "Tier-1/2 的 25 组评估只做趋势对照，配置与常数都显式标了假设。"
             "重点强调：这一层不依赖能量或延迟假设，所以可以宣称精确复现。")


# ---------------------------------------------------------------- slide 05 --
def s05_paper1_diff(prs):
    s = new_slide(prs)
    header(s, "04  /  MAESTRO    论文对照与卷积实验", "自适应策略降低了运行时间和能耗，降幅与论文有差异", title_size=26)
    label(s, ML, 1.65, 5.7, "数据流对照", size=13)
    rows=[["比较指标","原论文","本次复现"],["早层激活复用比","5.8×","2.0×"],["早层权重复用比","15.17×","0.028×"],["自适应运行时间","−37%","−13.0%"],["自适应能耗","−10%","−12.1%"]]
    table(s, ML, 2.09, [2.62,1.45,1.49], [0.46]*5, rows, size=13,head_color=GREY,name="compare_table")
    add_text(s, ML, 4.64, 5.57, 0.86, "复用比按 YR-P / KC-P 计算。早层权重复用的方向与论文相反，分块尺寸和跨簇多播假设会影响结果。",size=13,line=1.35,color=GREY)
    label(s, 6.71, 1.65, 5.9, "Lab 2 卷积核的面积与周期",size=13)
    picture(s, ASSETS / "fig_lab2_pareto.png", 6.71, 2.03, w=5.82)
    add_text(s,6.71,4.68,5.87,0.96,"按 RTL 状态机白盒复算，9/9 组周期与实测一致。仅按峰值吞吐量估算，周期平均低估 30.6%。",size=13,line=1.35,color=GREY)
    rule(s,ML,5.79,CW,RULE,0.9)
    add_text(s,ML,6.02,CW,0.41,"TK9 最快（150 拍），OVL 的面积与周期乘积最低（10.04M，TK9 为 14.26M）。",size=16,bold=True,color=IKB)
    add_text(s,ML,6.48,CW,0.29,"这项白盒复算不构成独立预测。实验没有测量单帧能量，无法据此判断哪种配置最节能。",size=12,color=GREY)
    footer(s,5)
    notes(s,"自适应运行时间的降幅小于论文，能耗降幅略大。晚层激活复用差 100%，权重复用差 −91.7%，未复现论文小于 11% 的差距。右侧单独分析 Lab 2 的 9 个配置，OVL 用 303 拍完成一帧，面积 33,151 平方微米。TK9 只需 150 拍，面积约 95,090 平方微米。ADP 为面积乘以周期数。数据见 maestro_lite/results/dataflow_eval.json 和 lab2_validation.csv。")

def s06_paper2_review(prs):
    s = new_slide(prs)
    header(s, "05 — PAPER 2 · REVIEW", "Karimi 用多列非精确压缩器造出两级 8×8 近似乘法器")

    # left — core unit with giant KPIs
    label(s, ML, 1.62, 4.05, "01 ｜ 核心单元 · 多列 3,3:2 非精确压缩器")
    add_text(s, ML, 1.92, 4.05, 1.05, "48/128", size=64, color=IKB, font=FONT_LAT, line=1.0)
    add_text(s, ML, 2.98, 4.05, 0.45, "7 输入 / 128 模式中 48 个出错；非零 ED 为 −2 或 −4，MEDC 13/16，均低估。",
             size=11, color=GREY, line=1.24)
    add_text(s, ML, 3.46, 4.05, 0.68, "0.08125", size=40, color=IKB, font=FONT_LAT, line=1.0)
    add_text(s, ML, 4.14, 4.05, 0.24, "NEDC 精确匹配；无过估计。", size=11, color=GREY)
    add_text(s, ML, 4.48, 4.05, 0.65, [
        P("低列 a1–a3（2^k）+ 高列 b1–b3（2^(k+1)）+ Cin；", after=1),
        P("近似归约级以可控误差换延迟 / 面积 / 功耗，", after=1),
        P("即关键路径与门数主体。"),
    ], size=10.5, color=INK, line=1.2)
    add_text(s, ML, 5.22, 4.05, 0.42, [
        P("Sum = s_a ⊕ Cin · Carry = s_b ∨ c_a ∨ (s_a ∧ Cin)", size=10, after=2),
        P("Cout = c_b", size=10),
    ], color=INK, line=1.18)
    rule(s, ML, 5.74, 4.05, RULE, 0.75)
    add_text(s, ML, 5.82, 4.05, 0.2, "7 个派生压缩器（Table 6；无过估计）", size=10.5, color=INK, bold=True)
    add_text(s, ML, 6.04, 4.05, 0.62, [
        P("3,3:2 去 Cin · 3,2:2 去 Cin · 2,3:2 · 2,2:2", after=1),
        P("1,3:2 · 1,2:2 · 1,2:2 去 Cin", after=1),
        P("8 个 NEDC 全中（0.03125–0.13542）；未见过估计。"),
    ], size=9.5, color=GREY, line=1.2)
    vrule(s, 5.05, 1.62, 4.98)

    # right top — claims table
    label(s, 5.32, 1.62, 7.263, "02 ｜ 论文主张（Table 3 / 4 / 5）")
    rows = [
        [P("项目", color=GREY), P("Design #1", color=INK), P("Design #2", color=INK)],
        ["相对 Dadda（延迟 / 面积 / 功耗）", "−32.5% / −24.4% / −35.8%", "−36.5% / −52.7% / −60.6%"],
        ["误差（Table 4）", "MED 297.9 · ER 66.9%", "MED 409.7 · ER 94.5%"],
        ["图像锐化（Table 5）", "28.29 dB / 0.9469", "22.47 dB / 0.8929"],
    ]
    table(s, 5.32, 1.90, [1.76, 2.76, 2.743], [0.32, 0.50, 0.32, 0.32], rows,
          size=10, head_size=10.5, head_color=GREY, line=1.16, name="claims_table")

    # right middle — the two designs
    label(s, 5.32, 3.56, 7.263, "03 ｜ 两个设计：两级 8×8 无符号近似乘法器")
    add_text(s, 5.32, 3.86, 3.50, 1.35, [
        P("DESIGN #1 ｜ Fig. 8(d) ｜ PDAEP 最优", size=10, color=IKB, bold=True, spc=0.8, after=4),
        P("• 4 个精确组件 + 7 个非精确盒 + 辅助 HA@3；两级归约", size=10, color=GREY, line=1.24, after=3),
        P("• Stage 1：7 个非精确盒；精确链 4:2@10 → 4:2@11 → 4:2(3PP)@12 → FA@13", size=10, color=GREY, line=1.24, after=3),
        P("• Stage 2：4 个非精确盒——(2,1) 3,2:2 + (4,3)/(6,5)/(8,7) 3,3:2 级联 + 6-bit RCA（列 9..14）", size=10, color=GREY, line=1.24),
    ])
    add_text(s, 9.08, 3.86, 3.50, 1.35, [
        P("DESIGN #2 ｜ Fig. 10(f) ｜ 截断 k = 6", size=10, color=IKB, bold=True, spc=0.8, after=4),
        P("• 在 D1 上截断 6 个最低列（k=6，删 21 个 PP）", size=10, color=GREY, line=1.24, after=3),
        P("• Stage 1：新增精确 FA@7，替换 (7,6)/(6,5)/(5,4) 盒", size=10, color=GREY, line=1.24, after=3),
        P("• Stage 2：仅剩 1 个 3,3:2 盒 + 行波加法器；以 MED–PDAP 折中选 k=6", size=10, color=GREY, line=1.24),
    ])

    # right bottom — critique
    rule(s, 5.32, 5.38, 7.263, RULE, 0.75)
    label(s, 5.32, 5.48, 7.263, "04 ｜ 批判性点评")
    add_text(s, 5.32, 5.74, 7.263, 0.7, [
        P("• 结构靠反推：D1 / D2 仅点图，无连接表、Cin 级联与 4:2 布尔式。", after=3),
        P("• 口径 / 条件缺失：ED 符号与式 (3) 相反、PDAP 标度小 10⁶、ER 无公式；综合与图像条件未给。", after=3),
        P("• 反例：[13] NED 18.3e-3 劣于 D2，PSNR 31.86 vs 22.47 dB。"),
    ], size=10.5, color=GREY, line=1.26)
    footer(s, 6)
    notes(s, "第二篇论文从电路层切入：核心是一个 7 输入、128 模式里错 48 个的多列 3,3:2 压缩器，NEDC 恰为 0.08125，所有误差都只低估。"
             "作者再派生 7 个压缩器，并用它们拼出两个两级 8×8 近似乘法器。"
             "点评集中在：设计只给了点图、缺连接表和 Cin 级联细节，误差指标的口径和综合、图像条件也没交代清楚。")

SLIDES = [s04_paper1_repro, s05_paper1_diff, s06_paper2_review]
