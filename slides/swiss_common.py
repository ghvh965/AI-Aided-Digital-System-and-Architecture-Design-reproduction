# -*- coding: utf-8 -*-
"""Swiss International Style primitives for the 10-slide review deck.

Palette: paper #FAFAF8, ink #0A0A0A, single IKB accent #002FA7, neutral grey
#555555, hairline rule #D8D8D4. Straight corners, no shadows, no gradients.
Grid: 13.333 x 7.5 in, left/right margin 0.75 in, title axis y=0.55 in.
"""
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn, nsdecls
from pptx.oxml import parse_xml

# ---------------------------------------------------------------- palette ---
PAPER = "FAFAF8"
INK = "0A0A0A"
GREY = "555555"
RULE = "D8D8D4"
IKB = "002FA7"
WHITE = "FFFFFF"
IKB_TINT = "0E3DB5"          # tone-on-tone watermark on the IKB cover
FONT_LAT = "Arial"
FONT_CJK = "Microsoft YaHei"

# ------------------------------------------------------------------- grid ---
SW, SH = 13.333, 7.5
ML, MR = 0.75, 0.75
CW = SW - ML - MR            # 11.833 in
RIGHT = SW - MR              # 12.583 in
TOTAL = 10
FOOTER_TEXT = "第 12 组 · 论文 review 与 AI 复现"


def C(h):
    return RGBColor.from_string(h.strip().lstrip("#").upper())


# ------------------------------------------------------------- primitives ---
def rect(slide, x, y, w, h, fill=None, line=None, line_w=0.75, name=None):
    """Straight-corner rectangle: solid fill and/or hairline border, no shadow."""
    sp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sp.shadow.inherit = False
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid()
        sp.fill.fore_color.rgb = C(fill)
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = C(line)
        sp.line.width = Pt(line_w)
    if name:
        sp.name = name
    return sp


def rule(slide, x, y, w, color=RULE, weight=0.75):
    """Horizontal hairline drawn as a thin filled bar (height = weight pt)."""
    return rect(slide, x, y, w, weight / 72.0, fill=color, name="rule")


def vrule(slide, x, y, h, color=RULE, weight=0.75):
    """Vertical hairline drawn as a thin filled bar."""
    return rect(slide, x, y, weight / 72.0, h, fill=color, name="vrule")


def fill_bg(slide, color=PAPER):
    sp = rect(slide, 0, 0, SW, SH, fill=color, name="bg")
    sp._element.getparent().remove(sp._element)
    slide.shapes._spTree.insert(2, sp._element)
    return sp


def picture(slide, path, x, y, w=None, h=None, border=RULE, border_w=1.0, name=None):
    """Insert a figure at (x, y) by width or height; straight thin grey frame."""
    if w is not None:
        pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w))
    else:
        pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), height=Inches(h))
    pw, ph = pic.width / 914400.0, pic.height / 914400.0
    if border:
        rect(slide, x, y, pw, ph, fill=None, line=border, line_w=border_w, name="frame")
    if name:
        pic.name = name
    return pic, ph


# --------------------------------------------------------- rich text API ----
def P(text="", *, size=None, color=None, bold=None, font=None, spc=None,
      align=None, line=None, before=None, after=None):
    """Paragraph spec built from one plain text run."""
    return {"runs": [(text, {})], "size": size, "color": color, "bold": bold,
            "font": font, "spc": spc, "align": align, "line": line,
            "before": before, "after": after}


def PR(runs, **kw):
    """Paragraph spec built from explicit runs [(text, style_dict), ...]."""
    d = P("", **kw)
    d["runs"] = runs
    return d


def _apply_run(run, text, st, d):
    run.text = text
    size = st.get("size", d["size"])
    color = st.get("color", d["color"])
    bold = st.get("bold", d["bold"])
    font = st.get("font", d["font"]) or FONT_LAT
    spc = st.get("spc", d["spc"])
    f = run.font
    f.size = Pt(size)
    f.bold = bool(bold)
    f.name = font
    f.color.rgb = C(color)
    rPr = run._r.get_or_add_rPr()
    for tag, face in (("a:ea", d.get("ea") or FONT_CJK), ("a:cs", FONT_CJK)):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
        el.set("typeface", face)
    if spc:
        rPr.set("spc", str(int(round(spc * 100))))


