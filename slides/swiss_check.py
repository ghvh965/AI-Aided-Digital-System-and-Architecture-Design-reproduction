# -*- coding: utf-8 -*-
"""Static layout checker for the Swiss deck (text fit, table rows, overlaps).

Reads the saved .pptx, estimates wrapped text height with real Windows font
metrics (Arial + Microsoft YaHei via Pillow) and reports overflow / overlap /
out-of-grid boxes. Usage: python swiss_check.py Review_team12.pptx
"""
import sys
from pptx import Presentation
from pptx.oxml.ns import qn
from PIL import ImageFont

EMU = 914400.0
FONT_DIR = "C:/Windows/Fonts/"
FILES = {("Arial", False): "arial.ttf", ("Arial", True): "arialbd.ttf",
         ("Microsoft YaHei", False): "msyh.ttc", ("Microsoft YaHei", True): "msyhbd.ttc"}
_CACHE = {}
CLOSE = "，。、；：？！）」』】》”’·"
OPEN = "（「『【《“‘"


def _font(name, bold):
    key = (name, bold)
    if key not in _CACHE:
        _CACHE[key] = ImageFont.truetype(FONT_DIR + FILES[key], 100)
    return _CACHE[key]


def _is_cjk(ch):
    o = ord(ch)
    return (0x2E80 <= o <= 0x9FFF) or (0xF900 <= o <= 0xFAFF) or (0xFF00 <= o <= 0xFFEF) or (0x3000 <= o <= 0x303F)


def _char_w(ch, latin, ea, bold, size):
    face = ea if _is_cjk(ch) else latin
    f = _font("Microsoft YaHei" if face == "Microsoft YaHei" else "Arial", bold)
    return f.getlength(ch) * size / 100.0


def _run_style(r):
    rPr = r.find(qn('a:rPr'))
    size, bold, latin, ea = 18.0, False, "Arial", "Microsoft YaHei"
    if rPr is not None:
        if rPr.get('sz'):
            size = int(rPr.get('sz')) / 100.0
        bold = rPr.get('b') in ('1', 'true')
        lat = rPr.find(qn('a:latin'))
        if lat is not None and lat.get('typeface'):
            latin = lat.get('typeface')
        e = rPr.find(qn('a:ea'))
        if e is not None and e.get('typeface'):
            ea = e.get('typeface')
    t = r.find(qn('a:t'))
    return (t.text or "" if t is not None else ""), size, bold, latin, ea


def _units(chars):
    units, buf, bw = [], "", 0.0
    for ch, w in chars:
        if ch in CLOSE and (buf or units):
            if buf:
                buf += ch
                bw += w
            else:
                t, uw = units[-1]
                units[-1] = (t + ch, uw + w)
        elif _is_cjk(ch):
            if buf:
                units.append((buf, bw))
                buf, bw = "", 0.0
            units.append((ch, w))
        elif ch == " ":
            buf += ch
            bw += w
            units.append((buf, bw))
            buf, bw = "", 0.0
        else:
            buf += ch
            bw += w
    if buf:
        units.append((buf, bw))
    return units


def _wrap_count(units, width_pt):
    lines, cur = 1, 0.0
    for text, w in units:
        if cur + w <= width_pt + 0.01:
            cur += w
        elif w > width_pt + 0.01:
            for ch in text:
                cw = w / max(1, len(text))
                if cur + cw > width_pt + 0.01 and cur > 0.01:
                    lines += 1
                    cur = 0.0
                cur += cw
        else:
            lines += 1
            cur = w
    return lines


def _para_info(p, width_pt, safety=0.92):
    pPr = p.find(qn('a:pPr'))
    ls, before, after = 1.0, 0.0, 0.0
    if pPr is not None:
        el = pPr.find(qn('a:lnSpc'))
        if el is not None and el.find(qn('a:spcPct')) is not None:
            ls = int(el.find(qn('a:spcPct')).get('val')) / 100000.0
        el = pPr.find(qn('a:spcBef'))
        if el is not None and el.find(qn('a:spcPts')) is not None:
            before = int(el.find(qn('a:spcPts')).get('val')) / 100.0
        el = pPr.find(qn('a:spcAft'))
        if el is not None and el.find(qn('a:spcPts')) is not None:
            after = int(el.find(qn('a:spcPts')).get('val')) / 100.0
    chars, max_cjk, max_lat, text = [], 0.0, 0.0, ""
    for r in p.findall(qn('a:r')):
        t, size, bold, latin, ea = _run_style(r)
        text += t
        for ch in t:
            chars.append((ch, _char_w(ch, latin, ea, bold, size)))
            if _is_cjk(ch):
                max_cjk = max(max_cjk, size)
            else:
                max_lat = max(max_lat, size)
    if not chars:
        return 0.0, 0.0, 0.0, ""
    factor = 1.34 if max_cjk > 0 else 1.17
    # calibrated on PowerPoint renders: YaHei line pitch ~1.21 em * spacing
    lh = max(max_cjk * 1.21, max_lat * 1.16) * ls
    # Calibrated on PowerPoint renders: textboxes wrap ~8% earlier than raw font
    # metrics (safety 0.92); table cells matched raw metrics (safety 1.0).
    n = _wrap_count(_units(chars), width_pt * safety)
    return n * lh + before + after, lh, after, text


