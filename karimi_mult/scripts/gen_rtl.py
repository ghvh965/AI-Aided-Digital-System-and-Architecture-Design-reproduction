"""Generate all structural RTL files, golden vectors and the variant manifest.

Outputs:
  rtl/mult_apx_d1.v, rtl/mult_apx_d2.v
  rtl/generated/mult_apx_f8{a,b,c,e,f,g}.v, mult_apx_f10{a,b,c,d,e,g}.v
  rtl/mult_dadda_exact_8.v  (Dadda 8x8 unsigned tree + ripple-carry adder)
  results/rtl_sim/golden/<variant>.txt  ("a b f" hex lines, 65536 vectors)
  results/rtl_sim/manifest.json
"""
import hashlib
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "model"))
sys.path.insert(0, HERE)

import numpy as np
import mult_model as mm
import rtl_emit as re_


def build_dadda_exact():
    """Standard 8x8 unsigned Dadda tree: heights 8->6->4->3->2 + ripple-carry adder."""
    nl = mm.Netlist("mult_dadda_exact_8")
    # initial columns: canonical pp names
    pp = defaultdict(list)
    for c in range(15):
        k = 0
        for i in range(8):
            j = c - i
            if 0 <= j <= 7:
                pp[c].append(f"pp_c{c}_{k}")
                k += 1
    col = {c: list(pp[c]) for c in range(16)}
    col[15] = []
    uid = [0]

    def new_pref(tag):
        uid[0] += 1
        return f"{tag}{uid[0]}"

    for stage, target in enumerate([6, 4, 3, 2]):
        next_col = defaultdict(list)
        carry_in = []
        for c in range(16):
            bits = carry_in + col.get(c, [])
            carry_out = []
            # reduce to <= target
            while len(bits) > target:
                need = len(bits) - target
                if need >= 2 and len(bits) >= 3:
                    a, b, cc = bits.pop(0), bits.pop(0), bits.pop(0)
                    pref = new_pref(f"FA_s{stage+1}_c{c}_")
                    S, Cy = f"fa_s{stage+1}_{uid[0]}_sum", f"fa_s{stage+1}_{uid[0]}_cy"
                    nl.add_op({"type": "fa", "prefix": pref, "x": [a, b, cc], "S": S, "Cy": Cy})
                    bits.append(S)
                    carry_out.append(Cy)
                else:
                    a, b = bits.pop(0), bits.pop(0)
                    pref = new_pref(f"HA_s{stage+1}_c{c}_")
                    S, Cy = f"ha_s{stage+1}_{uid[0]}_sum", f"ha_s{stage+1}_{uid[0]}_cy"
                    nl.add_op({"type": "ha", "prefix": pref, "x": [a, b], "S": S, "Cy": Cy})
                    bits.append(S)
                    carry_out.append(Cy)
            next_col[c] = bits
            carry_in = carry_out
        col = {c: list(next_col.get(c, [])) for c in range(16)}
    # after 4 Dadda stages: col[c] has <=2 bits for c<=14; col15 has <=1
    # final carry-propagate adder (ripple-carry) over columns 0..14
    carry = "1'b0"
    for c in range(15):
        bits = list(col.get(c, []))
        while len(bits) < 2:
            bits.append("1'b0")
        assert len(bits) == 2, (c, bits)
        pref = new_pref(f"RCA_c{c}_")
        S, Cy = f"rca_c{c}_sum", f"rca_c{c}_cy"
        nl.add_op({"type": "fa", "prefix": pref, "x": [bits[0], bits[1], carry], "S": S, "Cy": Cy})
        nl.outputs[c] = S
        carry = Cy
    nl.outputs[15] = carry
    return nl


def golden_text(nl, Ab, Bb):
    """Golden vector text in testbench order: a outer (0..255), b inner (0..255)."""
    F = mm.simulate(nl, Ab, Bb)
    vals = mm.outputs_to_array(F)          # index = a | (b << 8)
    lines = []
    for a in range(256):
        for b in range(256):
            v = int(vals[a | (b << 8)])
            lines.append(f"{a:02x} {b:02x} {v:04x}")
    return "\n".join(lines) + "\n", vals


