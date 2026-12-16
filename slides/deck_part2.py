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
    header(s, "04 — PAPER 1 · 差异与 LAB2", "复用与自适应存在缺口，lab2 白盒复算给出可解释的 9/9")

    # left — honest comparison table
    rows = [
        [P("项目", color=GREY), P("论文", color=GREY), P("本复现", color=GREY), P("判定", color=GREY)],
        ["Tier-0 结构", "Fig. 4/5/6、Table 1/2",
         [P("4 步 / 72 MAC；A–F 一致；"), P("15,552 MAC、36 项全一致")],
         P("精确", color=IKB, bold=True)],
        ["趋势吻合", [P("晚层 C-P 能量最高、"), P("L2 主导；YX-P 带宽前二")],
         "C-P 17.4 vs 5.6–7.4（L2 0.69）；YX-P 3/5 层 bw_req 最高；adaptive 同向",
         P("一致", color=IKB, bold=True)],
        ["早层复用", "YR-P/KC-P：激活 5.8×、filter 15.17×", "激活 2.0×；反向 filter 0.028×",
         P("部分 / 不一致", color=INK, bold=True)],
        ["晚层复用", "YR-P 与 KC-P 差 <11%", "激活 +100%、filter −91.7%", P("不一致", color=INK, bold=True)],
        ["自适应", "runtime −37%、能量 −10%", "runtime −13.0%、能量 −12.1%",
         P("方向一致", color=IKB, bold=True)],
        ["差异原因", "缺公式、常数、tile 尺寸与跨簇多播", "按文字定义 + 显式假设；不硬凑 5.8× 等数值",
         P("缺口", color=INK, bold=True)],
    ]
    table(s, ML, 1.66, [0.90, 1.88, 2.54, 0.73], [0.28, 0.46, 0.46, 0.46, 0.40, 0.40, 0.46], rows,
          size=9.5, head_size=9.5, head_color=GREY, line=1.14, pad_l=0.08, pad_r=0.06, name="compare_table")
    add_text(s, ML, 4.76, 6.05, 0.3, "差异来自定义与缺失参数，不是实现误差", size=13.5, color=INK, bold=True)
    add_text(s, ML, 5.10, 6.05, 0.95, [
        P("晚层：YR-P 每有效簇仅 1 行 Y'，权重复用 12；KC-P 为 144（论文读图 ~150）。", after=2),
        P("早层：KC-P 仅 3 PE 活跃但权重跨整层 → 12544；YR-P 仅 348（开多播仍非 15.17×）。", after=2),
        P("Fig. 11 的复用定义 / 分块 Sz 与 fetch 口径未明，无法唯一还原；不硬凑数值。"),
    ], size=10.5, color=GREY, line=1.26)

    # right — two stacked exhibits + lab2_2 numbers
    _, ph1 = picture(s, ASSETS / "fig_lab2_pred_vs_measured.png", 7.05, 1.68, w=1.95)
    caption(s, 7.05, 1.68 + ph1 + 0.05, 1.95, [P("图｜闭式复算 vs 实测周期"), P("（9 配置，log–log）")],
            size=9, h=0.34)
    _, ph2 = picture(s, ASSETS / "fig_lab2_pareto.png", 9.20, 1.68, w=3.383)
    caption(s, 9.20, 1.68 + ph2 + 0.05, 3.383, "图｜面积–周期 Pareto 前沿（8 配置）与每帧 ADP。", size=9, h=0.32)
    label(s, 7.05, 3.84, 5.533, "LAB2_2 ｜ 白盒闭式交叉核对（非独立预测）")
    kpi(s, 7.05, 4.10, 1.75, "9/9", [P("逐项解释 9 组实测周期"), P("0% 偏差为构造性")], vsize=30, lsize=9, lh=0.46)
    kpi(s, 8.90, 4.10, 1.75, "−30.6%", [P("naive 峰值下界平均低估"), P("（−5.26% … −60.0%）")], vsize=30, lsize=9, lh=0.46)
    kpi(s, 10.75, 4.10, 1.75, "10.04M", [P("OVL 最低 ADP；"), P("最快 TK9 为 14.26M")], vsize=30, lsize=9, lh=0.46)
    add_text(s, 7.05, 5.14, 5.533, 0.95, [
        P("白盒闭式由 RTL FSM 语义导出：9/9 周期由 masked lanes / 分组 occupancy + EMIT drain 解释；并行度越高 naive 越低估。", after=3),
        P("ADP = area × cycles：OVL 303 拍 · 33,151 µm² · slack 0.023 ns；TK9 150 拍 · 95,090 µm² · slack 0.000 ns；Pareto 前沿 8 个配置 → 纯能量偏 TK9，面积感知选 OVL。", after=3),
        P("固定层 IN 5×6×2 → OUT 5×6（90 输出，1620 MAC）；9 组 RTL / Genus 快照。"),
    ], size=9.5, color=GREY, line=1.22)

    # bottom statement band
    rect(s, 0, 6.24, SW, 0.52, fill=INK)
    add_text(s, ML, 6.37, CW, 0.28,
             "不硬凑论文数字：复用 2.0× vs 5.8× ｜ filter 0.028× vs 15.17× ｜ 晚层 ±100% vs <11% ｜ 自适应 −13.0% / −12.1% vs −37% / −10%",
             size=13, color=WHITE)
    footer(s, 5)
    notes(s, "和论文逐条对照，趋势方向一致，但早层复用只有激活 2.0 倍、filter 反而 0.028 倍，晚层偏差 ±100%，自适应降幅也小于论文，我们没有硬凑数字。"
             "右侧 lab2 是另一个问题：白盒闭式由 RTL FSM 语义导出，9/9 周期都能解释，但这是构造性的，不是独立预测。"
             "naive 下界平均低估 30.6%，面积感知 ADP 最低是 OVL 10.04M，而不是最快的 TK9 14.26M。")


# ---------------------------------------------------------------- slide 06 --
def s06_paper2_review(prs):
    s = new_slide(prs)
    header(s, "05 — PAPER 2 · REVIEW", "Karimi 用多列非精确压缩器造出两级 8×8 近似乘法器")

    # left — core unit with giant KPIs
    label(s, ML, 1.62, 4.05, "01 ｜ 核心单元 · 多列 3,3:2 非精确压缩器")
    add_text(s, ML, 1.92, 4.05, 1.05, "48/128", size=64, color=IKB, font=FONT_LAT, line=1.0)
    add_text(s, ML, 2.98, 4.05, 0.45, "7 输入 / 128 模式中 48 个出错；ED ∈ {−2, −4}，MEDC 13/16，均低估。",
             size=11, color=GREY, line=1.24)
    add_text(s, ML, 3.46, 4.05, 0.68, "0.08125", size=40, color=IKB, font=FONT_LAT, line=1.0)
    add_text(s, ML, 4.14, 4.05, 0.24, "NEDC 精确匹配；全部低估。", size=11, color=GREY)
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
    add_text(s, ML, 5.82, 4.05, 0.2, "7 个派生压缩器（Table 6；全部只低估）", size=10.5, color=INK, bold=True)
    add_text(s, ML, 6.04, 4.05, 0.62, [
        P("3,3:2 去 Cin · 3,2:2 去 Cin · 2,3:2 · 2,2:2", after=1),
        P("1,3:2 · 1,2:2 · 1,2:2 去 Cin", after=1),
        P("8 个 NEDC 全中（0.03125–0.13542）；100% 只低估。"),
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
