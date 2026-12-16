# -*- coding: utf-8 -*-
"""Deck part 1 — slides 01 (cover), 02 (agenda / workflow), 03 (Paper 1 review)."""
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from swiss_common import (
    IKB, INK, GREY, RULE, WHITE, PAPER, IKB_TINT, FONT_LAT, FONT_CJK,
    ML, MR, CW, RIGHT, SW, SH,
    new_slide, header, footer, label, caption, kpi, notes, add_text, rule, vrule, rect, P, PR,
)


# ---------------------------------------------------------------- slide 01 --
def s01_cover(prs):
    s = new_slide(prs, bg=IKB)
    add_text(s, ML, 0.60, 6.0, 0.2, "PAPER REVIEW × AI REPRODUCTION", size=10.5, color=WHITE, spc=1.8)
    add_text(s, 7.0, 0.60, RIGHT - 7.0, 0.2, "第 12 组 · 2026-12-16", size=10.5, color=WHITE,
             spc=1.4, align=PP_ALIGN.RIGHT)
    rule(s, ML, 1.02, CW, WHITE, 0.75)
    vrule(s, 7.95, 1.02, 5.40, WHITE, 0.75)
    # oversized tone-on-tone "12" watermark on the right panel
    add_text(s, 7.75, 1.50, 4.833, 4.41, "12", size=280, color=IKB_TINT, bold=True, font=FONT_LAT,
             align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.BOTTOM, line=0.9, name="watermark")
    add_text(s, ML, 1.64, 7.0, 1.80,
             [P("数字电路与芯片架构论文", line=1.12), P("review 与 AI 复现", line=1.12)],
             size=42, color=WHITE, bold=True, name="cover_title")
    rule(s, ML, 3.60, 6.65, WHITE, 0.75)
    add_text(s, ML, 3.78, 6.8, 0.22, "01 ｜ MAESTRO（MICRO 2019）", size=11, color=WHITE, bold=True, spc=1.2)
    add_text(s, ML, 4.00, 6.8, 0.3, "DNN 数据流统一表示；复用 / 性能 / 成本解析模型 + DSE", size=14, color=WHITE)
    add_text(s, ML, 4.44, 6.8, 0.22, "02 ｜ Karimi et al.（IJCTA 2023）", size=11, color=WHITE, bold=True, spc=1.2)
    add_text(s, ML, 4.66, 6.8, 0.3, "多列非精确压缩器 + 两级 8×8 近似乘法器 + 图像锐化", size=14, color=WHITE)
    add_text(s, ML, 5.28, 6.9, 0.34, "结构可精确复现 · 数值复现有边界 · 工具即裁判", size=16.5, color=WHITE, bold=True)
    add_text(s, ML, 6.32, 1.15, 0.32, "第 12 组", size=18, color=WHITE, bold=True)
    add_text(s, 1.98, 6.37, 1.8, 0.28, "2026-12-16", size=14, color=WHITE)
    add_text(s, ML, 6.78, 8.6, 0.2,
             "仓库 github.com/ghvh965/AI-Aided-Digital-System-and-Architecture-Design-reproduction",
             size=9.5, color=WHITE)
    footer(s, 1, dark=True)
    notes(s, "开场先说明这是一次论文 review 与 AI 复现的合并汇报：论文一 MAESTRO 在体系结构层，论文二 Karimi 等在电路层。"
             "三句话定调——结构可以精确复现，数值复现有边界，工具输出才是裁判。全程 10 页，约 10 分钟。")