def main():
    a, b, Ab, Bb = mm.build_inputs()
    exact = a.astype(np.int64) * b.astype(np.int64)

    variants = []

    # ---- Design #1 / #2 (written as top-level rtl files) ----
    nl_d1 = mm.build_design1()
    re_.write_verilog(
        nl_d1, os.path.join(ROOT, "rtl", "mult_apx_d1.v"),
        header="mult_apx_d1 : Design #1 = Fig. 8(d) of Karimi et al.\n"
               "Generated structurally from the figure-decoded netlist (model/mult_model.py).\n"
               "PP assignment: triangle row r -> canonical column PP k = r - |c-7| (A index ascending).")
    variants.append(("mult_apx_d1", "mult_apx_d1", "rtl/mult_apx_d1.v", nl_d1))

    nl_d2 = mm.build_design2()
    re_.write_verilog(
        nl_d2, os.path.join(ROOT, "rtl", "mult_apx_d2.v"),
        header="mult_apx_d2 : Design #2 = Fig. 10(f) of Karimi et al. (Design #1 with 6 truncated columns)\n"
               "Generated structurally from the figure-decoded netlist (model/mult_model.py).")
    variants.append(("mult_apx_d2", "mult_apx_d2", "rtl/mult_apx_d2.v", nl_d2))

    # ---- Dadda exact ----
    nl_dadda = build_dadda_exact()
    Fd = mm.simulate(nl_dadda, Ab, Bb)
    vd = mm.outputs_to_array(Fd).astype(np.int64)
    assert np.array_equal(vd, exact), "Dadda tree not exact!"
    re_.write_verilog(
        nl_dadda, os.path.join(ROOT, "rtl", "mult_dadda_exact_8.v"),
        header="mult_dadda_exact_8 : standard 8x8 unsigned Dadda multiplier\n"
               "Dadda height sequence 8->6->4->3->2 (4 reduction stages, FA/HA per Dadda rule)\n"
               "+ final 16-bit ripple-carry adder. Exact (verified over all 65536 pairs).")
    variants.append(("mult_dadda_exact_8", "mult_dadda_exact_8", "rtl/mult_dadda_exact_8.v", nl_dadda))

    # ---- Fig. 8 sweep ----
    for i, lab in enumerate("abcdefg"):
        if i == 3:
            continue
        nl = mm.build_fig8(i)
        mod = f"mult_apx_f8{lab}"
        rel = f"rtl/generated/{mod}.v"
        re_.write_verilog(nl, os.path.join(ROOT, rel),
                          header=f"{mod} : Fig. 8({lab}) of Karimi et al. ({i+1} precise components at Stage #1)")
        variants.append((mod, mod, rel, nl))

    # ---- Fig. 10 truncation sweep ----
    for k in range(1, 8):
        if k == 6:
            continue
        lab = "abcdefg"[k - 1]
        nl = mm.build_fig10(k)
        mod = f"mult_apx_f10{lab}"
        rel = f"rtl/generated/{mod}.v"
        re_.write_verilog(nl, os.path.join(ROOT, rel),
                          header=f"{mod} : Fig. 10({lab}) of Karimi et al. (Design #1 with {k} truncated columns)")
        variants.append((mod, mod, rel, nl))

    # ---- golden vectors + manifest ----
    gdir = os.path.join(ROOT, "results", "rtl_sim", "golden")
    os.makedirs(gdir, exist_ok=True)
    manifest = {"variants": []}
    print(f"{'variant':22s} {'MED':>9s} {'ER%':>8s} {'MaxED':>7s} {'neg':>4s} {'golden_sha256':>16s}")
    for name, mod, rel, nl in variants:
        txt, vals = golden_text(nl, Ab, Bb)
        path = os.path.join(gdir, name + ".txt")
        with open(path, "w", encoding="ascii", newline="\n") as fh:
            fh.write(txt)
        sha = hashlib.sha256(txt.encode("ascii")).hexdigest()
        ed = exact - vals.astype(np.int64)
        m = {
            "variant": name, "module": mod, "rtl": rel,
            "MED": float(np.abs(ed).mean()), "NED": float(np.abs(ed).mean() / 65025.0),
            "ER": float((ed != 0).mean() * 100.0), "MaxED": int(np.abs(ed).max()),
            "mean_signed": float(ed.mean()), "n_negative": int((ed < 0).sum()),
            "n_positive": int((ed > 0).sum()), "golden_sha256": sha,
            "golden_file": f"results/rtl_sim/golden/{name}.txt",
        }
        manifest["variants"].append(m)
        print(f"{name:22s} {m['MED']:9.3f} {m['ER']:8.3f} {m['MaxED']:7d} {m['n_negative']:4d} {sha[:16]}")
    with open(os.path.join(ROOT, "results", "rtl_sim", "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
    print("total variants:", len(manifest["variants"]))


if __name__ == "__main__":
    main()
