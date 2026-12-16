# results/ 证据索引 (Evidence index)

所有路径相对 `karimi_mult/results/`。本地 Python 结果可用 `python run_all.py`（约 30 s）完整重生成
（若缺少 `../papers/karimi_approx_mult_arxiv2107.11881.pdf`，步骤 0 自动跳过并复用已提交的图形解码 JSON，其余步骤照常完成）；
节点相关的 RTL 仿真与 Genus 综合证据已从 XLAB 节点 `~/karimi_repro` 拷回。

## 汇总 / Summary
- `summary.json` — 评审 PPT 用的总清单：黄金数值对比、sweeps 检查、综合比例、图像 PSNR/SSIM、新发现、假设与局限。
- `logs/` — `run_all.py` 每一步的 stdout/stderr 日志。

## 黄金门 / Golden gate
- `../model/compressor_model.py` — Table 1 (32 grouped rows, 48/128 wrong, MEDC 13/16, NEDC 0.08125) 与 Table 6 (8 个派生压缩器 NEDC) 真值表验证；运行 `python model/compressor_model.py` 可复核。
- `golden_gate_debug.json` — Table 4 MED/ER 不匹配的系统性调试证据（全部由 `scripts/assignment_study.py` 重新计算）：
  - A: 行序 PP 分配（本实现）D1 MED 353.70 / ER 66.954%，D2 MED 428.53 / ER 94.446%；
  - B: 全列反转（=A↔B 转置）数值完全相同；
  - C: 8192 种逐列 PP 方向掩码：MED 280.37–353.70、ER 61.86–66.95，其中 ER∈[66.84, 66.96) 的 128 种全部 MED≈353.6–353.7；
  - D: 1024 种 Cin 级联开关：0 种同时匹配 MED=297.9 与 ER=66.9；
  - E: 第 2 级全 Cin 置 0：MED 372.8 / ER 74.4（更差）；
  - F: 60 组固定种子随机 PP 分配：D1 MED 281.34–360.20 / ER 62.51–65.23，D2 MED 358.25–439.17 / ER 95.12–95.92，D1/D2 的 MED 相关系数 0.9991，D2−D1 的 MED 差 74.78–79.42，而论文的两者差为 111.8；
  - G: 140 个单交换 + 完整两交换邻域（140 个单交换的 19460 个有序对乘积，去重后 9534 个唯一两交换分配；加行序与单交换共 9675 个唯一分配）：ER 匹配 66.9±0.06 的共 2449 个，其中最优 MED=337.86（仍比 297.9 高 13.4%）；最接近 297.9 的分配 MED=297.84 / ER=65.10%；MED 在 297.9±8 内的 124 个分配 ER 为 64.41–65.98%；同时匹配论文 MED 与 ER 的分配数为 0。
  - 未实现"非对称盒端口互换"搜索；`golden_gate_debug.json` 中 `G_swaps.two_swap` 的全部字段由代码生成（不再有"会话记录"式硬编码）。

## RTL 仿真 / RTL simulation (Xcelium + VCS, 节点执行)
- `rtl_sim/manifest.json` — 15 个 RTL 设计（14 个近似变体 + 精确 Dadda 基线）的模块名、RTL 路径、模型指标、golden 向量 SHA-256。
- `rtl_sim/golden/<variant>.txt` — Python 黄金模型 65536 行 "a b f"（a 外层、b 内层，16 进制）。
- `rtl_sim/dumps/<variant>.txt` — Xcelium 对全部 15 个变体的 65536 行输出（`tb/tb_mult.v` 生成）。
- `rtl_sim/dumps_vcs/<variant>.txt` — VCS 对 Dadda / D1 / D2 的输出。
- `rtl_sim/compare_xrun.json`, `rtl_sim/compare_vcs.json` — 逐行 bit-exact 比较结果（全部 PASS，0 mismatch；Dadda exact 65536/65536）。
- `rtl_sim/logs/` — `xrun_*.log`, `vcs_compile_*.log`, `vcs_run_*.log`, `compare_xrun.txt`, `compare_vcs.txt`。
  关键日志尾：`SIM_DONE VECTORS=65536 EXACT_MISMATCHES=43879`（D1，等于 66.954%×65536），Dadda `EXACT_MISMATCHES=0 EXACT_PASS=1`。

