# 第 12 组 · 论文 review 与 AI 复现（slides）

## 交付物

| 文件 | 说明 |
|---|---|
| `Review_team12.pptx` | 10 页，16:9（13.333 × 7.5 in），可编辑 |
| `Review_team12.pdf` | 由本机 Microsoft PowerPoint COM 导出，10 页 |
| `render/slide_01.png … slide_10.png` | 150 dpi（2000 × 1125）逐页渲染件，用于视觉 QA |
| `build_ppt.py` | python-pptx 生成脚本：显式定位 + 自动溢出/越界/图片比例检查 |
| `export_pdf.ps1` | PowerPoint COM 导出脚本（PowerPoint 2021 / 16.0 验证通过） |
| `assets/` | 从 `maestro_lite/results/` 与 `karimi_mult/results/plots/` 复制的 6 张结果图 |
| `README.md` | 本说明 |

## 重新生成

依赖：Windows、Python 3.14（`python-pptx`、`Pillow`、`PyMuPDF`）、桌面版 Microsoft PowerPoint（用于 PDF 导出）。

```powershell
# 1) 只生成 PPTX，并打印自动布局检查报告；--strict 在有溢出/越界时以非 0 退出
python slides\build_ppt.py --strict

# 2) 用 PowerPoint COM 把 PPTX 导出为 PDF
powershell -ExecutionPolicy Bypass -File slides\export_pdf.ps1

# 3) 一步完成：生成 -> PowerPoint COM 导出 PDF -> PyMuPDF 渲染 10 张 PNG
python slides\build_ppt.py --export --strict
```

说明：

- `build_ppt.py` 的所有路径均由 `__file__` 推导，不依赖当前工作目录或本机绝对路径；示例图在 `slides/assets/`，无需访问 `maestro_lite/` 或 `karimi_mult/` 即可重建。
- `--export` 会调用 `export_pdf.ps1`，随后用 PyMuPDF 检查 PDF 页数等于幻灯片数，并把每页渲染为 `render/slide_XX.png`（150 dpi）。
- PowerPoint COM 会在后台短暂启动一个 `POWERPNT.EXE` 实例，导出完成后自动退出。
- 本次同步更新了根 `README.md`、`docs/reproduction_method.md`、`verification/README.md` 与 `slides/`（`build_ppt.py`、从最终结果同步的 2 张图、重新生成的 PPTX / PDF / `render/*.png`），未改动 `maestro_lite/` 与 `karimi_mult/` 的代码与结果，未运行 git。

## 自动检查（最终版结果）

- `SLIDE_COUNT: 10`；页面尺寸 13.333 × 7.5 in。
- 文本/表格溢出估计：检查 337 个文本框与表格单元格、8 张表、6 张图，`LAYOUT_ISSUES: 0`；同时检查所有元素是否落在安全区域内、图片宽高比是否匹配源图。
- PDF：10 页，960 × 540 pt（16:9），Creator/Producer 为 Microsoft PowerPoint 2021；每页页脚“第 12 组 · 论文 review 与 AI 复现”与 `NN / 10` 齐全；非页脚文本块均在安全边界内。
- PNG：10 张，2000 × 1125；已用 Read 工具逐页目视检查最终渲染，修正了断行、孤字/孤标点与表格换行问题后重新导出。

## 内容与数字来源

- 论文一：`maestro_lite/README.md`、`maestro_lite/results/summary.json`、`docs/review_notes.md`、`docs/related_work.md`。
- 论文二：`karimi_mult/README.md`、`karimi_mult/results/summary.json`、`docs/review_notes.md`、`docs/related_work.md`。
- 数字已同步到两篇复现的最终结果：MAESTRO Fig.6(d) PE0–PE5 × t=0/1 共 36 项核对全一致（含 Cluster 1 t=1 Output X'=2；与 loop nest `x'=x−s` 的论文内部不一致已披露）；lab2_2 改为 lab2_2 RTL FSM 派生的白盒闭式复算（`analytic_cycles`、`whitebox_derived: true`，非独立预测），naive 峰值下界低估 −5.26%~−60.0%（平均 −30.6%），ADP 最小 `P_OC3_TK2_OVL` 10.04M 对最快 `P_OC3_TK9` 14.26M（95,090 µm²、slack 0.000 ns）；Karimi 使用 6 张两两互异替代图（astronaut, coffee, chelsea, rocket, stereo_motorcycle, hubble_deep_field），D1 29.95 dB / SSIM 0.9686、D2 24.19 dB / SSIM 0.9273（去 hubble 后 5 图均值 27.92 / 23.36 dB），图像/偏置/相关性统计基于 14 个近似变体（+ 精确 Dadda 参照），核加权 MED 与 PSNR 的 Spearman −0.824（p=0.0003）、全局 MED/NED −0.675、ER −0.248。
- 引用、DOI、arXiv 与官方资源：`docs/references.md`（Crossref / arXiv / GitHub API，2026-12-16 核对）。
- 页面中“论文”列与“本复现”列分开标注；模型假设（ASSUMED）与替代图像集均在幻灯片中显式说明。

## 设计规范

- 配色：深海军蓝 `#142A4C` + 青绿 `#0E7C7B` + 橙色 `#D96B1E`，白色/浅灰蓝背景 `#F4F7FA`；暖色浅底仅用于“批判性点评”。
- 字体：Microsoft YaHei（公式/代码标识局部用 Consolas）；标题 26pt（封面 34pt），KPI 18pt，图注/脚注 10pt，页脚 9.5pt。为在 10 页内完整覆盖两篇论文的指定数字，表格与卡片说明采用 10.5–12pt。
- 每页统一：左侧橙色标题条 + 顶部细分隔线 + 底部“第 12 组 · 论文 review 与 AI 复现”与 `NN / 10` 页脚；图片统一 0.75pt 浅灰蓝边框。