def _write_paras(tf, paras, d):
    if isinstance(paras, str):
        paras = [P(t) for t in paras.split("\n")]
    elif isinstance(paras, dict):
        paras = [paras]
    else:
        paras = [P(p) if isinstance(p, str) else p for p in paras]
    for i, spec in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = spec.get("align") or d["align"]
        p.line_spacing = spec.get("line") or d["line"]
        if spec.get("before") or d["before"]:
            p.space_before = Pt(spec.get("before") or d["before"])
        if spec.get("after") or d["after"]:
            p.space_after = Pt(spec.get("after") or d["after"])
        dd = dict(d)
        for k in ("size", "color", "bold", "font", "spc"):
            if spec.get(k) is not None:
                dd[k] = spec[k]
        for text, st in spec["runs"]:
            _apply_run(p.add_run(), text, st, dd)


def add_text(slide, x, y, w, h, paras, *, size=14, color=INK, bold=False, font=None,
             align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, line=1.2, spc=0,
             before=0, after=0, name=None, ea=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, 0)
    d = dict(size=size, color=color, bold=bold, font=font, spc=spc, align=align,
             line=line, before=before, after=after, ea=ea)
    _write_paras(tf, paras, d)
    if name:
        tb.name = name
    return tb


# ----------------------------------------------------------------- table ----
_ORDER = ['a:lnL', 'a:lnR', 'a:lnT', 'a:lnB', 'a:lnTlToBr', 'a:lnBlToTr', 'a:cell3D',
          'a:noFill', 'a:solidFill', 'a:gradFill', 'a:blipFill', 'a:pattFill',
          'a:grpFill', 'a:headers', 'a:extLst']


def _border(cell, side, color=None, w=0.75):
    tcPr = cell._tc.get_or_add_tcPr()
    tag = 'a:ln' + side
    for el in tcPr.findall(qn(tag)):
        tcPr.remove(el)
    if color is None:
        xml = '<%s %s w="0"><a:noFill/></%s>' % (tag, nsdecls("a"), tag)
    else:
        xml = ('<%s %s w="%d" cap="flat" cmpd="sng" algn="ctr"><a:solidFill>'
               '<a:srgbClr val="%s"/></a:solidFill><a:prstDash val="solid"/></%s>'
               % (tag, nsdecls("a"), int(round(w * 12700)), color, tag))
    el = parse_xml(xml)
    after = {qn(t) for t in _ORDER[_ORDER.index(tag) + 1:]}
    pos = len(tcPr)
    for i, child in enumerate(tcPr):
        if child.tag in after:
            pos = i
            break
    tcPr.insert(pos, el)