# ---------------------------------------------------------------- slide 02 --
def s02_agenda(prs):
    s = new_slide(prs)
    header(s, "01 — 选题与流程", "四步看懂本次 review 与复现的范围与方法")
    xs = [ML + i * 3.046 for i in range(4)]
    bw = 2.696
    nums = ["01", "02", "03", "04"]
    heads = ["选题｜两篇论文", "AI 复现流程", "仓库布局", "工具与环境"]
    for x, n, hd in zip(xs, nums, heads):
        rule(s, x, 1.68, bw, INK, 1.25)
        add_text(s, x, 1.80, bw, 0.55, n, size=36, color=IKB, font=FONT_LAT, line=1.0)
        add_text(s, x, 2.44, bw, 0.3, hd, size=16, color=INK, bold=True)

    BS, BL = 11.5, 1.32
    add_text(s, xs[0], 2.86, bw, 2.95, [
        P("MAESTRO（MICRO 2019）", size=11.5, color=INK, bold=True, after=1),
        P("体系结构层：DNN 数据流统一表示 + 复用 / 性能 / 成本解析模型；2018 arXiv → 2026 生态。",
          size=BS, color=GREY, line=BL, after=9),
        P("Karimi et al.（IJCTA 2023）", size=11.5, color=INK, bold=True, after=1),
        P("电路层：多列非精确压缩器 + 8×8 近似乘法器；贯通误差、PPA 综合与图像锐化。",
          size=BS, color=GREY, line=BL, after=2),
        P("2021 arXiv → 2023 期刊：压缩器族 + 两级设计空间搜索", size=10, color=GREY, line=1.25),
    ])

    steps = [
        ("规划   ", "读论文 + digest，定稿 spec / vPlan 与门限。"),
        ("生成   ", "独立 generator 写模型 / RTL / 图，不自审。"),
        ("工具裁判   ", "黄金模型穷举 · Xcelium / VCS 65,536 向量 · Genus。"),
        ("独立 reviewer   ", "分角色只读审计，逐条给证据与严重级。"),
        ("签核   ", "全新克隆核验门限，BLOCKER / MAJOR 清零。"),
    ]
    add_text(s, xs[1], 2.86, bw, 2.95,
             [PR([(a, {"color": IKB, "bold": True}), (b, {})], size=BS, color=GREY, line=BL,
                 after=5) for a, b in steps])

    add_text(s, xs[2], 2.86, bw, 2.95, [
        PR([("maestro_lite  ", {"bold": True, "color": INK, "font": FONT_LAT}),
            ("Python 数据流模型 + lab2 白盒复算", {})], size=BS, color=GREY, line=BL, after=6),
        PR([("karimi_mult  ", {"bold": True, "color": INK, "font": FONT_LAT}),
            ("RTL / 综合 / 图像 / 误差证据", {})], size=BS, color=GREY, line=BL, after=6),
        PR([("docs · research  ", {"bold": True, "color": INK, "font": FONT_LAT}),
            ("阅读报告、digest 与引用核查", {})], size=BS, color=GREY, line=BL, after=6),
        PR([("papers  ", {"bold": True, "color": INK, "font": FONT_LAT}),
            ("本地论文副本，不随仓库分发", {})], size=BS, color=GREY, line=BL, after=6),
        PR([("slides  ", {"bold": True, "color": INK, "font": FONT_LAT}),
            ("本汇报：脚本 / PPTX / 图", {})], size=BS, color=GREY, line=BL),
    ])

    add_text(s, xs[3], 2.86, bw, 2.95, [
        P("Python 3.14 · numpy / scipy / skimage / PyMuPDF", size=BS, color=INK, line=BL, after=6),
        P("Xcelium 21.09 · VCS Q-2020.03", size=BS, color=INK, line=BL, after=6),
        P("Genus 19.17 · GPDK045 typical 1.2 V", size=BS, color=INK, line=BL, after=6),
        P("python-pptx 生成 · PowerPoint COM 导出 PDF", size=BS, color=INK, line=BL, after=10),
        P("数据：假设显式标注 ASSUMED。", size=10.5, color=GREY, line=1.28),
    ])

    rule(s, ML, 6.20, CW, RULE, 0.75)
    add_text(s, ML, 6.38, CW, 0.32,
             "角色隔离：Planner 不写实现 · Generator 不自审 · Reviewer 不改产物；只认工具输出与可追溯证据。",
             size=15, color=INK)
    footer(s, 2)
    notes(s, "先用一页交代范围：两篇论文、五段复现流程、一个按证据分目录的仓库，以及本地 EDA 环境。"
             "流程上强调角色隔离：规划不写实现，生成不自审，reviewer 不改产物。"
             "后面的所有数字都来自这条流水线和落盘证据。")