def _frame_height(tf_el, width_in, is_cell=False):
    body = tf_el.find(qn('a:txBody'))
    if body is None:
        body = tf_el
    paras = body.findall(qn('a:p'))
    total, texts, lh_last, after_last = 0.0, [], 0.0, 0.0
    lasts = [p for p in paras]
    for i, p in enumerate(lasts):
        h, lh, after, text = _para_info(p, width_in * 72.0, 1.0 if is_cell else 0.92)
        total += h
        texts.append(text)
        lh_last, after_last = lh, after
    return total / 72.0, "\n".join(t for t in texts if t), lh_last / 72.0


def _body_insets(tf_el):
    body = tf_el.find(qn('a:txBody'))
    if body is None:
        return 0, 0, 0, 0
    bp = body.find(qn('a:bodyPr'))
    if bp is None:
        return 0, 0, 0, 0
    return [int(bp.get(k, d)) / EMU for k, d in (("lIns", 91440), ("rIns", 91440), ("tIns", 45720), ("bIns", 45720))]


def sim_lines(text, width_in, size=10.5, bold=False, latin="Arial", ea="Microsoft YaHei"):
    """Greedy line split (for checking punctuation-at-line-start before rendering)."""
    chars = [(ch, _char_w(ch, latin, ea, bold, size)) for ch in text]
    lines, cur, curw = [], "", 0.0
    for t, w in _units(chars):
        if curw + w <= width_in * 72 + 0.01:
            cur += t
            curw += w
        else:
            if cur:
                lines.append(cur)
            cur, curw = t, w
    if cur:
        lines.append(cur)
    return lines


def check(path, verbose=False):
    prs = Presentation(path)
    issues, stats = [], {"tb": 0, "tbl": 0, "pic": 0, "cells": 0}
    for si, slide in enumerate(prs.slides, 1):
        boxes = []          # (name, x, y, w, h, kind)
        for sh in slide.shapes:
            nm = sh.name
            if sh.left is None:
                continue
            x, y, w, h = sh.left / EMU, sh.top / EMU, sh.width / EMU, sh.height / EMU
            if sh.has_table:
                stats["tbl"] += 1
                tbl = sh.table
                boxes.append((nm, x, y, w, h, "table"))
                for ri, row in enumerate(tbl.rows):
                    need = 0.0
                    for ci, cell in enumerate(row.cells):
                        tcPr = cell._tc.find(qn('a:tcPr'))
                        ml = int(tcPr.get('marL', 91440)) / EMU if tcPr is not None else 0.1
                        mr = int(tcPr.get('marR', 91440)) / EMU if tcPr is not None else 0.1
                        mt = int(tcPr.get('marT', 45720)) / EMU if tcPr is not None else 0.05
                        mb = int(tcPr.get('marB', 45720)) / EMU if tcPr is not None else 0.05
                        est, text, _ = _frame_height(cell._tc, tbl.columns[ci].width / EMU - ml - mr, True)
                        stats["cells"] += 1
                        need = max(need, est + mt + mb)
                    rh = row.height / EMU
                    if need > rh + 0.03:
                        issues.append("s%02d table %s r%d needs %.2f > row %.2f" % (si, nm, ri, need, rh))
            elif sh.shape_type == 13 or nm.startswith("Picture") or nm.startswith("fig"):
                stats["pic"] += 1
                boxes.append((nm, x, y, w, h, "pic"))
            elif sh.has_text_frame and sh.text_frame.text.strip():
                stats["tb"] += 1
                li, ri, ti, bi = _body_insets(sh._element)
                est, text, lh = _frame_height(sh._element, w - li - ri)
                if est > h + 0.03:
                    issues.append("s%02d text %s overflow: est %.2f > h %.2f (w %.2f) :: %s"
                                  % (si, nm, est, h, w, text.replace("\n", " / ")[:48]))
                boxes.append((nm, x, y, w, h, "text"))
                if x < 0.70 or x + w > 12.62 or y + h > 7.33:
                    issues.append("s%02d text %s outside grid: x %.2f..%.2f y %.2f..%.2f" % (si, nm, x, x + w, y, y + h))
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                ox = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
                oy = min(a[2] + a[4], b[2] + b[4]) - max(a[2], b[2])
                if ox > 0.03 and oy > 0.03:
                    if a[5] == "table" and b[5] == "table":
                        continue
                    issues.append("s%02d overlap %s(%s) x %s(%s): %.2f x %.2f in"
                                  % (si, a[0], a[5], b[0], b[5], ox, oy))
    print("SLIDES: %d  textboxes: %d  tables: %d  cells: %d  pictures: %d"
          % (len(prs.slides), stats["tb"], stats["tbl"], stats["cells"], stats["pic"]))
    if issues:
        print("ISSUES: %d" % len(issues))
        for m in issues:
            print("  - " + m)
    else:
        print("ISSUES: 0")
    return issues


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    p = sys.argv[1] if len(sys.argv) > 1 else "Review_team12.pptx"
    sys.exit(1 if check(p) else 0)
