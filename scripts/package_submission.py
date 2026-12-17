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

def include(path: Path) -> bool:
    rel = path.relative_to(ROOT)
    parts = set(rel.parts[:-1])
    if parts & SKIP_DIRS or "submission" in parts:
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
