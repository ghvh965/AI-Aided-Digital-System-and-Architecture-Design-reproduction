"""Emit structural Verilog (Verilog-2001) from a mult_model.Netlist.

The same netlist drives both the bit-parallel Python golden model and the RTL,
so the two implement identical logic; the RTL is then re-verified exhaustively
with Xcelium/VCS against the Python golden outputs (tb/tb_mult.v).

Module interface:  module <name>(input [7:0] a, input [7:0] b, output [15:0] f);
Instantiates: comp_* wrappers (approx_comp_derived.v / comp_3x3_2.v),
              exact_42, fa, ha (exact_blocks.v).
"""
import os

from mult_model import SHAPE

# Port order of wrapper modules (b = higher column, a = lower column)
COMP_PORTS = {
    (3, 3, True):   ["comp_3_3_2",        ["b1", "b2", "b3", "a1", "a2", "a3", "cin"], ["sum", "carry", "cout"]],
    (3, 3, False):  ["comp_3_3_2_nocin",  ["b1", "b2", "b3", "a1", "a2", "a3"],        ["sum", "carry", "cout"]],
    (3, 2, False):  ["comp_3_2_2_nocin",  ["b1", "b2", "b3", "a1", "a2"],              ["sum", "carry", "cout"]],
    (2, 3, True):   ["comp_2_3_2",        ["b1", "b2", "a1", "a2", "a3", "cin"],        ["sum", "carry", "cout"]],
    (2, 2, True):   ["comp_2_2_2",        ["b1", "b2", "a1", "a2", "cin"],              ["sum", "carry", "cout"]],
    (1, 3, True):   ["comp_1_3_2",        ["b1", "a1", "a2", "a3", "cin"],              ["sum", "carry"]],
    (1, 2, True):   ["comp_1_2_2",        ["b1", "a1", "a2", "cin"],                    ["sum", "carry"]],
    (1, 2, False):  ["comp_1_2_2_nocin",  ["b1", "a1", "a2"],                          ["sum", "carry"]],
}


def _pp_map():
    """pp_c{c}_{k} -> (A index i, B index j), canonical i ascending."""
    m = {}
    for c in range(15):
        k = 0
        for i in range(8):
            j = c - i
            if 0 <= j <= 7:
                m[f"pp_c{c}_{k}"] = (i, j)
                k += 1
    return m


def emit_verilog(nl, header=None, module_name=None):
    mod = module_name or nl.name
    ppm = _pp_map()
    lines = []
    if header:
        for h in header.splitlines():
            lines.append("// " + h)
    lines.append(f"module {mod} (")
    lines.append("    input  wire [7:0]  a,")
    lines.append("    input  wire [7:0]  b,")
    lines.append("    output wire [15:0] f")
    lines.append(");")
    lines.append("")
    # collect all referenced pp names
    used_pp = set()
    for op in nl.ops:
        for key in ("b", "a", "x"):
            for s in op.get(key, []):
                if s and s.startswith("pp_"):
                    used_pp.add(s)
    for bit, sig in nl.outputs.items():
        if sig and sig.startswith("pp_"):
            used_pp.add(sig)
    # declare pp wires
    if used_pp:
        lines.append("    // partial products: pp = a[i] & b[j]")
        for s in sorted(used_pp, key=lambda x: (int(x.split("_")[1][1:]), int(x.split("_")[2]))):
            i, j = ppm[s]
            lines.append(f"    wire {s} = a[{i}] & b[{j}];")
        lines.append("")
    # declare internal wires (outputs of ops)
    wires = []
    for op in nl.ops:
        for key in ("S", "Cy", "Co"):
            if op.get(key):
                wires.append(op[key])
    if wires:
        lines.append("    wire " + ", ".join(wires) + ";")
        lines.append("")

    # helper to format connection to constant or wire
    def cname(s):
        if s is None:
            return "1'b0"
        return s

    for op in nl.ops:
        t = op["type"]
        pref = op["prefix"]
        if t == "comp":
            key = (op["nb"], op["na"], op["has_cin"])
            modname, ports, outs = COMP_PORTS[key]
            conns = []
            for idx, s in enumerate(op["b"]):
                conns.append(f".{ports[idx]}({s})")
            off = len(op["b"])
            for idx, s in enumerate(op["a"]):
                conns.append(f".{ports[off + idx]}({s})")
            off += len(op["a"])
            if op["has_cin"]:
                conns.append(f".{ports[off]}({cname(op['cin'])})")
            conns.append(f".sum({op['S']})")
            conns.append(f".carry({op['Cy']})")
            if "cout" in outs:
                conns.append(f".cout({op['Co']})")
            lines.append(f"    {modname} u_{pref} ( " + ", ".join(conns) + " );")
        elif t == "exact42":
            x = op["x"]
            conns = [f".x1({x[0]})", f".x2({x[1]})", f".x3({x[2]})", f".x4({x[3]})",
                     f".cin({cname(op['cin'])})", f".sum({op['S']})", f".carry({op['Cy']})",
                     f".cout({op['Co']})"]
            lines.append(f"    exact_42 u_{pref} ( " + ", ".join(conns) + " );")
        elif t == "fa":
            x = op["x"]
            conns = [f".a({x[0]})", f".b({x[1]})", f".cin({x[2]})", f".sum({op['S']})", f".carry({op['Cy']})"]
            lines.append(f"    fa u_{pref} ( " + ", ".join(conns) + " );")
        elif t == "ha":
            x = op["x"]
            conns = [f".a({x[0]})", f".b({x[1]})", f".sum({op['S']})", f".carry({op['Cy']})"]
            lines.append(f"    ha u_{pref} ( " + ", ".join(conns) + " );")
        else:
            raise ValueError(t)
    lines.append("")
    for bit in range(16):
        sig = nl.outputs.get(bit)
        assert sig is not None, bit
        lines.append(f"    assign f[{bit}] = {cname(sig)};")
    lines.append("endmodule")
    lines.append("")
    return "\n".join(lines)


def write_verilog(nl, path, header=None, module_name=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    txt = emit_verilog(nl, header=header, module_name=module_name)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(txt)
    return path