def table(slide, x, y, col_widths, row_heights, rows, *, size=10.5, head_size=None,
          head_color=INK, body_color=INK, head_rule=IKB, head_rule_w=1.5,
          top_rule=INK, top_rule_w=1.0, row_rule=RULE, row_rule_w=0.75,
          aligns=None, head_bold=True, first_bold=True, pad_l=0.10, pad_r=0.10,
          pad_t=0.04, pad_b=0.04, line=1.18, name=None):
    """Minimal Swiss table: no fills, no vertical rules, hairline row rules."""
    nrows, ncols = len(rows), len(col_widths)
    shape = slide.shapes.add_table(nrows, ncols, Inches(x), Inches(y),
                                   Inches(sum(col_widths)), Inches(sum(row_heights)))
    tbl = shape.table
    tblPr = tbl._tbl.tblPr
    tblPr.set('firstRow', '0')
    tblPr.set('bandRow', '0')
    tsid = tblPr.find(qn('a:tableStyleId'))
    if tsid is not None:
        tsid.text = '{2D5ABB26-0587-4C30-8999-92F81FD0307C}'   # No Style, No Grid
    for j, cw in enumerate(col_widths):
        tbl.columns[j].width = Inches(cw)
    for i, rh in enumerate(row_heights):
        tbl.rows[i].height = Inches(rh)
    aligns = aligns or [PP_ALIGN.LEFT] * ncols
    for i, row in enumerate(rows):
        head = (i == 0)
        for j, spec in enumerate(row):
            cell = tbl.cell(i, j)
            cell.fill.background()
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tcPr = cell._tc.get_or_add_tcPr()
            tcPr.set('marL', str(int(Inches(0 if j == 0 else pad_l))))
            tcPr.set('marR', str(int(Inches(pad_r))))
            tcPr.set('marT', str(int(Inches(pad_t))))
            tcPr.set('marB', str(int(Inches(pad_b))))
            _border(cell, "L")
            _border(cell, "R")
            if head:
                _border(cell, "T", top_rule, top_rule_w)
                _border(cell, "B", head_rule, head_rule_w)
            else:
                _border(cell, "T")
                _border(cell, "B", row_rule, row_rule_w)
            d = dict(size=(head_size or size) if head else size,
                     color=head_color if head else body_color,
                     bold=(head_bold if head else (first_bold and j == 0)),
                     font=None, spc=0, align=aligns[j], line=line,
                     before=0, after=0, ea=None)
            if isinstance(spec, (str, dict)):
                spec = [spec]
            _write_paras(cell.text_frame, spec, d)
    if name:
        shape.name = name
    return shape


# ------------------------------------------------------------ page chrome ---
def new_slide(prs, bg=PAPER):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    fill_bg(s, bg)
    return s


def header(slide, kicker, title, *, title_size=30, title_w=CW, rule_y=1.36):
    add_text(slide, ML, 0.29, CW, 0.2, kicker, size=10.5, color=IKB, spc=1.6,
             name="kicker")
    add_text(slide, ML, 0.55, title_w, 0.66, title, size=title_size, color=INK,
             bold=True, line=1.05, name="title")
    rule(slide, ML, rule_y, CW, RULE, 0.75)


def footer(slide, num, *, dark=False):
    fg = WHITE if dark else GREY
    acc = WHITE if dark else IKB
    add_text(slide, ML, 7.09, 8.2, 0.18, FOOTER_TEXT, size=9, color=fg, name="footer")
    add_text(slide, 10.783, 6.88, 1.8, 0.38,
             [PR([("%02d" % num, {"size": 22, "color": acc}),
                  (" / 10", {"size": 10.5, "color": fg})])],
             align=PP_ALIGN.RIGHT, name="pageno")


def label(slide, x, y, w, text, *, color=IKB, size=10.5, spc=1.2, bold=True,
          h=0.22, align=PP_ALIGN.LEFT):
    return add_text(slide, x, y, w, h, text, size=size, color=color, bold=bold,
                    spc=spc, align=align, name="label")


def caption(slide, x, y, w, text, *, size=9.5, color=GREY, h=0.3, line=1.22):
    return add_text(slide, x, y, w, h, text, size=size, color=color, line=line,
                    name="caption")


def kpi(slide, x, y, w, value, cap, *, vsize=44, vcolor=IKB, lsize=10.5, lcolor=GREY,
        lh=0.42, vh=None, gap=0.02, cap_line=1.22, cap_bold=False, cap_w=None):
    """Big light number + small grey caption underneath. Returns bottom y."""
    vh = vh or round(vsize * 1.18 / 72.0, 3)
    add_text(slide, x, y, w, vh, value, size=vsize, color=vcolor, font=FONT_LAT,
             line=0.98, name="kpi_value")
    add_text(slide, x, y + vh + gap, cap_w or w, lh, cap, size=lsize, color=lcolor,
             bold=cap_bold, line=cap_line, name="kpi_caption")
    return y + vh + gap + lh


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text
