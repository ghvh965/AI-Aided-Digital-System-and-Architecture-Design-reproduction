# 第 12 组 · 论文 review 与 AI 复现（slides）

## 交付物

| 文件 | 说明 |
|---|---|
| `Review_team12.pptx` | 主交付版本：10 页，16:9（13.333 × 7.5 in），Swiss / 学术克制风，可编辑，带逐页演讲者备注 |
| `Review_team12.pdf` | 由本机 Microsoft PowerPoint COM 导出，10 页 |
| `render/slide_01.png … slide_10.png` | 逐页渲染件（2000 × 1125），用于视觉 QA |
| `build_ppt_swiss.py` | python-pptx 生成入口（组装 `swiss_common.py` + `deck_part1/2/3.py`），带 `--export --strict` |
| `swiss_common.py`、`deck_part1.py`、`deck_part2.py`、`deck_part3.py` | 主题/网格/通用组件与 10 页版式（模块化，便于改单页） |
| `swiss_check.py` | 自动版式检查（溢出/越界/图片比例/页数/数字对照） |
| `export_pdf.ps1` | PowerPoint COM 导出脚本（PowerPoint 2021 / 16.0 验证通过） |
| `assets/` | 从 `maestro_lite/results/` 与 `karimi_mult/results/plots/` 复制的 6 张结果图 |
| `classic_card/` | 旧版卡片风 deck（同样 10 页、同内容、已通过数字与版式审查）留作对照 |
| `README.md` | 本说明 |

## 重新生成

依赖：Windows、Python 3.14（`python-pptx`、`Pillow`、`PyMuPDF`）、桌面版 Microsoft PowerPoint（用于 PDF 导出）。

```powershell
# 只生成 PPTX 并做自动检查；--strict 在有溢出/越界时非 0 退出
python slides\build_ppt_swiss.py --strict

# 一步完成：生成 -> PowerPoint COM 导出 PDF -> PyMuPDF 渲染 10 张 PNG
python slides\build_ppt_swiss.py --export --strict
```

说明：脚本内所有路径由 `__file__` 推导，不依赖当前工作目录或本机绝对路径；`assets/` 已随仓库提供。旧版卡片风可用 `python slides\classic_card\build_ppt.py --export --strict` 重建（在 `classic_card/` 目录下运行，资产在同一目录）。

## 为什么换了这一版（更像人做的）

原卡片风版本（`classic_card/`）已经通过内容与数字审查，但视觉上是典型“AI 生成模板”语言：圆角卡片、多色标签、色块提示、每页重复同一种版式。参考两个开源 PPT skill 项目的**设计规范文档**（只读规范、未导入或执行其代码）：

- `op7418/guizang-ppt-skill`（Swiss International Style 规则：纸白底 `#FAFAF8`、墨黑 `#0A0A0A`、单一 IKB 蓝 `#002FA7` 强调、严格网格、大字号对比、直线直角、无阴影渐变、无标题装饰线、页脚页码）。
- `caixinyu2017-star/xixi` 中的 `light-slides`（学术 deck 规则：行动式标题写成结论句、每页一个 exhibit、正文左对齐、结论页收尾不写 Thank You、逐页 speaker notes、配色 ≤3 色）。

新版按这些规则重写为 10 页 Swiss/学术克制风：封面 IKB 满版 + 超大标题；内容页白底细网格线、大号 KPI 数字、直线图框与极简表格；每页一个行动式标题、版式不重复；每页附 2–4 句演讲者备注；结论页以 Conclusions + References 收尾。事实与数字与旧版完全一致（见 `swiss_check.py` 与 `verification/final_ppt_swiss_audit.md`）。

## 内容与数字来源

- 论文一：`maestro_lite/README.md`、`maestro_lite/results/summary.json`、`docs/review_notes.md`、`docs/related_work.md`。
- 论文二：`karimi_mult/README.md`、`karimi_mult/results/summary.json`、`docs/review_notes.md`、`docs/related_work.md`。
- 关键同步点：MAESTRO Fig.6(d) 36 项核对全一致（含 Cluster 1 t=1 Output X'=2，与 loop nest 字面的不一致已披露）；lab2_2 为白盒闭式复算（非独立预测），naive 峰值下界低估 −5.26%~−60.0%（平均 −30.6%），ADP 最小 `P_OC3_TK2_OVL` 10.04M 对最快 `P_OC3_TK9` 14.26M；Karimi 用 6 张互异替代图（D1 29.95 dB / 0.9686，D2 24.19 dB / 0.9273），图像/偏置/相关性统计基于 14 个近似变体（+ Dadda 参照），核加权 MED 与 PSNR 的 Spearman −0.824、全局 MED −0.675、ER −0.248；Table 4 MED 不匹配与 PP 分配敏感性如实记录。
- 引用、DOI、arXiv 与官方资源：`docs/references.md`（Crossref / arXiv / GitHub API 核对）。