# ---------------------------------------------------------------- slide 03 --
def s03_paper1_review(prs):
    s = new_slide(prs)
    header(s, "02 — PAPER 1 · REVIEW", "MAESTRO 以 data-centric 指令统一 DNN 数据流比较")

    # column 1 — problem + directives
    label(s, ML, 1.62, 3.4, "01 ｜ 问题与指令")
    add_text(s, ML, 1.94, 3.4, 1.05,
             "DNN 数据流难统一比较。论文用数据映射指令替代循环嵌套，统一描述调度、tiling 与映射。",
             size=14, line=1.32)
    add_text(s, ML, 3.04, 3.4, 0.2, "DATA-CENTRIC 指令集", size=9.5, color=GREY, bold=True, spc=1.2)
    add_text(s, ML, 3.28, 3.4, 0.95, [
        P("SpatialMap(size, offset)", size=13.5, after=4),
        P("TemporalMap(size, offset)", size=13.5, after=4),
        P("Cluster(k)", size=13.5),
    ], color=INK, line=1.2)
    rule(s, ML, 4.38, 3.4, RULE, 0.75)
    add_text(s, ML, 4.48, 3.4, 0.5, [
        P("指令参数 (size, offset, k) 表达调度与映射；", after=1),
        P("不再为每个 dataflow 手写循环嵌套。"),
    ], size=10.5, color=GREY, line=1.28)
    vrule(s, 4.36, 1.62, 3.22)

    # column 2 — engines + cost model
    label(s, 4.58, 1.62, 3.82, "02 ｜ 五个分析引擎与代价模型")
    add_text(s, 4.58, 1.94, 3.82, 1.15, [
        PR([("Tensor · Cluster · Reuse · Performance · Cost", {"bold": True, "color": INK}),
            ("：输出 Performance Report（runtime、NoC 带宽）与 Cost Report（活动次数、buffer 需求）；能量按 Cacti 28 nm 归一化到 MAC。", {})],
           size=12, color=GREY, line=1.28),
    ])
    add_text(s, 4.58, 3.10, 3.82, 0.2, "代价模型 · Fig. 8", size=10, color=INK, bold=True, spc=0.8)
    add_text(s, 4.58, 3.34, 3.82, 1.55,
             "迭代 cases = Init × Steady × Edge：逐 case 统计出现次数、num_psums、ingress / egress，累加为 L1/L2 访问与活动次数。"
             "runtime：Steady = max(ingress, egress, compute)（双缓冲），full-init 取三者之和；buffer = 2 × Max(...)；"
             "能量 = 活动次数 × Cacti 28 nm 基准，可替换为 Accelergy。",
             size=11, color=GREY, line=1.28)
    vrule(s, 8.61, 1.62, 3.22)

    # column 3 — critique
    label(s, 8.83, 1.62, 3.75, "03 ｜ 批判性点评")
    add_text(s, 8.83, 1.94, 3.75, 2.9, [
        PR([("可复现性｜", {"bold": True, "color": INK}),
            ("缺闭式 GetNumPSums / GetDelay；能量常数、层形状、tile 尺寸、NoC 延迟均未给，只能补假设。", {})],
           size=11.5, color=GREY, line=1.3, after=8),
        PR([("内部一致性｜", {"bold": True, "color": INK}),
            ("加速比 1029–4116× 与「10 ms vs 7.2–28.8 h」不自洽（约 25 s）；valid 四组和 0.87M vs 2.5M；62% throughput 方向存疑。", {})],
           size=11.5, color=GREY, line=1.3, after=8),
        PR([("验证面与边界｜", {"bold": True, "color": INK}),
            ("仅 MAERI RTL 与 Eyeriss 报告值两个对象，只验 runtime；DRAM、访问计数、buffer、能量未验证；面积 / 功耗依赖未公开的 28 nm 回归系数。", {})],
           size=11.5, color=GREY, line=1.3),
    ])

    # bottom KPI strip — headline numbers
    rule(s, ML, 5.04, CW, RULE, 0.75)
    label(s, ML, 5.14, 4.0, "论文头条数字")
    items = [
        (ML, 2.45, "90–95%", [P("accuracy vs RTL；"), P("平均绝对误差 3.9%")]),
        (3.30, 2.70, "1029–4116×", "快于等价 RTL 仿真"),
        (6.20, 3.00, "5.8× / 15.17×", [P("早层复用：激活 / filter；"), P("晚层差 <11%")]),
        (9.35, 3.233, "−37% / −10%", [P("自适应：runtime / 能量"), P("（论文报告值）")]),
    ]
    for x, w, val, cap in items:
        kpi(s, x, 5.40, w, val, cap, vsize=32, lh=0.46, lsize=10, cap_line=1.22)
    add_text(s, ML, 6.46, CW, 0.2,
             "NVDLA-like：2.16× 功耗 · 10.6× SRAM · 80% PE · 65% EDP · 62% throughput ｜ DSE：480M 搜索 / 2.5M 有效 / 0.17M 每秒",
             size=10.5, color=GREY)
    footer(s, 3)
    notes(s, "MAESTRO 的贡献是用数据映射指令替代循环嵌套，把调度、tiling 和映射统一成一套表示，再用五个引擎出性能与成本报告。"
             "头条数字很漂亮：90–95% 精度、1029–4116 倍加速、早层复用 5.8 倍与 15.17 倍。"
             "但点评要讲清楚：关键闭式与常数缺失，加速比和 10 ms 对 7.2–28.8 小时不自洽，验证面只覆盖 runtime。")

SLIDES = [s01_cover, s02_agenda, s03_paper1_review]
