"""Decode the vector figures of the Karimi et al. PDF (Figs. 7, 8, 10) into
machine-readable structures: dot grids (column,row,color) and box polygons with
the dots they contain.  Output: results/fig_vector_decode.json.

This is the evidence behind the bit-level netlists used for the sweep variants
(Design #1 = Fig. 8(d) and Design #2 = Fig. 10(f) were additionally verified
against Table 4 golden metrics).
"""
import json
import math
import os
import sys
from collections import defaultdict

import fitz

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PDF = os.path.join(os.path.dirname(ROOT), "papers", "karimi_approx_mult_arxiv2107.11881.pdf")

COL_MAP = {
    (0.0, 0.0, 0.0): "K",
    (0.3176000118255615, 0.3921000063419342, 0.16859999299049377): "G",
    (0.8508999943733215, 0.40779998898506165, 0.05090000107884407): "O",
    (0.4392000138759613, 0.1881999969482422, 0.6273999810218811): "P",
}


def color_name(c):
    if c is None:
        return None
    key = tuple(round(v, 4) for v in c)
    for k, v in COL_MAP.items():
        if tuple(round(x, 4) for x in k) == key:
            return v
    # approximate matching
    best, bd = None, 1
    for k, v in COL_MAP.items():
        d = sum((a - b) ** 2 for a, b in zip(k, key))
        if d < bd:
            bd, best = d, v
    if bd < 0.01:
        return best
    return "C(%s)" % (key,)


