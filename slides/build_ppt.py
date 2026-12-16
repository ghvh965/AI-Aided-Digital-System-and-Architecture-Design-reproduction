#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build slides/Review_team12.pptx (10 slides, 16:9, Chinese) for the paper-review
assignment.  All numbers are taken from:
  - maestro_lite/README.md + maestro_lite/results/summary.json
  - karimi_mult/README.md + karimi_mult/results/summary.json
  - docs/review_notes.md, docs/related_work.md, docs/references.md

Usage:
    python slides/build_ppt.py                 # build PPTX + run layout checks
    python slides/build_ppt.py --strict        # exit non-zero on any layout issue
    python slides/build_ppt.py --export        # build + PowerPoint COM PDF + PNG render

The script uses explicit positioning (python-pptx), registers every text box /
table cell and estimates wrapped text height against its box.  It also checks
element bounds and image aspect ratios.  No other repo directory is modified.
"""
from __future__ import annotations

import argparse
import math
import subprocess
import sys
from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

# ----------------------------------------------------------------------------
# Paths / constants
# ----------------------------------------------------------------------------
SLIDES_DIR = Path(__file__).resolve().parent
REPO_DIR = SLIDES_DIR.parent
ASSETS_DIR = SLIDES_DIR / "assets"
PPTX_PATH = SLIDES_DIR / "Review_team12.pptx"
PDF_PATH = SLIDES_DIR / "Review_team12.pdf"
RENDER_DIR = SLIDES_DIR / "render"

SW, SH = 13.333, 7.5
ML, MR = 0.55, 0.55
CW = SW - ML - MR            # 12.233 in
CONTENT_TOP = 1.12
CONTENT_BOTTOM = 6.98
TOTAL_SLIDES = 10
REPO_SHORT = "github.com/ghvh965/AI-Aided-Digital-System-and-Architecture-Design-reproduction"
REPO_URL = "https://" + REPO_SHORT

FONT = "Microsoft YaHei"
MONO = "Consolas"

# Palette: dark navy + teal + orange on white / light background
NAVY = RGBColor(0x14, 0x2A, 0x4C)
NAVY_2 = RGBColor(0x25, 0x45, 0x70)
NAVY_SOFT = RGBColor(0x3A, 0x5A, 0x84)
TEAL = RGBColor(0x0E, 0x7C, 0x7B)
TEAL_DARK = RGBColor(0x0A, 0x5F, 0x5E)
TEAL_LIGHT = RGBColor(0xE7, 0xF4, 0xF2)
ORANGE = RGBColor(0xD9, 0x6B, 0x1E)
ORANGE_DARK = RGBColor(0xA6, 0x49, 0x10)
ORANGE_LIGHT = RGBColor(0xFC, 0xEF, 0xE5)
INK = RGBColor(0x24, 0x2F, 0x3B)
MUTED = RGBColor(0x5F, 0x6E, 0x7E)
LIGHT_BG = RGBColor(0xF4, 0xF7, 0xFA)
BLUE_TINT = RGBColor(0xEC, 0xF2, 0xF8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BORDER = RGBColor(0xD7, 0xE1, 0xEA)
BORDER_STRONG = RGBColor(0xBC, 0xCC, 0xD9)
COVER_BG = RGBColor(0xF7, 0xF9, 0xFC)
CRIT_BG = RGBColor(0xFB, 0xF4, 0xEE)
CRIT_BORDER = RGBColor(0xEC, 0xD6, 0xC3)
GREEN_BG = RGBColor(0xEE, 0xF7, 0xF5)
GREEN_BORDER = RGBColor(0xC5, 0xDF, 0xD9)

NO_STYLE_NO_GRID = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"

# ----------------------------------------------------------------------------
# State for automated layout checks
# ----------------------------------------------------------------------------
STATE = {"slide": 1}
ISSUES: list[str] = []
TEXT_RECORDS: list[dict] = []
GEOM_RECORDS: list[dict] = []
IMAGE_RECORDS: list[dict] = []


def issue(msg: str) -> None:
    ISSUES.append(msg)


# ----------------------------------------------------------------------------
# Rich text helpers
# ----------------------------------------------------------------------------
def R(text: str, size: float = 12, bold: bool = False, color=INK, font: str = FONT,
      italic: bool = False, link: str | None = None, ea_font: str | None = None):
    """A run: (text, style dict)."""
    return (text, {"size": size, "bold": bold, "color": color, "font": font,
                   "italic": italic, "link": link, "ea_font": ea_font or FONT})


def P(*runs, size: float = 12, bold: bool = False, color=INK, font: str = FONT,
      align=PP_ALIGN.LEFT, space_before: float = 0, space_after: float = 0,
      line_spacing: float | None = None, bullet: bool = False,
      bullet_color=None, indent: float | None = None, hanging: float | None = None,
      italic: bool = False):
    """A paragraph spec.  Positional args may be strings or (text, style) runs."""
    norm = []
    for item in runs:
        if isinstance(item, str):
            norm.append(R(item, size=size, bold=bold, color=color, font=font, italic=italic))
        elif isinstance(item, tuple):
            text, st = item
            st2 = {"size": size, "bold": bold, "color": color, "font": font,
                   "italic": italic, "link": None, "ea_font": FONT}
            st2.update(st)
            norm.append((text, st2))
        else:
            raise TypeError(f"unsupported run: {item!r}")
    return {"runs": norm, "align": align, "space_before": space_before,
            "space_after": space_after, "line_spacing": line_spacing,
            "bullet": bullet, "bullet_color": bullet_color or color,
            "indent": indent, "hanging": hanging}


def C(text: str = "", *, runs=None, bold: bool | None = None, color=None,
      size: float | None = None, fill=None, align=None, font: str | None = None):
    """A table cell spec."""
    return {"text": text, "runs": runs, "bold": bold, "color": color, "size": size,
            "fill": fill, "align": align, "font": font}


# ----------------------------------------------------------------------------
# Text measurement (conservative estimate)
# ----------------------------------------------------------------------------
def _char_em(ch: str) -> float:
    code = ord(ch)
    if code >= 0x2E80:  # CJK + full-width punctuation
        return 1.0
    if ch in "（）：；，。、“”‘’《》【】—…→←↑↓":
        return 1.0
    if ch == " ":
        return 0.30
    if ch in "ilI.,:;|!'`":
        return 0.28
    if ch in "·×−–≈≤≥±":
        return 0.60
    if ch.isdigit():
        return 0.56
    if ch.isupper():
        return 0.64
    if ch.islower():
        return 0.50
    return 0.55


def _text_width_pt(text: str, size: float, bold: bool = False) -> float:
    w = sum(_char_em(ch) for ch in text) * size
    if bold:
        w *= 1.02
    return w


def measure_paras(paras: list[dict], width_in: float) -> float:
    """Estimate rendered height (inches) of paragraph specs in a box of width_in."""
    avail_pt = max(width_in * 72.0 - 1.0, 10.0)
    total_pt = 0.0
    for spec in paras:
        ind = 0.0
        if spec.get("bullet"):
            ind = spec.get("indent") or 0.18
        elif spec.get("hanging") is not None:
            ind = spec.get("hanging") or 0.0
        elif spec.get("indent"):
            ind = spec.get("indent")
        avail_par = max(avail_pt - ind * 72.0, 12.0)
        # Split explicit newlines inside runs into segments.
        segments = [0.0]
        max_size = 10.0
        for text, st in spec["runs"]:
            size = float(st.get("size", 12))
            max_size = max(max_size, size)
            parts = str(text).split("\n")
            for i, part in enumerate(parts):
                if i > 0:
                    segments.append(0.0)
                segments[-1] += _text_width_pt(part, size, bool(st.get("bold", False)))
        lines = 0
        for seg in segments:
            lines += max(1, math.ceil(seg * 1.02 / avail_par))
        ls = spec.get("line_spacing")
        ls = float(ls) if isinstance(ls, (int, float)) else 1.0
        line_h = max_size * 1.27 * ls
        total_pt += lines * line_h + float(spec.get("space_before", 0)) + float(spec.get("space_after", 0))
    return total_pt / 72.0


def register_text(name: str, x: float, y: float, w: float, h: float,
                  paras: list[dict], margins: tuple[float, float, float, float] = (0, 0, 0, 0),
                  kind: str = "text", check_bounds: bool = True, warn: bool = True):
    ml, mt, mr, mb = margins
    eff_w = w - ml - mr
    eff_h = h - mt - mb
    est = measure_paras(paras, eff_w)
    rec = {"slide": STATE["slide"], "name": name, "x": x, "y": y, "w": w, "h": h,
           "est": est, "eff_h": eff_h, "kind": kind}
    TEXT_RECORDS.append(rec)
    if warn and est > eff_h + 0.02:
        issue(f"[slide {STATE['slide']:02d}] text overflow in '{name}': estimated {est:.2f}in > box {eff_h:.2f}in")
    if check_bounds and kind not in ("footer", "header"):
        if x < 0.45 or y < 0.10 or x + w > 12.88 or y + h > 7.04:
            issue(f"[slide {STATE['slide']:02d}] text box out of safe area: '{name}' ({x:.2f},{y:.2f},{w:.2f},{h:.2f})")
    return est


def _add_run(p, text: str, st: dict, defaults: dict | None = None):
    d = defaults or {}
    size = float(st.get("size", d.get("size", 12)))
    bold = st.get("bold", d.get("bold", False))
    color = st.get("color", d.get("color", INK))
    font = st.get("font", d.get("font", FONT))
    italic = st.get("italic", d.get("italic", False))
    ea_font = st.get("ea_font", d.get("ea_font", FONT))
    r = p.add_run()
    r.text = str(text)
    f = r.font
    f.name = font
    f.size = Pt(size)
    f.bold = bool(bold)
    f.italic = bool(italic)
    f.color.rgb = color
    rPr = r._r.get_or_add_rPr()
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = etree.SubElement(rPr, qn("a:ea"))
    ea.set("typeface", ea_font)
    if st.get("link"):
        r.hyperlink.address = st["link"]


def fill_para(p, spec: dict):
    p.alignment = spec.get("align", PP_ALIGN.LEFT)
    p.space_before = Pt(spec.get("space_before", 0) or 0)
    p.space_after = Pt(spec.get("space_after", 0) or 0)
    ls = spec.get("line_spacing")
    if ls:
        p.line_spacing = float(ls)
    bullet = bool(spec.get("bullet", False))
    hanging = spec.get("hanging")
    if bullet or hanging is not None:
        pPr = p._p.get_or_add_pPr()
        ind = spec.get("indent")
        if bullet:
            ind = ind if ind is not None else 0.18
            hang = hanging if hanging is not None else ind
            pPr.set("marL", str(int(Inches(ind))))
            pPr.set("indent", str(-int(Inches(hang))))
            bcol = spec.get("bullet_color", INK)
            buClr = etree.SubElement(pPr, qn("a:buClr"))
            srgb = etree.SubElement(buClr, qn("a:srgbClr"))
            srgb.set("val", str(bcol))
            buFont = etree.SubElement(pPr, qn("a:buFont"))
            buFont.set("typeface", "Arial")
            buChar = etree.SubElement(pPr, qn("a:buChar"))
            buChar.set("char", "•")
        else:
            hang = hanging or 0.0
            pPr.set("marL", str(int(Inches(hang))))
            pPr.set("indent", str(-int(Inches(hang))))
    for text, st in spec["runs"]:
        _add_run(p, text, st)


def add_text(slide, x: float, y: float, w: float, h: float, paras: list[dict], *,
             name: str = "text", anchor=MSO_ANCHOR.TOP,
             margins: tuple[float, float, float, float] = (0, 0, 0, 0),
             register: bool = True, kind: str = "text", check_bounds: bool = True,
             warn: bool = True):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    box.name = name
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = Inches(margins[0])
    tf.margin_top = Inches(margins[1])
    tf.margin_right = Inches(margins[2])
    tf.margin_bottom = Inches(margins[3])
    tf.vertical_anchor = anchor
    for i, spec in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        fill_para(p, spec)
    if register:
        register_text(name, x, y, w, h, paras, margins, kind=kind,
                      check_bounds=check_bounds, warn=warn)
    return box


# ----------------------------------------------------------------------------
# Shape / image / table helpers
# ----------------------------------------------------------------------------
def add_rect(slide, x: float, y: float, w: float, h: float, *, fill=None, line=None,
             line_w: float = 0.75, shape=MSO_SHAPE.RECTANGLE, radius: float | None = None,
             name: str = "rect"):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.name = name
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(line_w)
    try:
        shp.shadow.inherit = False
    except Exception:
        pass
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            shp.adjustments[0] = radius
        except Exception:
            pass
    return shp


def add_line(slide, x1: float, y1: float, x2: float, y2: float, color=BORDER, width: float = 0.75):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    ln.line.color.rgb = color
    ln.line.width = Pt(width)
    try:
        ln.shadow.inherit = False
    except Exception:
        pass
    return ln


def add_card(slide, x: float, y: float, w: float, h: float, *, fill=LIGHT_BG, border=BORDER,
             accent=None, accent_width: float = 0.065, radius: float = 0.045, name: str = "card"):
    add_rect(slide, x, y, w, h, fill=fill, line=border, line_w=0.75,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=radius, name=name)
    if accent is not None:
        add_rect(slide, x, y + 0.07, accent_width, h - 0.14, fill=accent, line=None,
                 shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.25, name=name + "_accent")


def add_chip(slide, x: float, y: float, w: float, h: float, text: str, *, fill=TEAL_LIGHT,
             color=TEAL_DARK, size: float = 10.4, bold: bool = True, font: str = FONT,
             border=None, radius: float = 0.18, name: str | None = None):
    add_rect(slide, x, y, w, h, fill=fill, line=border, line_w=0.6,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=radius, name=(name or f"chip_{text[:12]}"))
    add_text(slide, x + 0.03, y, w - 0.06, h,
             [P(text, size=size, bold=bold, color=color, font=font, align=PP_ALIGN.CENTER)],
             name=(name or f"chip_text_{text[:12]}"), anchor=MSO_ANCHOR.MIDDLE)


def section_heading(slide, x: float, y: float, w: float, text: str, *, size: float = 13.2,
                    color=NAVY, accent=ORANGE, h: float = 0.28):
    add_rect(slide, x, y + 0.035, 0.06, h - 0.07, fill=accent, line=None, name="sec_bar")
    add_text(slide, x + 0.14, y - 0.01, w - 0.14, h,
             [P(text, size=size, bold=True, color=color)],
             name=f"heading:{text[:22]}", anchor=MSO_ANCHOR.MIDDLE)


def add_image(slide, img_path: Path, x: float, y: float, w: float, h: float, name: str | None = None):
    with Image.open(img_path) as im:
        iw, ih = im.size
    aspect = iw / ih
    target = w / h
    if abs(aspect - target) > 0.015 * aspect:
        issue(f"[slide {STATE['slide']:02d}] image aspect mismatch for {img_path.name}: source {aspect:.3f}, placed {target:.3f}")
    pic = slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), Inches(w), Inches(h))
    pic.line.color.rgb = BORDER_STRONG
    pic.line.width = Pt(0.75)
    pic.name = name or img_path.stem
    IMAGE_RECORDS.append({"slide": STATE["slide"], "name": img_path.name, "x": x, "y": y, "w": w, "h": h})
    if x < 0.45 or y < 0.10 or x + w > 12.88 or y + h > 7.04:
        issue(f"[slide {STATE['slide']:02d}] image out of safe area: {img_path.name} ({x:.2f},{y:.2f},{w:.2f},{h:.2f})")
    return pic


def _set_cell_fill_and_border(cell, fill, *, edges: dict[str, tuple[RGBColor, float]] | None = None):
    """Rebuild tcPr borders + solid fill in schema order (borders before fill)."""
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB", "a:lnTlToBr", "a:lnBlToTr",
                "a:noFill", "a:solidFill", "a:gradFill", "a:blipFill", "a:pattFill", "a:grpFill"):
        for el in tcPr.findall(qn(tag)):
            tcPr.remove(el)
    edges = edges or {}
    for i, edge in enumerate(("L", "R", "T", "B")):
        if edge in edges:
            color, width_pt = edges[edge]
            ln = etree.Element(qn(f"a:ln{edge}"))
            ln.set("w", str(int(round(width_pt * 12700))))
            ln.set("cap", "flat")
            ln.set("cmpd", "sng")
            ln.set("algn", "ctr")
            sf = etree.SubElement(ln, qn("a:solidFill"))
            clr = etree.SubElement(sf, qn("a:srgbClr"))
            clr.set("val", str(color))
            dash = etree.SubElement(ln, qn("a:prstDash"))
            dash.set("val", "solid")
            tcPr.insert(i, ln)
    if fill is not None:
        sf = etree.SubElement(tcPr, qn("a:solidFill"))
        clr = etree.SubElement(sf, qn("a:srgbClr"))
        clr.set("val", str(fill))


def add_table(slide, x: float, y: float, col_widths: list[float], row_heights: list[float],
              data: list[list], *, name: str = "table", header: bool = True,
              font_size: float = 11.0, header_size: float | None = None,
              header_fill=NAVY, header_color=WHITE, body_color=INK,
              first_col_fill=WHITE, first_col_bold: bool = True,
              center_cols: bool = False, border_color=BORDER,
              pad_l: float = 0.07, pad_r: float = 0.07, pad_t: float = 0.035, pad_b: float = 0.035):
    header_size = header_size or font_size
    rows, cols = len(data), len(col_widths)
    total_w, total_h = sum(col_widths), sum(row_heights)
    shape = slide.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(total_w), Inches(total_h))
    shape.name = name
    table = shape.table
    # remove theme style / banding
    table.first_row = False
    table.horz_banding = False
    table.vert_banding = False
    table.first_col = False
    tblPr = table._tbl.tblPr
    style_el = tblPr.find(qn("a:tableStyleId"))
    if style_el is None:
        style_el = etree.SubElement(tblPr, qn("a:tableStyleId"))
    style_el.text = NO_STYLE_NO_GRID
    for i, wd in enumerate(col_widths):
        table.columns[i].width = Inches(wd)
    for i, ht in enumerate(row_heights):
        table.rows[i].height = Inches(ht)
    GEOM_RECORDS.append({"slide": STATE["slide"], "kind": "table", "name": name,
                         "x": x, "y": y, "w": total_w, "h": total_h})
    if x < 0.45 or y < 0.10 or x + total_w > 12.88 or y + total_h > 7.04:
        issue(f"[slide {STATE['slide']:02d}] table out of safe area: {name} ({x:.2f},{y:.2f},{total_w:.2f},{total_h:.2f})")

    row_y = y
    for r in range(rows):
        col_x = x
        is_header = header and r == 0
        for c in range(cols):
            raw = data[r][c]
            spec = raw if isinstance(raw, dict) else {"text": str(raw)}
            cell = table.cell(r, c)
            cell.margin_left = Inches(pad_l)
            cell.margin_right = Inches(pad_r)
            cell.margin_top = Inches(pad_t)
            cell.margin_bottom = Inches(pad_b)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            size = spec.get("size") or (header_size if is_header else font_size)
            color = spec.get("color") or (header_color if is_header else body_color)
            bold = spec.get("bold")
            if bold is None:
                bold = True if is_header else (first_col_bold and c == 0)
            if spec.get("align") is not None:
                align = spec["align"]
            elif center_cols and c > 0:
                align = PP_ALIGN.CENTER
            elif is_header and center_cols:
                align = PP_ALIGN.CENTER
            else:
                align = PP_ALIGN.LEFT
            fill = spec.get("fill")
            if fill is None:
                if is_header:
                    fill = header_fill
                elif c == 0 and first_col_fill is not None:
                    fill = first_col_fill
                else:
                    fill = WHITE
            if spec.get("runs"):
                runs = []
                for t, st in spec["runs"]:
                    st2 = {"size": size, "bold": bold, "color": color, "font": FONT, "italic": False}
                    st2.update(st)
                    runs.append((t, st2))
            else:
                runs = [(spec.get("text", ""), {"size": size, "bold": bool(bold), "color": color,
                                                  "font": spec.get("font") or FONT, "italic": False,
                                                  "ea_font": FONT})]
            p_spec = {"runs": runs, "align": align, "space_before": 0, "space_after": 0,
                      "line_spacing": 0.98, "bullet": False}
            tf = cell.text_frame
            tf.word_wrap = True
            tf.clear()
            p = tf.paragraphs[0]
            fill_para(p, p_spec)
            edges = {}
            if is_header:
                edges["B"] = (ORANGE, 1.25)
            elif r == rows - 1:
                edges["B"] = (BORDER_STRONG, 0.9)
            else:
                edges["B"] = (border_color, 0.6)
            _set_cell_fill_and_border(cell, fill, edges=edges)
            # register cell for overflow estimate
            eff_w = col_widths[c] - pad_l - pad_r
            eff_h = row_heights[r] - pad_t - pad_b
            est = measure_paras([p_spec], eff_w)
            TEXT_RECORDS.append({"slide": STATE["slide"], "name": f"{name}[{r},{c}]", "x": col_x, "y": row_y,
                                 "w": col_widths[c], "h": row_heights[r], "est": est, "eff_h": eff_h, "kind": "table_cell"})
            if est > eff_h + 0.025:
                issue(f"[slide {STATE['slide']:02d}] table cell overflow in {name}[{r},{c}]: est {est:.2f}in > {eff_h:.2f}in")
            col_x += col_widths[c]
        row_y += row_heights[r]
    return table


# ----------------------------------------------------------------------------
# Slide chrome
# ----------------------------------------------------------------------------
def new_slide(page_no: int, title: str | None, bg=WHITE):
    STATE["slide"] = page_no
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = bg
    if title is not None:
        add_rect(slide, ML, 0.30, 0.075, 0.46, fill=ORANGE, line=None, name="title_accent")
        add_text(slide, 0.72, 0.21, 11.95, 0.62,
                 [P(title, size=26, bold=True, color=NAVY, line_spacing=1.0)],
                 name="slide_title", anchor=MSO_ANCHOR.MIDDLE, kind="header")
        add_line(slide, ML, 0.98, SW - MR, 0.98, color=BORDER, width=0.75)
        add_line(slide, ML, 0.98, ML + 1.05, 0.98, color=TEAL, width=1.75)
    return slide


def add_footer(slide, page_no: int):
    add_line(slide, ML, 7.10, SW - MR, 7.10, color=BORDER, width=0.6)
    add_text(slide, ML, 7.14, 7.0, 0.22,
             [P("第 12 组 · 论文 review 与 AI 复现", size=9.5, color=MUTED)],
             name="footer_left", kind="footer", check_bounds=False, warn=False)
    add_text(slide, 10.60, 7.14, 2.18, 0.22,
             [P(f"{page_no:02d} / {TOTAL_SLIDES:02d}", size=9.5, color=MUTED, align=PP_ALIGN.RIGHT)],
             name="footer_page", kind="footer", check_bounds=False, warn=False)


def add_kpi_card(slide, x: float, y: float, w: float, h: float, value: str, label: str, accent=TEAL):
    add_card(slide, x, y, w, h, fill=LIGHT_BG, border=BORDER, accent=accent, accent_width=0.06, radius=0.05)
    add_text(slide, x + 0.18, y + 0.08, w - 0.28, 0.38,
             [P(value, size=18, bold=True, color=NAVY)],
             name=f"kpi_value:{value[:16]}", anchor=MSO_ANCHOR.MIDDLE)
    add_text(slide, x + 0.18, y + 0.47, w - 0.27, h - 0.50,
             [P(label, size=10.4, color=MUTED, line_spacing=0.98)],
             name=f"kpi_label:{value[:16]}")


# ----------------------------------------------------------------------------
# Slide 1 — Cover
# ----------------------------------------------------------------------------
def slide_01():
    s = new_slide(1, None, bg=COVER_BG)
    add_text(s, 0.75, 0.92, 8.0, 0.30,
             [P("论文 REVIEW 与 AI 复现 · 2026-12-16", size=12.5, bold=True, color=TEAL)],
             name="cover_eyebrow")
    add_text(s, 0.72, 1.30, 8.15, 1.55, [
        P("数字电路与芯片架构论文", size=34, bold=True, color=NAVY, line_spacing=1.06),
        P("review 与 AI 复现", size=34, bold=True, color=NAVY, line_spacing=1.06),
    ], name="cover_title")
    add_text(s, 0.75, 3.02, 8.1, 0.42, [
        P("MAESTRO（MICRO 2019） · 近似 8-bit 乘法器（IJCTA 2023）", size=17, color=NAVY_2)
    ], name="cover_subtitle")
    add_rect(s, 0.75, 3.68, 0.92, 0.055, fill=ORANGE, line=None, name="cover_bar_orange")
    add_rect(s, 1.75, 3.68, 0.46, 0.055, fill=TEAL, line=None, name="cover_bar_teal")
    add_text(s, 0.75, 3.96, 2.8, 0.42, [P("第 12 组", size=20, bold=True, color=NAVY)], name="cover_group")
    add_text(s, 3.25, 4.04, 2.6, 0.34, [P("2026-12-16", size=15, color=MUTED)], name="cover_date")
    add_text(s, 0.75, 4.58, 8.1, 0.62, [
        P(("仓库", {"size": 10.5, "bold": True, "color": TEAL}), space_after=2),
        P((REPO_SHORT, {"size": 11.5, "color": NAVY})),
    ], name="cover_repo")
    add_text(s, 0.75, 5.56, 8.1, 0.34, [
        P("结构可精确复现 · 数值复现有边界 · 工具即裁判", size=13, bold=True, color=TEAL_DARK)
    ], name="cover_tagline")

    # Right navy identity card
    add_rect(s, 9.28, 1.18, 3.45, 5.45, fill=NAVY, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
             radius=0.035, name="cover_navy_card")
    add_rect(s, 9.58, 1.50, 0.55, 0.055, fill=ORANGE, line=None, name="cover_card_bar")
    add_text(s, 9.58, 1.64, 2.8, 0.28,
             [P("第 12 组", size=11.5, bold=True, color=RGBColor(0x9F, 0xD8, 0xD4))],
             name="cover_card_group")
    add_text(s, 9.44, 1.84, 3.0, 1.40,
             [P("12", size=76, bold=True, color=RGBColor(0x2F, 0x55, 0x84), line_spacing=0.95)],
             name="cover_big12")
    add_line(s, 9.58, 3.28, 12.43, 3.28, color=RGBColor(0x3A, 0x5B, 0x84), width=0.75)

    def _mini_paper(y, tag, name, venue, desc, accent):
        add_rect(s, 9.55, y, 2.95, 1.06, fill=RGBColor(0x1C, 0x36, 0x5C), line=None,
                 shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06, name=f"cover_paper_{tag}")
        add_rect(s, 9.55, y + 0.08, 0.055, 0.90, fill=accent, line=None,
                 shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.3, name=f"cover_paper_bar_{tag}")
        add_text(s, 9.74, y + 0.10, 2.62, 0.28, [P(f"{tag}  {name}", size=12.5, bold=True, color=WHITE)],
                 name=f"cover_paper_name_{tag}")
        add_text(s, 9.74, y + 0.40, 2.62, 0.22, [P(venue, size=10.2, bold=True, color=RGBColor(0xB7, 0xCB, 0xE2))],
                 name=f"cover_paper_venue_{tag}")
        add_text(s, 9.74, y + 0.66, 2.62, 0.24, [P(desc, size=10.2, color=RGBColor(0xAF, 0xC3, 0xDA))],
                 name=f"cover_paper_desc_{tag}")

    _mini_paper(3.48, "01", "MAESTRO", "MICRO 2019", "数据流 · 复用 · 解析模型", ORANGE)
    _mini_paper(4.68, "02", "Karimi et al.", "IJCTA 2023", "近似压缩器 · 8×8 乘法器", TEAL)
    add_text(s, 9.58, 6.00, 2.85, 0.26,
             [P("论文 review · AI 复现 · 证据落盘", size=10.0, color=RGBColor(0x9F, 0xB5, 0xCF))],
             name="cover_card_footer")
    add_footer(s, 1)


# ----------------------------------------------------------------------------
# Slide 2 — Topic selection & AI workflow
# ----------------------------------------------------------------------------
def slide_02():
    s = new_slide(2, "选题与 AI 复现流程")

    # Top: why these two papers
    def _why_card(x, no, color, title, body, tag):
        add_card(s, x, 1.14, 6.02, 1.37, fill=LIGHT_BG, border=BORDER, accent=color, accent_width=0.06)
        add_rect(s, x + 0.22, 1.29, 0.46, 0.28, fill=color, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
                 radius=0.18, name=f"why_badge_{no}")
        add_text(s, x + 0.22, 1.29, 0.46, 0.28,
                 [P(no, size=10.5, bold=True, color=WHITE, align=PP_ALIGN.CENTER)],
                 name=f"why_badge_text_{no}", anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, x + 0.80, 1.25, 5.0, 0.34, [P(title, size=14, bold=True, color=NAVY)],
                 name=f"why_title_{no}", anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, x + 0.24, 1.62, 5.60, 0.48, [P(body, size=12.5, color=INK, line_spacing=1.0)],
                 name=f"why_body_{no}")
        add_text(s, x + 0.24, 2.12, 5.60, 0.25, [P(tag, size=10.8, bold=True, color=color)],
                 name=f"why_tag_{no}")

    _why_card(0.55, "01", TEAL, "MAESTRO（MICRO 2019）｜体系结构层",
              "DNN 数据流统一表示 + 复用 / 性能 / 成本解析模型；量化比较映射方式",
              "2018 arXiv → 2026 生态：方法、工具与引用脉络")
    _why_card(6.76, "02", ORANGE, "Karimi et al.（IJCTA 2023）｜电路层",
              "多列非精确压缩器 + 8×8 近似乘法器；贯通误差指标、PPA 综合与图像锐化应用。",
              "2021 arXiv → 2023 期刊：压缩器族 + 两级设计空间搜索")

    # Left: workflow
    section_heading(s, 0.55, 2.70, 7.35,
                    "AI 复现流程：规划 → 生成 → 工具裁判 → 独立 reviewer → 签核", size=13.2)
    add_line(s, 0.86, 3.35, 0.86, 6.62, color=BORDER_STRONG, width=1.2)
    steps = [
        ("规划 / 规格", "读论文 + digest → spec JSON / vPlan：写清假设、门限与证据", TEAL),
        ("生成", "独立 generator 实现 Python 模型 / RTL / 图；同一上下文不自审", ORANGE),
        ("工具裁判", "Python 穷举黄金模型 · Xcelium / VCS 65,536 向量 · Genus 综合；只认工具输出", TEAL),
        ("独立 reviewer", "numeric / structural / tool-replay / prose 分角色只读审计，逐条给证据与严重级", ORANGE),
        ("签核", "全新克隆重放 README 与门限；BLOCKER / MAJOR 清零才签核", NAVY),
    ]
    for i, (role, detail, col) in enumerate(steps):
        y = 3.13 + i * 0.705
        add_rect(s, 0.67, y + 0.02, 0.38, 0.38, fill=col, line=None, shape=MSO_SHAPE.OVAL, name=f"step_dot_{i+1}")
        add_text(s, 0.67, y + 0.02, 0.38, 0.38,
                 [P(str(i + 1), size=12.5, bold=True, color=WHITE, align=PP_ALIGN.CENTER)],
                 name=f"step_num_{i+1}", anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, 1.22, y + 0.04, 1.58, 0.30, [P(role, size=13.5, bold=True, color=NAVY)],
                 name=f"step_role_{i+1}", anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, 2.76, y + 0.02, 5.08, 0.64,
                 [P(detail, size=12.0, color=INK, line_spacing=1.02)],
                 name=f"step_detail_{i+1}")
    add_text(s, 1.22, 6.68, 6.68, 0.24,
             [P("角色隔离：Planner 不写实现 · Generator 不自审 · Reviewer 不改产物", size=10.5, bold=True, color=TEAL_DARK)],
             name="workflow_note")

    # Right: repo layout table + tools
    section_heading(s, 8.15, 2.70, 4.63, "仓库布局", size=13.0)
    repo_rows = [
        [C("目录"), C("内容")],
        [C("maestro_lite"), C("Python 数据流模型与 lab2 白盒复算")],
        [C("karimi_mult"), C("RTL / 综合 / 图像 / 误差证据")],
        [C("docs"), C("阅读报告、digest 与引用核查（research/）")],
        [C("papers"), C("本地论文副本（不随仓库分发）")],
        [C("slides"), C("本汇报：脚本 / PPTX / PDF / 图")],
    ]
    add_table(s, 8.15, 3.06, [1.18, 3.45], [0.30, 0.36, 0.36, 0.36, 0.36, 0.36], repo_rows,
              name="repo_table", font_size=10.6, header_size=10.8, first_col_fill=BLUE_TINT)

    add_card(s, 8.15, 5.32, 4.63, 1.60, fill=LIGHT_BG, border=BORDER, accent=ORANGE, accent_width=0.06)
    add_text(s, 8.36, 5.42, 4.24, 0.28, [P("工具与环境", size=12.2, bold=True, color=NAVY)], name="tools_title")
    add_text(s, 8.36, 5.73, 4.24, 1.08, [
        P("本地：Python 3.14 · numpy / scipy / skimage / PyMuPDF", size=10.4, color=INK, line_spacing=1.0, space_after=1.5),
        P("EDA：Xcelium 21.09 · VCS Q-2020.03 · Genus 19.17", size=10.4, color=INK, line_spacing=1.0, space_after=1.5),
        P("库：GPDK045 typical 1.2 V", size=10.4, color=INK, line_spacing=1.0, space_after=1.5),
        P("汇报：python-pptx 生成 · PowerPoint COM 导出 PDF", size=10.4, color=INK, line_spacing=1.0),
    ], name="tools_body")
    add_footer(s, 2)


# ----------------------------------------------------------------------------
# Slide 3 — Paper 1 review
# ----------------------------------------------------------------------------
def slide_03():
    s = new_slide(3, "Paper 1｜MAESTRO（MICRO 2019）论文 review")

    # Top-left: problem + directives
    add_card(s, 0.55, 1.14, 6.02, 1.50, fill=LIGHT_BG, border=BORDER)
    add_text(s, 0.74, 1.24, 5.65, 0.28, [P("问题与 data-centric 指令", size=14, bold=True, color=NAVY)],
             name="p1_problem_title")
    add_text(s, 0.74, 1.56, 5.65, 0.54, [
        P("DNN 数据流难统一比较；以数据映射指令替代循环嵌套，统一描述调度、tiling 与映射。",
          size=12.4, color=INK, line_spacing=1.0)
    ], name="p1_problem_body")
    add_chip(s, 0.74, 2.16, 1.95, 0.36, "SpatialMap(size, offset)", size=10.2, font=MONO, name="chip_spatial")
    add_chip(s, 2.79, 2.16, 2.10, 0.36, "TemporalMap(size, offset)", size=10.2, font=MONO, name="chip_temporal")
    add_chip(s, 4.99, 2.16, 0.95, 0.36, "Cluster(k)", size=10.2, font=MONO, name="chip_cluster")

    # Top-right: five engines
    add_card(s, 6.76, 1.14, 6.02, 1.50, fill=LIGHT_BG, border=BORDER)
    add_text(s, 6.95, 1.24, 5.65, 0.28, [P("五个分析引擎（Sec. 4）", size=14, bold=True, color=NAVY)],
             name="p1_engines_title")
    engines = [("Tensor", TEAL_LIGHT, TEAL_DARK, 1.00), ("Cluster", TEAL_LIGHT, TEAL_DARK, 1.00),
               ("Reuse", TEAL_LIGHT, TEAL_DARK, 1.00), ("Performance", ORANGE_LIGHT, ORANGE_DARK, 1.20),
               ("Cost", ORANGE_LIGHT, ORANGE_DARK, 1.20)]
    ex = 6.92
    for i, (nm, bg, fg, wd) in enumerate(engines):
        add_chip(s, ex, 1.62, wd, 0.38, nm, fill=bg, color=fg, size=10.5, name=f"engine_{i}")
        ex += wd + 0.08
    add_text(s, 6.95, 2.10, 5.65, 0.46, [
        P("输出 Performance Report（runtime、NoC 带宽）与 Cost Report（活动次数、buffer 需求）；能量按 Cacti 28 nm 归一化到 MAC。",
          size=11.6, color=INK, line_spacing=1.0)
    ], name="p1_engines_body")

    # Middle-left: cost model
    add_card(s, 0.55, 2.78, 6.02, 1.84, fill=LIGHT_BG, border=BORDER)
    add_text(s, 0.74, 2.88, 5.65, 0.28, [P("代价模型（Fig. 8）", size=14, bold=True, color=NAVY)],
             name="p1_cost_title")
    add_text(s, 0.74, 3.23, 5.65, 1.34, [
        P("迭代 cases = Init × Steady × Edge；每 case 统计出现次数、num_psums、ingress / egress，累加为 L1/L2 访问与活动次数。",
          size=11.8, color=INK, line_spacing=1.0, bullet=True, bullet_color=TEAL, space_after=3),
        P("runtime：Steady = max(ingress, egress, compute)（双缓冲）；full-init 取三者之和；buffer = 2 × Max(...)。",
          size=11.8, color=INK, line_spacing=1.0, bullet=True, bullet_color=ORANGE, space_after=3),
        P("能量：活动次数 × Cacti 28 nm 基准能量，按同层 MAC 能量归一化；可替换为 Accelergy 等模型。",
          size=11.8, color=INK, line_spacing=1.0, bullet=True, bullet_color=TEAL),
    ], name="p1_cost_body")

    # Middle-right: headline claims
    add_card(s, 6.76, 2.78, 6.02, 1.84, fill=LIGHT_BG, border=BORDER)
    add_text(s, 6.95, 2.88, 5.65, 0.28, [P("论文头条数字", size=14, bold=True, color=NAVY)],
             name="p1_claims_title")
    col1 = [
        P(("90–95% accuracy vs RTL；平均绝对误差 3.9%", {}), size=10.9, color=INK, line_spacing=1.0,
          bullet=True, bullet_color=TEAL, space_after=4),
        P("1029–4116× 快于等价 RTL 仿真", size=10.9, color=INK, line_spacing=1.0,
          bullet=True, bullet_color=TEAL, space_after=4),
        P("早层复用：激活 5.8× · filter 15.17×；晚层差 <11%", size=10.9, color=INK, line_spacing=1.0,
          bullet=True, bullet_color=TEAL, space_after=0),
    ]
    col2 = [
        P("自适应：runtime −37% · 能量 −10%", size=10.9, color=INK, line_spacing=1.0,
          bullet=True, bullet_color=ORANGE, space_after=4),
        P("NVDLA-like：2.16× 功耗 · 10.6× SRAM · 80% PE · 65% EDP · 62% throughput", size=10.9, color=INK,
          line_spacing=1.0, bullet=True, bullet_color=ORANGE, space_after=4),
        P("DSE：480M 搜索 / 2.5M 有效 / 0.17M 每秒", size=10.9, color=INK, line_spacing=1.0,
          bullet=True, bullet_color=ORANGE, space_after=0),
    ]
    add_text(s, 6.95, 3.20, 2.74, 1.36, col1, name="p1_claims_col1")
    add_text(s, 9.78, 3.20, 2.82, 1.36, col2, name="p1_claims_col2")

    # Bottom: critical comments
    add_card(s, 0.55, 4.80, 12.23, 2.13, fill=CRIT_BG, border=CRIT_BORDER, accent=ORANGE, accent_width=0.07)
    add_text(s, 0.82, 4.90, 3.0, 0.28, [P("批判性点评", size=14, bold=True, color=NAVY)],
             name="p1_crit_title")
    add_line(s, 4.53, 5.26, 4.53, 6.80, color=CRIT_BORDER, width=0.75)
    add_line(s, 8.46, 5.26, 8.46, 6.80, color=CRIT_BORDER, width=0.75)
    crit = [
        ("可复现性", ["缺闭式：GetNumPSums / GetDelay；", "能量常数、层形状、tile 尺寸、NoC 延迟均未给，只能补假设。"]),
        ("内部一致性", ["加速比 1029–4116× 与“10 ms vs 7.2–28.8 h”不自洽（约 25 s）；valid 四组和 0.87M vs 2.5M；62% throughput 方向存疑。"]),
        ("验证面与边界", ["仅 MAERI RTL 与 Eyeriss 报告值两个对象，只验 runtime；DRAM、访问计数、buffer、能量未验证；面积/功耗依赖未公开的 28 nm 回归系数。"]),
    ]
    for i, (t, lines) in enumerate(crit):
        x = 0.78 + i * 3.93
        w = 3.62
        add_text(s, x, 5.22, w, 0.28, [P(t, size=12.4, bold=True, color=ORANGE_DARK)], name=f"p1_crit_h{i}")
        add_text(s, x, 5.54, w, 1.26, [P(line, size=11.6, color=INK, line_spacing=1.02) for line in lines], name=f"p1_crit_b{i}")
    add_footer(s, 3)


# ----------------------------------------------------------------------------
# Slide 4 — Paper 1 reproduction (maestro_lite)
# ----------------------------------------------------------------------------
def slide_04():
    s = new_slide(4, "Paper 1 复现｜maestro_lite：结构精确，趋势部分一致")
    kw = (CW - 3 * 0.14) / 4
    add_kpi_card(s, ML, 1.14, kw, 0.94, "4 步 · 72 MAC", "Fig. 4：4 步与 Fig. 4(e) 一致；x'=12、S=6", TEAL)
    add_kpi_card(s, ML + (kw + 0.14), 1.14, kw, 0.94, "A–F 6 / 6", "Fig. 5：A–F 六种 dataflow 时空复用分类一致", ORANGE)
    add_kpi_card(s, ML + 2 * (kw + 0.14), 1.14, kw, 0.94, "15,552 MAC", "Fig. 6(d) 36 项核对全一致；MAC 不变量成立", TEAL)
    add_kpi_card(s, ML + 3 * (kw + 0.14), 1.14, kw, 0.94, "14 / 14 测试", "14/14 测试通过；run_all.py 3.4 s", ORANGE)

    # Left: exact structural match table
    section_heading(s, 0.55, 2.20, 6.05, "精确结构复现（Tier-0）", size=13.2)
    rows = [
        [C("项目"), C("论文 / 期望"), C("本复现（证据）")],
        [C("Fig. 4"), C("4 个时间步；总 MAC 72"), C("4 步；72 MAC；与 Fig. 4(e) 一致")],
        [C("Fig. 5 A–F"), C("六种 dataflow 复用分类"), C("6/6 一致；F = 2 簇×3 PE；每例 72 MAC")],
        [C("Fig. 6"), C("row-stationary 坐标表 + 不变量"), C("15,552 MAC；Fig. 6(d) 36 项全一致")],
        [C("Table 3"), C("MAC 守恒 N·K·C·Y'·X'·R·S"), C("5 dataflow × 5 layer 全部 inv=1.000")],
        [C("辅助结果"), C("Table 1/2 查表；Fig. 11/12 趋势"), C("查表通过；趋势对照见下页")],
    ]
    add_table(s, 0.55, 2.55, [1.35, 2.15, 2.55], [0.34, 0.52, 0.52, 0.48, 0.50, 0.46], rows,
              name="tier0_table", font_size=11.0, header_size=11.0, first_col_fill=BLUE_TINT)

    add_card(s, 0.55, 5.56, 6.05, 1.34, fill=GREEN_BG, border=GREEN_BORDER, accent=TEAL, accent_width=0.065)
    add_text(s, 0.76, 5.66, 5.68, 1.14, [
        P("Tier-0 判定：确定性枚举，不依赖能量 / 延迟假设", size=11.9, bold=True, color=TEAL_DARK, space_after=3),
        P("14 项测试全通过；Fig. 4 = 72 MAC；Fig. 6 = 15,552 MAC，Fig. 6(d) 36 项核对全一致（含 Cluster 1 t=1 X'=2，loop nest 差异已披露）。",
          size=11.1, color=INK, line_spacing=1.0, space_after=2),
        P("Tier-1/2 的 25 组评估（5×5）仅作趋势对照，绝对数值不宣称复现。",
          size=10.6, color=MUTED, line_spacing=1.0),
    ], name="tier0_note")

    # Right: figure + model notes
    add_image(s, ASSETS_DIR / "fig_reuse_factors.png", 6.78, 2.20, 6.00, 2.057, name="fig_reuse_factors")
    add_text(s, 6.78, 4.30, 6.00, 0.36, [
        P("图：5 种 dataflow × 5 个 layer 的激活 / 滤波复用因子（log 坐标，模型结果）；与论文 Fig. 11 仅作趋势对照。",
          size=10.0, color=MUTED, line_spacing=0.98)
    ], name="fig_reuse_caption")
    section_heading(s, 6.78, 4.78, 6.00, "评估模型（Tier-1/2）与显式假设", size=13.0)
    add_card(s, 6.78, 5.12, 6.00, 1.78, fill=LIGHT_BG, border=BORDER)
    add_text(s, 6.96, 5.25, 5.66, 1.54, [
        P("从零实现：directive 解析 + 字面枚举 / 因子化求值 + 能量 / 带宽模型；未用官方源码。",
          size=11.6, color=INK, line_spacing=1.0, bullet=True, bullet_color=TEAL, space_after=4),
        P("配置：256 PE、32 GBps、16-bit；层形状、tile 尺寸、能量常数、延迟公式均标为 ASSUMED。",
          size=11.6, color=INK, line_spacing=1.0, bullet=True, bullet_color=ORANGE, space_after=4),
        P("输出：25 组评估（5×5）、dataflow_eval.csv、trend_comparison.json、lab2_validation.csv。",
          size=11.6, color=INK, line_spacing=1.0, bullet=True, bullet_color=TEAL),
    ], name="tier12_notes")
    add_footer(s, 4)


# ----------------------------------------------------------------------------
# Slide 5 — Paper 1 comparison + new finding (lab2_2)
# ----------------------------------------------------------------------------
def slide_05():
    s = new_slide(5, "Paper 1｜复现 vs 论文：差异、原因与 lab2_2 复算")
    section_heading(s, 0.55, 1.12, 6.15, "与论文逐条对照（诚实版）", size=13.2)
    rows = [
        [C("项目"), C("论文"), C("本复现"), C("判定")],
        [C("Tier-0 结构"), C("Fig. 4/5/6、Table 1/2"), C("4 步/72 MAC；A–F 一致；15,552 MAC、36 项全一致"), C("精确", color=TEAL_DARK, bold=True)],
        [C("趋势吻合"), C("晚层 C-P 能量最高、L2 主导；YX-P 带宽前二；自适应更优"),
         C("C-P 17.4 vs 5.6–7.4（L2 占 0.69）；YX-P 3/5 层 bw_req 最高；adaptive 同向"), C("一致", color=TEAL_DARK, bold=True)],
        [C("早层复用"), C("YR-P/KC-P：激活 5.8×、filter 15.17×"), C("激活 2.0×；反向 filter 0.028×"), C("部分/不一致", color=ORANGE_DARK, bold=True)],
        [C("晚层复用"), C("YR-P 与 KC-P 差 <11%"), C("激活 +100%、filter −91.7%"), C("不一致", color=ORANGE_DARK, bold=True)],
        [C("自适应"), C("runtime −37%、能量 −10%"), C("runtime −13.0%、能量 −12.1%"), C("方向一致", color=TEAL_DARK, bold=True)],
        [C("差异原因"), C("缺公式、常数、tile 尺寸与跨簇多播"), C("按文字定义 + 显式假设；不硬凑 5.8× 等数值"), C("缺口", color=ORANGE_DARK, bold=True)],
    ]
    add_table(s, 0.55, 1.46, [0.92, 1.85, 2.33, 1.05], [0.32, 0.50, 0.72, 0.52, 0.48, 0.48, 0.68], rows,
              name="paper1_compare", font_size=10.6, header_size=10.8, first_col_fill=BLUE_TINT)

    add_card(s, 0.55, 5.30, 6.15, 1.64, fill=LIGHT_BG, border=BORDER)
    add_text(s, 0.73, 5.39, 5.80, 0.26, [P("差异来自定义与缺失参数，不是实现误差", size=11.8, bold=True, color=ORANGE_DARK)],
             name="why_diff_title")
    add_text(s, 0.73, 5.70, 5.80, 1.16, [
        P("晚层：YR-P 每有效簇仅 1 行 Y'，权重复用 12；KC-P 为 144（论文读图 ~150）",
          size=10.5, color=INK, line_spacing=1.0, bullet=True, bullet_color=TEAL, space_after=2),
        P("早层：KC-P 仅 3 PE 活跃但权重跨整层 → 12544；YR-P 仅 348（开跨簇多播仍非 15.17×）",
          size=10.5, color=INK, line_spacing=1.0, bullet=True, bullet_color=ORANGE, space_after=2),
        P("Fig. 11 的复用定义 / 分块 Sz 与 fetch 口径未明，无法唯一还原；不硬凑数值。",
          size=10.5, color=INK, line_spacing=1.0, bullet=True, bullet_color=TEAL),
    ], name="why_diff_body")

    # Right: new finding
    section_heading(s, 6.95, 1.12, 5.83, "lab2_2 RTL 9 配置：白盒闭式交叉核对（非论文）", size=13.2)
    add_image(s, ASSETS_DIR / "fig_lab2_pred_vs_measured.png", 6.95, 1.48, 2.36, 2.098, name="fig_lab2_pred")
    add_text(s, 9.46, 1.48, 3.32, 2.10, [
        P(("白盒闭式复算（由 lab2_2 RTL FSM 语义导出）：逐项解释 9/9 实测周期；0% 偏差为构造性，非独立 MAESTRO 预测。", {}), size=10.7, color=INK,
          line_spacing=1.0, bullet=True, bullet_color=TEAL, space_after=4),
        P("naive 峰值下界 ceil(MACs/(P_OC·P_K))：低估 5.26%–60.0%，平均 −30.6%。",
          size=10.7, color=INK, line_spacing=1.0, bullet=True, bullet_color=ORANGE, space_after=4),
        P("9/9 周期由 masked lanes / 分组 occupancy + EMIT drain 解释；并行度越高 naive 越低估。",
          size=10.7, color=INK, line_spacing=1.0, bullet=True, bullet_color=TEAL, space_after=4),
        P("固定层 IN 5×6×2 → OUT 5×6（90 输出，1620 MAC）；9 组 RTL / Genus 快照。",
          size=10.7, color=INK, line_spacing=1.0, bullet=True, bullet_color=ORANGE),
    ], name="lab2_bullets")
    add_image(s, ASSETS_DIR / "fig_lab2_pareto.png", 6.95, 3.80, 5.83, 2.422, name="fig_lab2_pareto")
    add_text(s, 6.95, 6.26, 5.83, 0.68, [
        P("面积感知 ADP = area × cycles：P_OC3_TK2_OVL 最低 10.04M（303 拍 · 33,151 µm² · slack 0.023 ns）；最快的 P_OC3_TK9 仅 150 拍，但 ADP 14.26M（95,090 µm² · slack 0.000 ns）→ MAESTRO 纯能量视角偏向 TK9，面积感知选 OVL。",
          size=10.5, color=INK, line_spacing=1.0)
    ], name="adp_note")
    add_footer(s, 5)


# ----------------------------------------------------------------------------
# Slide 6 — Paper 2 review
# ----------------------------------------------------------------------------
def slide_06():
    s = new_slide(6, "Paper 2｜Karimi et al.（IJCTA 2023）论文 review")

    # Left top: background + compressor
    add_card(s, 0.55, 1.14, 6.05, 1.88, fill=LIGHT_BG, border=BORDER)
    add_text(s, 0.74, 1.24, 5.68, 0.28, [P("背景与核心单元：多列 3,3:2 非精确压缩器", size=13.6, bold=True, color=NAVY)],
             name="p2_comp_title")
    add_text(s, 0.74, 1.56, 5.68, 0.98, [
        P("近似计算：可控误差换延迟 / 面积 / 功耗；归约级是关键路径与门数主体。", size=11.5, color=INK, line_spacing=1.0, space_after=2),
        P("3,3:2：低列 a1–a3（2^k）+ 高列 b1–b3（2^(k+1)）+ Cin；7 输入 / 128 模式，48/128 出错，ED ∈ {−2, −4}，MEDC 13/16，NEDC 0.08125，均低估。",
          size=11.5, color=INK, line_spacing=1.0),
    ], name="p2_comp_body")
    add_rect(s, 0.74, 2.58, 5.68, 0.34, fill=WHITE, line=GREEN_BORDER, line_w=0.75,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12, name="p2_eq_box")
    add_text(s, 0.80, 2.58, 5.56, 0.34, [
        P("Sum = s_a ⊕ Cin  ·  Carry = s_b ∨ c_a ∨ (s_a ∧ Cin)  ·  Cout = c_b",
          size=9.8, color=NAVY, font=MONO, align=PP_ALIGN.CENTER)
    ], name="p2_eq_text", anchor=MSO_ANCHOR.MIDDLE)

    # Left middle: derived compressors
    add_card(s, 0.55, 3.12, 6.05, 1.48, fill=LIGHT_BG, border=BORDER)
    add_text(s, 0.74, 3.21, 5.68, 0.28, [P("7 个派生压缩器（Table 6；全部只低估）", size=13.2, bold=True, color=NAVY)],
             name="p2_derived_title")
    chips1 = [("3,3:2 去 Cin", 1.28), ("3,2:2 去 Cin", 1.28), ("2,3:2", 0.82), ("2,2:2", 0.82)]
    cx = 0.74
    for i, (txt, wd) in enumerate(chips1):
        add_chip(s, cx, 3.55, wd, 0.30, txt, fill=WHITE, color=TEAL_DARK, border=GREEN_BORDER, size=10.3, name=f"dchip1_{i}")
        cx += wd + 0.08
    chips2 = [("1,3:2", 0.82), ("1,2:2", 0.82), ("1,2:2 去 Cin", 1.28)]
    cx = 0.74
    for i, (txt, wd) in enumerate(chips2):
        add_chip(s, cx, 3.91, wd, 0.30, txt, fill=WHITE, color=TEAL_DARK, border=GREEN_BORDER, size=10.3, name=f"dchip2_{i}")
        cx += wd + 0.08
    add_text(s, 0.74, 4.25, 5.68, 0.26, [
        P("8 个 NEDC 全中（0.03125–0.13542）；所有派生压缩器 100% 只低估。", size=10.5, color=MUTED)
    ], name="p2_derived_note")

    # Left bottom: paper claims table
    add_card(s, 0.55, 4.72, 6.05, 2.20, fill=LIGHT_BG, border=BORDER)
    add_text(s, 0.74, 4.80, 5.68, 0.28, [P("论文主张（Table 3 / 4 / 5）", size=13.2, bold=True, color=NAVY)],
             name="p2_claims_title")
    claim_rows = [
        [C("项目"), C("Design #1"), C("Design #2")],
        [C("相对 Dadda\n（延迟/面积/功耗）"), C("−32.5% / −24.4% / −35.8%"), C("−36.5% / −52.7% / −60.6%")],
        [C("误差（Table 4）"), C("MED 297.9 · ER 66.9%"), C("MED 409.7 · ER 94.5%")],
        [C("图像锐化（Table 5）"), C("28.29 dB / 0.9469"), C("22.47 dB / 0.8929")],
    ]
    add_table(s, 0.74, 5.10, [1.80, 1.92, 1.93], [0.44, 0.54, 0.38, 0.38], claim_rows,
              name="paper2_claims_table", font_size=10.5, header_size=10.6, first_col_fill=BLUE_TINT, center_cols=True)

    # Right: designs + critique
    section_heading(s, 6.78, 1.12, 6.00, "两个设计：两级 8×8 无符号近似乘法器", size=13.2)
    add_card(s, 6.78, 1.48, 6.00, 2.12, fill=LIGHT_BG, border=BORDER, accent=TEAL, accent_width=0.065)
    add_chip(s, 6.98, 1.58, 1.08, 0.28, "Design #1", fill=TEAL, color=WHITE, size=10.4, name="d1_badge")
    add_text(s, 8.18, 1.59, 4.45, 0.28, [P("Fig. 8(d) · 4 个精确组件（PDAEP 最优）", size=12.1, bold=True, color=NAVY)],
             name="d1_title", anchor=MSO_ANCHOR.MIDDLE)
    add_text(s, 6.98, 1.97, 5.64, 0.62, [
        P(("Stage 1：", {"bold": True, "color": TEAL_DARK}),
          "7 个非精确盒 + 辅助 HA@3；精确链 4:2@10 → 4:2@11 → 4:2(3PP)@12 → FA@13。",
          size=11.4, color=INK, line_spacing=1.0)
    ], name="d1_line1")
    add_text(s, 6.98, 2.58, 5.64, 0.62, [
        P(("Stage 2：", {"bold": True, "color": TEAL_DARK}),
          "4 个非精确盒——(2,1) 3,2:2 + (4,3)/(6,5)/(8,7) 3,3:2 级联 + 6-bit RCA（列 9..14）。",
          size=11.4, color=INK, line_spacing=1.0)
    ], name="d1_line2")
    add_text(s, 6.98, 3.23, 5.64, 0.24, [
        P("组成：4 个精确组件 + 7 个非精确盒 + helper HA@3；两级归约。", size=10.2, color=MUTED)
    ], name="d1_note")

    add_card(s, 6.78, 3.72, 6.00, 1.64, fill=LIGHT_BG, border=BORDER, accent=ORANGE, accent_width=0.065)
    add_chip(s, 6.98, 3.82, 1.08, 0.28, "Design #2", fill=ORANGE, color=WHITE, size=10.4, name="d2_badge")
    add_text(s, 8.18, 3.83, 4.45, 0.28, [P("Fig. 10(f) · 截断 6 个最低列（k=6）", size=12.1, bold=True, color=NAVY)],
             name="d2_title", anchor=MSO_ANCHOR.MIDDLE)
    add_text(s, 6.98, 4.18, 5.64, 0.30, [
        P(("截断：", {"bold": True, "color": ORANGE_DARK}),
          "在 D1 上截断 6 个最低列（删 21 个 PP）。",
          size=11.3, color=INK, line_spacing=1.0)
    ], name="d2_line1")
    add_text(s, 6.98, 4.48, 5.64, 0.30, [
        P(("Stage 1：", {"bold": True, "color": ORANGE_DARK}),
          "新增精确 FA@7，替换 (7,6)/(6,5)/(5,4) 盒。",
          size=11.3, color=INK, line_spacing=1.0)
    ], name="d2_line2")
    add_text(s, 6.98, 4.82, 5.64, 0.48, [
        P(("Stage 2：", {"bold": True, "color": ORANGE_DARK}),
          "仅剩 1 个 3,3:2 盒 + 行波加法器；以 MED–PDAP 折中选 k=6。",
          size=11.3, color=INK, line_spacing=1.0)
    ], name="d2_line3")

    add_card(s, 6.78, 5.48, 6.00, 1.44, fill=CRIT_BG, border=CRIT_BORDER, accent=ORANGE, accent_width=0.065)
    add_text(s, 6.98, 5.56, 5.62, 0.26, [P("批判性点评", size=13.0, bold=True, color=NAVY)], name="p2_crit_title")
    add_text(s, 6.98, 5.85, 5.62, 1.02, [
        P("结构靠反推：D1/D2 仅点图，无连接表、Cin 级联与 4:2 布尔式。",
          size=10.2, color=INK, line_spacing=1.0, bullet=True, bullet_color=ORANGE, space_after=2),
        P("口径 / 条件缺失：ED 符号与式 (3) 相反、PDAP 标度小 10⁶、ER 无公式；综合与图像条件未给。",
          size=10.2, color=INK, line_spacing=1.0, bullet=True, bullet_color=ORANGE, space_after=2),
        P("反例：[13] NED 18.3e-3 劣于 D2，PSNR 31.86 vs 22.47 dB。",
          size=10.2, color=INK, line_spacing=1.0, bullet=True, bullet_color=ORANGE),
    ], name="p2_crit_body")
    add_footer(s, 6)


# ----------------------------------------------------------------------------
# Slide 7 — Paper 2 reproduction (RTL + synthesis + error)
# ----------------------------------------------------------------------------
def slide_07():
    s = new_slide(7, "Paper 2 复现｜RTL 穷举 + Genus 综合 + 误差黄金门")

    section_heading(s, 0.55, 1.12, 6.15, "误差黄金门：压缩器精确，乘法器 MED 部分匹配", size=13.0)
    rows = [
        [C("检查项"), C("论文"), C("本复现"), C("判定")],
        [C("Table 1/6"), C("48/128；8 个 NEDC"), C("完全一致；NEDC 0.08125；全部低估"), C("精确", color=TEAL_DARK, bold=True)],
        [C("D1 / D2 ER"), C("66.9% / 94.5%"), C("66.954% / 94.446%"), C("数值匹配", color=TEAL_DARK, bold=True)],
        [C("D1 MED/NED"), C("297.9 / 4.58e-3"), C("353.70 / 5.44e-3（+18.7%）"), C("不匹配", color=ORANGE_DARK, bold=True)],
        [C("D2 MED/NED"), C("409.7 / 6.30e-3"), C("428.53 / 6.59e-3（+4.6%）"), C("不匹配", color=ORANGE_DARK, bold=True)],
        [C("RTL 穷举"), C("—"), C("65,536 向量：Xcelium 15/15、VCS 3/3 PASS（14 近似 + Dadda）"), C("通过", color=TEAL_DARK, bold=True)],
    ]
    add_table(s, 0.55, 1.42, [1.15, 1.45, 2.70, 0.85], [0.30, 0.44, 0.32, 0.40, 0.40, 0.44], rows,
              name="golden_gate_table", font_size=10.5, header_size=10.7, first_col_fill=BLUE_TINT)
    add_text(s, 0.55, 3.76, 6.15, 0.22, [
        P("图：Fig. 8 扫描复现；Dadda 精确基线 0 mismatch；RTL 与 Python 黄金逐位一致。",
          size=10.0, color=MUTED)
    ], name="fig8_caption")
    add_image(s, ASSETS_DIR / "fig8_sweep.png", 0.55, 3.99, 5.45, 2.907, name="fig8_sweep")

    section_heading(s, 6.88, 1.12, 5.90, "Genus GPDK045 综合：相对 Dadda 的比值", size=13.0)
    ppa_rows = [
        [C("设计"), C("延迟"), C("面积"), C("功耗")],
        [C("D1 本复现"), C("−30.5%"), C("−11.4%"), C("−5.8%")],
        [C("D1 论文"), C("−32.5%"), C("−24.4%"), C("−35.8%")],
        [C("D2 本复现"), C("−34.5%"), C("−45.1%"), C("−40.2%")],
        [C("D2 论文"), C("−36.5%"), C("−52.7%"), C("−60.6%")],
    ]
    # emphasise our rows
    for c in range(4):
        ppa_rows[1][c]["bold"] = True
        ppa_rows[3][c]["bold"] = True
        ppa_rows[1][c]["color"] = NAVY
        ppa_rows[3][c]["color"] = NAVY
    for c in range(1, 4):
        ppa_rows[2][c]["color"] = MUTED
        ppa_rows[4][c]["color"] = MUTED
    add_table(s, 6.88, 1.42, [1.55, 1.45, 1.45, 1.45], [0.30, 0.34, 0.34, 0.34, 0.34], ppa_rows,
              name="ppa_table", font_size=11.0, header_size=11.0, first_col_fill=BLUE_TINT, center_cols=True)
    add_text(s, 6.88, 3.14, 5.90, 0.50, [
        P("GPDK045 typical 1.2 V vs 论文 DC 45 nm 1 V；排序 D2 < D1 < Dadda 一致，延迟比例接近；面积 / 功耗降幅小于论文（无向量默认活动度）。",
          size=10.1, color=MUTED, line_spacing=1.0)
    ], name="ppa_note")

    section_heading(s, 6.88, 3.74, 5.90, "扫描与断言：趋势全部复现", size=13.0)
    add_text(s, 6.88, 4.08, 5.90, 1.94, [
        P("PDAEP 最小在 4 个精确部件：3.97（论文 74.43，论文标度）；5 个起回升。",
          size=11.2, color=INK, line_spacing=1.0, bullet=True, bullet_color=TEAL, space_after=4),
        P("第 5 个部件：MED 353.7 → 500.9（+41.6%）；RCA 6→4 格，延迟 1.121 → 0.914 ns。",
          size=11.2, color=INK, line_spacing=1.0, bullet=True, bullet_color=ORANGE, space_after=4),
        P("截断 k=1..7：MED 354.1 → 544.5 严格递增；PDAP 10.77 → 2.37 严格递减。",
          size=11.2, color=INK, line_spacing=1.0, bullet=True, bullet_color=TEAL, space_after=4),
        P("D2（k=6）：MED 428.5（1.21×D1；论文 1.375×）；PDAP/D1 ≈ 0.371（论文 0.361）。",
          size=11.2, color=INK, line_spacing=1.0, bullet=True, bullet_color=ORANGE),
    ], name="sweep_checks")
    add_card(s, 6.88, 5.92, 5.90, 1.00, fill=GREEN_BG, border=GREEN_BORDER, accent=TEAL, accent_width=0.06)
    add_text(s, 7.06, 6.00, 5.60, 0.84, [
        P("结论：压缩器 / RTL / 综合趋势全部复现；Table 4 仅 ER 数值匹配（分配间跨度 5–6 pp，非强证据），MED 偏高 +18.7% / +4.6%；本流程 PDAEP 最小移到 k=7，论文选 k=6。",
          size=10.8, color=INK, line_spacing=1.0)
    ], name="p2_conclusion", anchor=MSO_ANCHOR.MIDDLE)
    add_footer(s, 7)


# ----------------------------------------------------------------------------
# Slide 8 — Paper 2 applications + new findings
# ----------------------------------------------------------------------------
def slide_08():
    s = new_slide(8, "Paper 2 复现｜图像锐化、误差图样与新发现")
    section_heading(s, 0.55, 1.12, 6.05, "图像锐化（6 张互异替代图 384×284）", size=13.2)
    rows = [
        [C("方法"), C("论文 Table 5"), C("本复现（6 互异图）"), C("5 图均值*")],
        [C("Design #1"), C("28.29 dB / 0.9469"), C("29.95 dB / 0.9686"), C("27.92 dB")],
        [C("Design #2"), C("22.47 dB / 0.8929"), C("24.19 dB / 0.9273"), C("23.36 dB")],
    ]
    add_table(s, 0.55, 1.48, [0.92, 1.65, 1.95, 1.53], [0.32, 0.40, 0.40], rows,
              name="image_table", font_size=11.0, header_size=10.8, first_col_fill=BLUE_TINT, center_cols=True)
    add_text(s, 0.55, 2.64, 6.05, 0.44, [
        P("S = I + 1.5(I − B)（5×5 高斯核，和 273）；*去掉 hubble。替代图 6 张两两互异：astronaut / coffee / chelsea / rocket / stereo_motorcycle / hubble_deep_field。",
          size=10.0, color=MUTED, line_spacing=1.0)
    ], name="image_note")

    section_heading(s, 0.55, 3.14, 6.05, "新发现（三个可检验结果）", size=13.2)
    card_x, card_w, card_h = 0.55, 6.05, 1.12
    findings = [
        ("a｜单边低估与常值偏置：14 个近似变体 100% 低估",
         "14 个近似变体（+ 精确 Dadda 参照）100% 只低估；b=median(ED) 附近：MED 降 D1 −9.6%（353.7→319.7）/ D2 −25.0%，ER 升 86.5% / 99.7%；D1 无 DC 补偿 PSNR 29.95→21.09 dB，补偿后无净收益。",
         ORANGE),
        ("b｜核加权 MED 与图像 PSNR 相关性最强（n=14 近似变体）",
         "核加权 MED Spearman −0.824（p=0.0003），强于全局 MED/NED −0.675（p=0.0081）、ER −0.248（p=0.392）、MED_small_0_41 −0.064 与 MaxED +0.586；D1/D2 在 ≤41 的 MED 差 2.7×，PSNR 29.95 vs 24.19 dB。",
         TEAL),
        ("c｜PP 分配敏感性：图未规定 A_iB_j→点，MED 无法与 ER 同时复现",
         "按行序分配 ER 数值匹配 66.95% / 94.45%（分配间跨度 5–6 pp，非强证据）；8192 种掩码下 D1 MED 280–354；已实现脚本系统搜索（含 9534 唯一两交换）+ 独立复核均未找到同时匹配 D1+D2 的分配（随机分配下 D2−D1 仅 74.8–79.4，论文 111.8）。",
         NAVY),
    ]
    for i, (head, body, accent) in enumerate(findings):
        y = 3.48 + i * (card_h + 0.06)
        add_card(s, card_x, y, card_w, card_h, fill=LIGHT_BG, border=BORDER, accent=accent, accent_width=0.06)
        add_text(s, card_x + 0.18, y + 0.07, card_w - 0.30, 0.26,
                 [P(head, size=11.5, bold=True, color=NAVY)], name=f"finding_head_{i}",
                 anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, card_x + 0.18, y + 0.35, card_w - 0.30, 0.73,
                 [P(body, size=10.6, color=INK, line_spacing=1.0)], name=f"finding_body_{i}")

    add_image(s, ASSETS_DIR / "fig_image_psnr_ssim.png", 6.78, 1.12, 6.00, 2.216, name="fig_image_psnr_ssim")
    add_text(s, 6.78, 3.36, 6.00, 0.38, [
        P("图：14 个近似变体在 6 张互异替代图上的平均 PSNR / SSIM（红 D1、橙 D2；精确 Dadda 参考未画入）。",
          size=10.0, color=MUTED, line_spacing=0.98)
    ], name="fig_img_caption")
    add_image(s, ASSETS_DIR / "fig_operand_profile.png", 7.08, 3.84, 5.40, 2.70, name="fig_operand_profile")
    add_text(s, 6.78, 6.56, 6.00, 0.38, [
        P("图：MED 随操作数幅度分箱变化；D2 相对误差在 ≤41 为 26.3%（D1 为 9.8%），小操作数误差被高斯核系数放大。",
          size=10.0, color=MUTED, line_spacing=0.98)
    ], name="fig_profile_caption")
    add_footer(s, 8)


# ----------------------------------------------------------------------------
# Slide 9 — Comparison & lessons learned
# ----------------------------------------------------------------------------
def slide_09():
    s = new_slide(9, "两篇论文对比与 AI 复现反思")
    rows = [
        [C("维度"), C("MAESTRO（MICRO 2019）"), C("Karimi et al.（IJCTA 2023）")],
        [C("领域 / 焦点"), C("体系结构：DNN 数据流统一表示；复用 / 性能 / 成本解析模型 + DSE"),
         C("数字电路：多列非精确压缩器 + 8×8 近似乘法器 + 图像锐化")],
        [C("论文产出"), C("3 类指令 + 5 引擎；DSE 工具；MAERI RTL / Eyeriss 报告值验证"),
         C("1 个基础 + 7 个派生压缩器；2 个两级乘法器；Table 3/4/5")],
        [C("复现产物"), C("maestro_lite：Python 模型（无 RTL）；Fig.4–6、Table 3×5、lab2"),
         C("karimi_mult：Python 黄金模型 + 15 个 RTL 设计（14 近似 + Dadda）及 RTL 仿真、Genus 综合与图像")],
        [C("复现保真度"), C("结构 Tier-0 精确；数值 / 趋势部分一致（未与官方源码对照）"),
         C("压缩器 / ER / RTL 精确；Table 4 MED +18.7% / +4.6%，PPA 仅比比例")],
        [C("关键结果与新发现"), C("lab2_2：白盒闭式复算（非独立预测）逐项解释 9/9 周期；naive 下界低估 −5.26%~−60.0%；ADP 选 OVL 10.04M vs 最快 TK9 14.26M"),
         C("14 个近似变体全部只低估；核加权 MED 与 PSNR 相关最强（−0.824，p=0.0003）；PP 分配无法同时复现 Table 4")],
        [C("可复现性障碍"), C("关键函数无闭式；能量常数 / 层形状 / tile 未给；论文内部数字不一致"),
         C("图-only 网表；PP 映射 / Cin 细节未定义；综合与图像预处理条件缺失")],
    ]
    add_table(s, 0.55, 1.14, [1.55, 5.34, 5.343], [0.34, 0.48, 0.48, 0.50, 0.50, 0.62, 0.50], rows,
              name="compare_table", font_size=11.2, header_size=11.4, first_col_fill=BLUE_TINT)

    section_heading(s, 0.55, 4.74, 6.0, "经验教训（Lessons learned）", size=13.2)
    cards = [
        ("01", "缺失处写明假设", "公式、常数、PP 连线不臆造；严格区分论文报告与自算结果", TEAL),
        ("02", "工具即裁判", "穷举 65,536 向量、Xcelium、VCS、Genus、python-pptx 页数检查，只认输出。", ORANGE),
        ("03", "独立 reviewer", "numeric / structural / tool-replay / prose 分角色审计，发现真实结构 / 数值错误。", TEAL),
        ("04", "诚实报告不匹配", "不硬凑 297.9 / 5.8×；保留差异、证据与原因，Table 4 与复用差异均如实呈现。", ORANGE),
        ("05", "可追溯与冻结", "每波次 git 检查点；评审单引用短哈希，证据落盘 results/", NAVY),
    ]
    cw = (CW - 4 * 0.14) / 5
    for i, (no, title, body, accent) in enumerate(cards):
        x = ML + i * (cw + 0.14)
        y = 5.10
        add_card(s, x, y, cw, 1.82, fill=LIGHT_BG, border=BORDER, accent=accent, accent_width=0.06)
        add_text(s, x + 0.18, y + 0.10, 0.50, 0.32, [P(no, size=16.5, bold=True, color=accent)], name=f"lesson_no_{i}")
        add_text(s, x + 0.68, y + 0.13, cw - 0.80, 0.28, [P(title, size=11.8, bold=True, color=NAVY)],
                 name=f"lesson_title_{i}", anchor=MSO_ANCHOR.MIDDLE)
        add_text(s, x + 0.18, y + 0.50, cw - 0.28, 1.20, [P(body, size=10.8, color=INK, line_spacing=1.0)],
                 name=f"lesson_body_{i}")
    add_footer(s, 9)


# ----------------------------------------------------------------------------
# Slide 10 — Takeaways, limitations, references
# ----------------------------------------------------------------------------
def slide_10():
    s = new_slide(10, "总结与展望")
    section_heading(s, 0.55, 1.12, 6.15, "四点结论", size=13.2)
    items = [
        ("01", TEAL, "结构可精确复现：MAESTRO Fig.4/5/6 与 Karimi 压缩器 / ER / RTL 均对齐；MAC 守恒与单边低估是最好的实现自检。"),
        ("02", ORANGE, "数值复现有边界：公式、常数、PP 连线、综合条件缺失时，只能诚实报告趋势与差异，不硬凑论文数字。"),
        ("03", TEAL, "评估口径决定结论：MAESTRO 用 ADP 选 OVL（10.04M）而非最快 TK9（14.26M）；Karimi 用 PDAEP 选 D1、PDAP 选 D2。"),
        ("04", ORANGE, "误差图样比均值更重要：核加权 MED 与 PSNR 的 Spearman −0.824（p=0.0003）最强，优于全局 MED −0.675、ER −0.248；偏置修正无免费午餐。"),
    ]
    for i, (no, col, text) in enumerate(items):
        y = 1.48 + i * 0.72
        add_text(s, 0.55, y + 0.02, 0.48, 0.32, [P(no, size=16.5, bold=True, color=col)], name=f"take_no_{i}")
        add_text(s, 1.10, y, 5.60, 0.68, [P(text, size=12.5, color=INK, line_spacing=1.02)], name=f"take_body_{i}")

    add_card(s, 0.55, 4.52, 6.15, 2.40, fill=LIGHT_BG, border=BORDER, accent=ORANGE, accent_width=0.065)
    add_text(s, 0.76, 4.62, 5.78, 0.28, [P("局限与下一步", size=12.8, bold=True, color=NAVY)], name="limits_title")
    add_text(s, 0.76, 4.96, 5.78, 1.84, [
        P("MAESTRO：层形状、tile 尺寸、能量 / 延迟常数均为假设；未与官方开源实现逐项对照；Table 5 / Fig. 13 未复现。",
          size=10.8, color=INK, line_spacing=1.0, bullet=True, bullet_color=TEAL, space_after=3),
        P("Karimi：综合 GPDK045 1.2 V vs 论文 45 nm 1 V；功耗用默认活动度，仅比比例；图像为 6 张互异替代图（LIS 离线不可得）。",
          size=10.8, color=INK, line_spacing=1.0, bullet=True, bullet_color=ORANGE, space_after=3),
        P("不确定项：PP 分配与 Cin 级联含反推成分；Table 4 MED 差异已系统排查，未闭环到原值。",
          size=10.8, color=INK, line_spacing=1.0, bullet=True, bullet_color=TEAL, space_after=3),
        P("下一步：官方 MAESTRO 源码对照；原 LIS 图像集与更多 PP 分配证据；把 ADP / 核加权 MED 纳入后续 DSE 与近似算术评估。",
          size=10.8, color=INK, line_spacing=1.0, bullet=True, bullet_color=ORANGE),
    ], name="limits_body")

    section_heading(s, 6.95, 1.12, 5.83, "参考文献与资源", size=13.2)
    refs = [
        "[1] H. Kwon, P. Chatarasi, M. Pellauer, A. Parashar, V. Sarkar, T. Krishna. “Understanding Reuse, Performance, and Hardware Cost of DNN Dataflows: A Data-Centric Approach Using MAESTRO.” MICRO 2019, pp. 754–768. DOI: 10.1145/3352460.3358252；arXiv:1805.02566.",
        "[2] F. Karimi, R. Faghih Mirzaee, A. Fakeri-Tabrizi, A. Roohi. “Design and evaluation of ultra-fast 8-bit approximate multipliers using novel multicolumn inexact compressors.” IJCTA 51(7): 3454–3479, 2023. DOI: 10.1002/cta.3613；arXiv:2107.11881.",
        "[3] MAESTRO 项目页：https://maestro.ece.gatech.edu/；官方仓库：https://github.com/maestro-project/maestro",
        "[4] 本组复现仓库：" + REPO_SHORT,
        "[5] 相关脉络：Timeloop（ISPASS 2019，DOI: 10.1109/ISPASS.2019.00042）；Accelergy（ICCAD 2019，DOI: 10.1109/ICCAD45719.2019.8942149）；EvoApproxLib（IEEE JETCAS 2020，DOI: 10.1109/JETCAS.2020.3032495）。",
        "[6] 书目与链接核查：Crossref / arXiv / OpenAlex / GitHub API，2026-12-16；Crossref 被引：MAESTRO 296、Karimi 10。",
    ]
    add_text(s, 6.95, 1.46, 5.83, 4.85, [
        P(ref, size=10.8, color=INK, line_spacing=1.02, space_after=6, hanging=0.30) for ref in refs
    ], name="refs_body")
    add_text(s, 6.95, 6.36, 5.83, 0.34, [P("谢谢 · 欢迎提问与指正", size=13, bold=True, color=TEAL_DARK)],
             name="closing")
    add_footer(s, 10)


# ----------------------------------------------------------------------------
# Build / QA / export
# ----------------------------------------------------------------------------
def check_geometry():
    for g in GEOM_RECORDS:
        if g["x"] < 0.45 or g["y"] < 0.10 or g["x"] + g["w"] > 12.88 or g["y"] + g["h"] > 7.04:
            issue(f"[slide {g['slide']:02d}] {g['kind']} out of safe area: {g['name']} ({g['x']:.2f},{g['y']:.2f},{g['w']:.2f},{g['h']:.2f})")


def print_qa_report(slide_count: int):
    print(f"SLIDE_COUNT: {slide_count}")
    if slide_count > 10:
        issue(f"slide count {slide_count} exceeds 10")
    # summary of text boxes (min slack) and font sizes
    sizes = []
    for r in TEXT_RECORDS:
        pass
    print(f"TEXT_BOXES_CHECKED: {len(TEXT_RECORDS)}  TABLES_CHECKED: {sum(1 for g in GEOM_RECORDS if g['kind']=='table')}  IMAGES_CHECKED: {len(IMAGE_RECORDS)}")
    if ISSUES:
        print(f"LAYOUT_ISSUES: {len(ISSUES)}")
        for msg in ISSUES:
            print("  - " + msg)
    else:
        print("LAYOUT_ISSUES: 0")
    # print the tightest text boxes for diagnostics
    tight = sorted([r for r in TEXT_RECORDS if r["kind"] in ("text", "table_cell")],
                   key=lambda r: r["eff_h"] - r["est"])[:8]
    print("TIGHTEST_BOXES (slack in inches):")
    for r in tight:
        print(f"  s{r['slide']:02d} {r['name']}: slack={r['eff_h']-r['est']:+.2f} (est {r['est']:.2f}/{r['eff_h']:.2f})")


def export_and_render():
    ps1 = SLIDES_DIR / "export_pdf.ps1"
    print("Exporting PDF via Microsoft PowerPoint COM ...")
    subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps1)],
                   check=True)
    import fitz  # PyMuPDF
    doc = fitz.open(PDF_PATH)
    pdf_pages = doc.page_count
    print(f"PDF_PAGES: {pdf_pages}")
    if pdf_pages != len(prs.slides):
        raise RuntimeError(f"PDF page count {pdf_pages} != slide count {len(prs.slides)}")
    RENDER_DIR.mkdir(exist_ok=True)
    for i, page in enumerate(doc):
        pix = page.get_pixmap(dpi=150, alpha=False)
        out = RENDER_DIR / f"slide_{i+1:02d}.png"
        pix.save(str(out))
    print(f"RENDERED_PNG: {pdf_pages} pages -> {RENDER_DIR}")


def build():
    global prs
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)
    prs.core_properties.title = "数字电路与芯片架构论文 review 与 AI 复现"
    prs.core_properties.author = "第 12 组"
    prs.core_properties.subject = "MAESTRO (MICRO 2019) 与 Karimi et al. (IJCTA 2023) 论文 review 与 AI 复现"
    prs.core_properties.keywords = "MAESTRO; 近似乘法器; 论文复现; AI 辅助; 第12组"
    prs.core_properties.comments = "Generated by slides/build_ppt.py (python-pptx). 2026-12-16."
    for fn in (slide_01, slide_02, slide_03, slide_04, slide_05, slide_06, slide_07, slide_08, slide_09, slide_10):
        fn()
    check_geometry()
    slide_count = len(prs.slides)
    if slide_count != TOTAL_SLIDES:
        issue(f"expected {TOTAL_SLIDES} slides, got {slide_count}")
    prs.save(PPTX_PATH)
    print(f"SAVED: {PPTX_PATH} ({PPTX_PATH.stat().st_size} bytes)")
    print_qa_report(slide_count)
    return slide_count


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true", help="exit non-zero if layout issues are found")
    ap.add_argument("--export", action="store_true", help="export PDF via PowerPoint COM and render PNGs")
    args = ap.parse_args()
    build()
    if args.strict and ISSUES:
        sys.exit(2)
    if args.export:
        if ISSUES:
            print("WARNING: exporting despite layout issues.")
        export_and_render()