## Genus 综合 / Synthesis (Cadence Genus 19.17, GPDK045 typical 1.2 V)
- `synth/run_*/` — 每个设计（dadda_exact, d1, d2, f8a..g, f10a..g, cell_comp332）的 `area.rpt`, `timing.rpt`, `gates.rpt`, `power.rpt`, `qor.rpt`, `check_design.rpt`, `stdout.log`, `genus.log`。
  说明：`run_d1/genus.log` 原先误留了一次早期失败尝试的日志（旧 tcl 的 `set_activity_ok` 命令不存在，结尾为 `SYNTH_FAILED`）；现已用同一次成功运行（2026/12/16 14:35:30，PID 111684，`OUTDIR=run_d1`）的完整 stdout 记录 `run_d1/stdout.log` 恢复，结尾为 `POWER_REPORT_OK activity=0` / `SYNTH_DONE TOP=mult_apx_d1` / `Normal exit.`。`run_d1/` 下的 area/timing/power/gates/qor 报告与 `stdout.log` 时间戳一致，综合数值不受影响。
- `synth/synth_all.log` 为批处理日志（`ALL_SYNTH_DONE`）；每个 `run_*/stdout.log` 末尾有 `SYNTH_DONE TOP=...`。
- `synth_summary.csv` / `synth_summary.json` — 解析后的面积/延迟/功耗/PDP/PDAP/PDAEP 与相对 Dadda 的比例。
  注意：Genus 19.1 legacy UI 无 `set_switching_activity` 命令，动态功耗采用 Genus 无向量默认活动度模型（所有设计一致），绝对值不可与论文 DC 1 V 结果直接比较；报告中有 `POWER_REPORT_OK activity=0` 记录。

## 误差指标与曲线 / Metrics & sweeps
- `metrics_all.json` — 14 个近似变体 + 精确 Dadda 参照（共 15 个设计）的全量指标（MED/NED/ER/MaxED/有符号误差/分操作数区间 MED/ER/相关系数/核加权 MED 等）。
- `ed_map_mult_apx_d1.npy`, `ed_map_mult_apx_d2.npy` — 256×256 |ED(a,b)| 矩阵（int32，行=a，列=b）。
- `ed_hist_d1_d2.csv` — D1/D2 的 ED 直方图。
- `sweeps.json`, `sweeps_fig8.csv`, `sweeps_fig10.csv` — Fig. 8(a)-(g) 与 Fig. 10(a)-(g) 的 MED/ER/PDAP/PDAEP 与论文对照、断言检查结果。
- `plots/fig8_sweep.png`, `plots/fig10_sweep.png`, `plots/fig_heatmap_ED_D1_D2.png`, `plots/fig_error_hist.png`, `plots/fig_operand_profile.png`。

## 图像锐化 / Image sharpening
- `image_metrics.csv` — 14 个近似变体 × 6 张**两两互异**图像（astronaut, coffee, chelsea, rocket, stereo_motorcycle 左视图, hubble_deep_field）的 PSNR/SSIM/MSE（相对精确锐化结果）。注意 `skimage.data.cat()` 与 `chelsea()` 字节相同，已弃用 `cat`；`image_metrics.json` 记录 6 张源图与 6 张缩放图的 SHA-256，脚本启动时断言两两不同。
- `image_metrics.json` — 均值（D1 29.95 dB/0.9686，D2 24.19 dB/0.9273）、逐图、舍入敏感性（floor 变体）、偏置修正实验（含/不含 DC 补偿）。
- `images/astronaut_0_original.png`, `_1_exact_sharpened.png`, `_2_design1_sharpened.png`, `_3_design2_sharpened.png`, `astronaut_diff_mult_apx_d1.png`, `astronaut_diff_mult_apx_d2.png`。
- `plots/fig_image_psnr_ssim.png`, `plots/fig_image_sharpening_samples.png`。

## 新发现 / New findings
- `bias_analysis.json`, `bias_correction.csv`, `error_pattern_analysis.json`
- `plots/fig_bias_correction.png`, `plots/fig_error_pattern_vs_psnr.png`, `plots/fig_operand_profile.png`

## 论文图形解码 / PDF vector decode（复现依据）
- `fig_vector_decode.json`, `fig_vector_decode_raw.json`, `fig_structures.json` — Fig. 8/10 全部 14 个子图的圆点、方框多边形、进位箭头解码结果（由 `scripts/extract_figures.py` 生成；该脚本当前含探索用主程序，解码逻辑可复用）。
- `pdf_pages/page08..12.png`, `fig8d_full_zoom.png`, `fig8b_zoom.png`, `fig10f_wide_zoom.png`, `fig10d_zoom.png`, `fig11_stitched.png` 等 — 高倍渲染/拼接的核对图（Fig. 11 数字化标定用）。
