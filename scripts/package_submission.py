#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the ready-to-submit PaperReview_team12.zip for the course assignment.

Includes: root README.md, docs/, research/, verification/, maestro_lite/,
karimi_mult/ (code, RTL, results, README), slides/ (main Swiss deck + build script
+ assets). Excludes: .git, papers/ (PDFs not redistributed), __pycache__, temp
files, old classic_card deck, raw slide renders and karimi_mult/results/pdf_pages
(intermediate page renders used only for figure decoding).
"""
import os
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "submission"
OUT_ZIP = OUT_DIR / "PaperReview_team12.zip"
PKG = "PaperReview_team12"

SKIP_DIRS = {
    ".git", "papers", "__pycache__", "pdf_pages", "classic_card", "render",
    ".pytest_cache",
}
SKIP_NAMES = {".DS_Store", "Thumbs.db", "msw2A1B.tmp"}
SKIP_SUFFIXES = {".pyc", ".pyo", ".tmp"}

SUBMISSION_MAP = """论文 review 与 AI 复现 — 第 12 组 提交包内容对应
====================================================

本压缩包对应课程作业“2018-2026 年数字电路 / 芯片架构 / 软硬件协同设计论文 review 与 AI 复现”：

1) 复现代码与 README（占 20%）
   - README.md                     总入口：选题、环境、逐条运行命令、结果摘要、与论文对照及声明（先读这个）
   - maestro_lite/                 论文 1 MAESTRO (MICRO 2019) 的简化 Python 复现（模型/示例/测试/结果/README）
   - karimi_mult/                  论文 2 Karimi et al. (IJCTA 2023) 近似乘法器复现（RTL/测试平台/模型/Genus 脚本/结果/README）
   - docs/reproduction_method.md   复现方法与验证流程说明
   - research/                     两篇论文精读摘要与事实核查、独立黄金值核查
   - verification/                 独立评审、修复复核与最终审计记录（多智能体验证框架记录）
   本地运行（无需节点，约 30-40 秒）：
     cd maestro_lite && python run_all.py
     cd karimi_mult  && python run_all.py
   节点 RTL 仿真与 Genus 综合命令见 karimi_mult/README.md §4.2/4.3 与根 README §3。

2) Review PPT（占 10%，不超过 10 页）
   - slides/Review_team12.pptx     10 页，16:9，可编辑，逐页演讲者备注（主交付版，Swiss/学术风）
   - slides/Review_team12.pdf      同内容 PDF（Microsoft PowerPoint 导出，10 页）
   - slides/README.md              设计说明、重新生成方法（python slides/build_ppt_swiss.py --export --strict）
   - docs/review_notes.md          书面 review 报告（Part A MAESTRO / Part B Karimi / Part C 对比与启示）
   - docs/related_work.md          相关工作与影响、点评素材
   - docs/references.md            引文与链接核查（DOI / arXiv / 官方资源）

说明：两篇论文的 PDF 不随包分发（版权原因），根 README 与 docs/references.md 给出 DOI / arXiv 链接；本地运行脚本不依赖论文 PDF。
"""


def include(path: Path) -> bool:
    rel = path.relative_to(ROOT)
    parts = set(rel.parts[:-1])
    if parts & SKIP_DIRS:
        return False
    if path.name in SKIP_NAMES or path.suffix.lower() in SKIP_SUFFIXES:
        return False
    if path.name == "export_pdf.ps1" and rel.parts[:2] == ("slides", "classic_card"):
        return False
    return path.is_file()


def main() -> int:
    files = sorted(p for p in ROOT.rglob("*") if include(p))
    OUT_DIR.mkdir(exist_ok=True)
    if OUT_ZIP.exists():
        OUT_ZIP.unlink()
    with zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.writestr(f"{PKG}/SUBMISSION_MAP.txt", SUBMISSION_MAP)
        for p in files:
            arc = f"{PKG}/{p.relative_to(ROOT).as_posix()}"
            zf.write(p, arc)
    with zipfile.ZipFile(OUT_ZIP) as zf:
        bad = zf.testzip()
        n = len(zf.namelist())
    print(f"Wrote {OUT_ZIP} ({OUT_ZIP.stat().st_size:,} bytes, {n} entries, testzip={bad})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