def point_in_poly(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if xin > x:
                inside = not inside
    return inside


def order_segments_to_poly(segs):
    """Order line segments (p1,p2) into a closed polygon."""
    segs = [(tuple(round(v, 2) for v in a), tuple(round(v, 2) for v in b)) for a, b in segs]
    if not segs:
        return []
    poly = [segs[0][0], segs[0][1]]
    used = [0]
    while len(used) < len(segs):
        last = poly[-1]
        found = False
        for i, (a, b) in enumerate(segs):
            if i in used:
                continue
            if a == last:
                poly.append(b); used.append(i); found = True; break
            if b == last:
                poly.append(a); used.append(i); found = True; break
        if not found:
            break
    return poly


def extract_page(page_no, clip):
    doc = fitz.open(PDF)
    page = doc[page_no - 1]
    dots = []
    boxes = []
    arrows = []
    for g in page.get_drawings():
        r = g["rect"]
        cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
        if not (clip[0] <= cx <= clip[2] and clip[1] <= cy <= clip[3]):
            continue
        types = tuple(it[0] for it in g["items"])
        fill = g.get("fill")
        col = g.get("color")
        if types == ("c", "c", "c", "c") and r.width < 4:
            dots.append({"x": round(cx, 2), "y": round(cy, 2), "color": color_name(fill)})
        elif types == ("re",):
            poly = [(r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1)]
            boxes.append({"poly": poly, "fill": color_name(fill), "rect": [r.x0, r.y0, r.x1, r.y1]})
        elif all(t == "l" for t in types) and fill is None:
            # check if closed polygon (not an arrow line)
            segs = [(it[1], it[2]) for it in g["items"]]
            poly = order_segments_to_poly(segs)
            if len(poly) >= 4 and poly[0] == poly[-1]:
                boxes.append({"poly": poly[:-1], "fill": color_name(fill), "rect": [r.x0, r.y0, r.x1, r.y1]})
            else:
                # straight line (might be arrow shaft or frame line)
                arrows.append({"p1": segs[0][0], "p2": segs[0][1], "color": color_name(col)})
        elif types == ("l", "l", "l") and fill is not None:
            # arrowhead triangle
            arrows.append({"head": [[round(v, 2) for v in it[1]] for it in g["items"]],
                           "color": color_name(fill)})
    return dots, boxes, arrows


def summarize_figure(dots, boxes):
    xs = sorted(set(round(d["x"], 1) for d in dots))
    ys = sorted(set(round(d["y"], 1) for d in dots))
    # cluster x into columns (tolerance 1.5)
    def cluster(vals, tol=1.5):
        out = []
        for v in vals:
            if out and v - out[-1][-1] <= tol:
                out[-1].append(v)
            else:
                out.append([v])
        return [sum(c) / len(c) for c in out]
    xc = cluster(xs)
    yc = cluster(ys)
    res_boxes = []
    for b in boxes:
        poly = b["poly"]
        inside = []
        for d in dots:
            if point_in_poly(d["x"], d["y"], poly):
                ci = min(range(len(xc)), key=lambda i: abs(xc[i] - d["x"]))
                ri = min(range(len(yc)), key=lambda i: abs(yc[i] - d["y"]))
                inside.append((ci, ri, d["color"]))
        res_boxes.append({
            "rect": [round(v, 2) for v in b["rect"]],
            "fill": b["fill"],
            "dots": sorted(inside),
        })
    return {"cols_x": [round(v, 2) for v in xc], "rows_y": [round(v, 2) for v in yc],
            "dots": dots, "boxes": res_boxes}


CLIPS = {
    "fig8": [(160.1, 77.1, 282.8, 191.8), (334.6, 77.1, 457.4, 191.8), (160.1, 208.2, 282.8, 322.9),
             (334.6, 208.2, 457.4, 322.9), (160.1, 339.3, 282.8, 454.0), (334.6, 339.3, 457.4, 454.0),
             (244.7, 470.4, 367.4, 585.1)],
    "fig10": [(160.1, 77.1, 282.8, 191.8), (334.6, 77.1, 457.4, 191.8), (160.1, 208.2, 282.8, 322.9),
              (334.6, 208.2, 457.4, 322.9), (160.1, 339.3, 282.8, 454.0), (329.2, 339.3, 451.9, 454.0),
              (239.2, 470.4, 361.9, 585.1)],
}


def decode_all():
    """Decode Fig. 8 and Fig. 10 subfigures into results/fig_vector_decode.json and
    results/fig_structures.json (dot grids, box polygons, carry arrows)."""
    out_full = {}
    out_struct = {}
    for key, pno in [("fig8", 9), ("fig10", 11)]:
        for idx, lab in enumerate("abcdefg"):
            x0, y0, x1, y1 = CLIPS[key][idx]
            clip = (x0 - 4, y0 - 4, x1 + 4, y1 + 4)
            dots, boxes, arrows = extract_page(pno, clip)

            def col(x):
                return int(round((x1 - x) / 8.19))

            def row(y):
                dy = y - y0
                if dy < 3.4:
                    return "A"
                if dy < 12:
                    return "B"
                if dy < 82:
                    return "r%d" % int(round((dy - 20.5) / 8.2))
                if dy < 93:
                    return "S1"
                if dy < 101:
                    return "S2"
                if dy < 110:
                    return "S3"
                return "F"

            comps = []
            for b in boxes:
                ind = []
                for d in dots:
                    if point_in_poly(d["x"], d["y"], b["poly"]):
                        ind.append((col(d["x"]), row(d["y"]), d["color"]))
                if not ind:
                    continue
                cols = {}
                for c, r, co in ind:
                    cols.setdefault(c, []).append(r + co if r in "F" else r)
                comps.append({"fill": bool(b["fill"]), "rect": [round(v, 1) for v in b["rect"]],
                              "by_col": {str(c): sorted(v) for c, v in sorted(cols.items())}})
            fdots = {}
            for d in dots:
                if row(d["y"]) == "F":
                    fdots[str(col(d["x"]))] = d["color"]
            out_full[f"{key}_{lab}"] = {"clip": clip, "dots": dots,
                                        "boxes": comps, "F_row": fdots}
            st1_ex, st1_apx, st2_ex, st2_apx = [], [], [], []
            for comp in comps:
                rs = [r[:2] if r[:1] == "r" else r for v in comp["by_col"].values() for r in v]
                is_st2 = any(x in ("S1", "S2", "S3") for x in rs)
                tgt = (st2_ex if comp["fill"] else st2_apx) if is_st2 else (st1_ex if comp["fill"] else st1_apx)
                tgt.append(comp["by_col"])
            out_struct[f"{key}_{lab}"] = {"S1_EXACT": st1_ex, "S1_APX": st1_apx,
                                          "S2_EXACT": st2_ex, "S2_APX": st2_apx,
                                          "F_row": "".join(fdots.get(str(c), ".") for c in range(15, -1, -1)),
                                          "arrows": [{"color": a.get("color")} if "head" in a else
                                                     {"color": a.get("color"), "p1": [round(v, 1) for v in a["p1"]],
                                                      "p2": [round(v, 1) for v in a["p2"]]} for a in arrows]}
    res = os.path.join(ROOT, "results")
    json.dump(out_full, open(os.path.join(res, "fig_vector_decode.json"), "w"), indent=1)
    json.dump(out_struct, open(os.path.join(res, "fig_structures.json"), "w"), indent=1)
    return out_struct


if __name__ == "__main__":
    st = decode_all()
    for k in sorted(st):
        print(k, "F:", st[k]["F_row"], "| S1_EXACT boxes:", len(st[k]["S1_EXACT"]),
              "S1_APX:", len(st[k]["S1_APX"]), "S2_EXACT:", len(st[k]["S2_EXACT"]), "S2_APX:", len(st[k]["S2_APX"]))
