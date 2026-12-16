"""Bit-accurate model of the Karimi et al. multicolumn inexact compressor family.

Implements the generic multicolumn compressor derived from Fig. 2(b) of
Karimi, Mirzaee, Fakeri-Tabrizi, Roohi, "Design and evaluation of ultra-fast
8-bit approximate multipliers using novel multicolumn inexact compressors",
Int. J. Circuit Theory Appl. 51(7):3454-3479, 2023 (arXiv:2107.11881).

Convention (verified against Table 6 NEDC values):
  - A compressor "n_b,n_a:2" takes n_b partial products from the HIGHER column
    (weight 2^(k+1), "b" side) and n_a partial products from the LOWER column
    (weight 2^k, "a" side), optionally plus Cin (weight 2^k).
  - Outputs: Sum (2^k), Carry (2^(k+1)), Cout (2^(k+2), only meaningful/used
    when n_b >= 2).
Equations (Fig. 2(b) netlist):
  A = sum(a_i); B = sum(b_i)
  s_a = A & 1 ; c_a = (A >> 1) & 1
  s_b = B & 1 ; c_b = (B >> 1) & 1
  Sum   = s_a ^ Cin                (without Cin: s_a)
  Carry = s_b | c_a | (s_a & Cin)  (without Cin: s_b | c_a)
  Cout  = c_b
  exact   = 2*B + A + Cin
  inexact = Sum + 2*Carry + 4*Cout
"""

from fractions import Fraction
from itertools import product

# ----------------------------------------------------------------------------
# Scalar bit-level functions (used for truth tables and single-vector eval)
# ----------------------------------------------------------------------------

def approx_comp(n_b, n_a, has_cin, b_bits, a_bits, cin=0):
    """Evaluate one multicolumn inexact compressor on scalar bits.

    Returns (Sum, Carry, Cout).
    """
    assert len(b_bits) == n_b and len(a_bits) == n_a
    A = sum(int(x) & 1 for x in a_bits)
    B = sum(int(x) & 1 for x in b_bits)
    s_a = A & 1
    c_a = (A >> 1) & 1
    s_b = B & 1
    c_b = (B >> 1) & 1
    cin = (int(cin) & 1) if has_cin else 0
    h = (s_a & cin) if has_cin else 0
    S = (s_a ^ cin) if has_cin else s_a
    Cy = s_b | c_a | h
    Co = c_b if n_b >= 2 else 0
    return S, Cy, Co


def exact_42(x1, x2, x3, x4, cin=0):
    """Exact 4:2 compressor, standard convention.

    Inputs x1..x4, Cin all have weight 2^k; outputs Sum (2^k), Carry (2^(k+1))
    and Cout (2^(k+1), independent of Cin) satisfy
        x1 + x2 + x3 + x4 + cin = Sum + 2*Carry + 2*Cout   (units of 2^k)
    with Cout = maj(x1,x2,x3).
    (Note: Cout feeds the Cin of the next 4:2 compressor at column k+1, which
    has weight 2^(k+1), so the carry weight is 2 in units of 2^k.)
    """
    x1, x2, x3, x4, cin = (int(v) & 1 for v in (x1, x2, x3, x4, cin))
    cout = 1 if (x1 + x2 + x3) >= 2 else 0
    s3 = x1 ^ x2 ^ x3
    S = s3 ^ x4 ^ cin
    Cy = 1 if (s3 + x4 + cin) >= 2 else 0
    assert S + 2 * Cy + 2 * cout == x1 + x2 + x3 + x4 + cin
    return S, Cy, cout


def ha(x, y):
    x, y = int(x) & 1, int(y) & 1
    return x ^ y, x & y


def fa(x, y, z):
    x, y, z = int(x) & 1, int(y) & 1, int(z) & 1
    return x ^ y ^ z, (x & y) | (x & z) | (y & z)


# ----------------------------------------------------------------------------
# Compressor catalogue and error metrics (Section II, Table 1, Table 6)
# ----------------------------------------------------------------------------

# name -> (n_b, n_a, has_cin)   (first index = higher column b-count)
COMPRESSORS = {
    "3,3:2": (3, 3, True),
    "3,3:2 (Without Cin)": (3, 3, False),
    "3,2:2 (Without Cin)": (3, 2, False),
    "2,3:2": (2, 3, True),
    "2,2:2": (2, 2, True),
    "1,3:2": (1, 3, True),
    "1,2:2": (1, 2, True),
    "1,2:2 (Without Cin)": (1, 2, False),
}

# Paper Table 6 NEDC values (printed, 5 decimals) and exact rationals
PAPER_NEDC = {
    "3,3:2": (0.08125, Fraction(13, 160)),
    "3,3:2 (Without Cin)": (0.0555, Fraction(1, 18)),
    "3,2:2 (Without Cin)": (0.03125, Fraction(1, 32)),
    "2,3:2": (0.10156, Fraction(13, 128)),
    "2,2:2": (0.07143, Fraction(1, 14)),
    "1,3:2": (0.13542, Fraction(13, 96)),
    "1,2:2": (0.1, Fraction(1, 10)),
    "1,2:2 (Without Cin)": (0.0625, Fraction(1, 16)),
}

PAPER_FOM1 = {
    "3,3:2": 0.4820, "3,3:2 (Without Cin)": 0.3123, "3,2:2 (Without Cin)": 0.3744,
    "2,3:2": 0.5779, "2,2:2": 0.4617, "1,3:2": 0.7640, "1,2:2": 0.7893,
    "1,2:2 (Without Cin)": 0.4599,
}
PAPER_FOM2 = {
    "3,3:2": 4.7429, "3,3:2 (Without Cin)": 2.1521, "3,2:2 (Without Cin)": 1.6491,
    "2,3:2": 3.8633, "2,2:2": 2.1125, "1,3:2": 3.3391, "1,2:2": 1.3055,
    "1,2:2 (Without Cin)": 0.2857,
}


def compressor_metrics(n_b, n_a, has_cin):
    """Enumerate all 2^(n_b+n_a+has_cin) input patterns.

    Returns dict with MEDC (units of 2^k, as Fraction), NEDC (Fraction),
    wrong count, max_err = 3*2 + 3*1 + 1 (formula from eq. 5 generalised:
    sum_i M_i*2^i + P, i.e. n_a*1 + n_b*2 + has_cin), ed histogram, etc.
    """
    n_in = n_b + n_a + (1 if has_cin else 0)
    total_patterns = 1 << n_in
    wrong = 0
    sum_abs = Fraction(0)
    ed_hist = {}
    signed_hist = {}
    exact_rows = 0
    for bits in product((0, 1), repeat=n_in):
        b_bits = bits[:n_b]
        a_bits = bits[n_b:n_b + n_a]
        cin = bits[-1] if has_cin else 0
        S, Cy, Co = approx_comp(n_b, n_a, has_cin, b_bits, a_bits, cin)
        A = sum(a_bits)
        B = sum(b_bits)
        exact = 2 * B + A + (cin if has_cin else 0)
        inexact = S + 2 * Cy + 4 * Co
        ed = exact - inexact  # eq. (3): exact - inexact (>= 0 for all cases)
        # "wrong" = at least one output bit differs from the exact compressor's
        # 3-bit output (exact value mod 8)
        e_mod = exact & 7
        e_bits = (e_mod & 1, (e_mod >> 1) & 1, (e_mod >> 2) & 1)
        if (S, Cy, Co) != e_bits:
            wrong += 1
        if ed != 0:
            sum_abs += abs(ed)
            ed_hist[ed] = ed_hist.get(ed, 0) + 1
        signed_hist[ed] = signed_hist.get(ed, 0) + 1
        if ed == 0:
            exact_rows += 1
    max_err = n_a * 1 + n_b * 2 + (1 if has_cin else 0)
    medc = sum_abs / total_patterns
    nedc = medc / max_err
    return {
        "n_b": n_b, "n_a": n_a, "has_cin": bool(has_cin),
        "patterns": total_patterns,
        "wrong": wrong,
        "wrong_frac": Fraction(wrong, total_patterns),
        "MEDC": medc,
        "NEDC": nedc,
        "max_err": max_err,
        "ed_hist": dict(sorted(ed_hist.items())),
        "signed_hist": dict(sorted(signed_hist.items())),
        "all_underestimate": all(k >= 0 for k in ed_hist),
        "exact_rows": exact_rows,
    }


def verify_table6(verbose=True):
    """Verify all 8 derived compressors against paper Table 6 NEDC values."""
    rows = []
    ok_all = True
    for name, (nb, na, hc) in COMPRESSORS.items():
        m = compressor_metrics(nb, na, hc)
        paper_ned, exact_frac = PAPER_NEDC[name]
        ned = float(m["NEDC"])
        # tolerance 1e-5 (paper values are printed to 5 decimals; 0.0555 is
        # the rounding of 1/18 added by the digest; the paper prints 0.0555)
        match_printed = abs(ned - paper_ned) <= 6e-5  # paper's 0.0555 is 1/18=0.05556 truncated
        match_exact = m["NEDC"] == exact_frac
        ok_all &= (match_printed and match_exact)
        rows.append({
            "name": name, "n_b": nb, "n_a": na, "has_cin": hc,
            "patterns": m["patterns"], "wrong": m["wrong"],
            "wrong_frac": float(m["wrong_frac"]),
            "MEDC": str(m["MEDC"]), "MEDC_float": float(m["MEDC"]),
            "NEDC": str(m["NEDC"]), "NEDC_float": ned,
            "paper_NEDC": paper_ned, "exact_fraction": str(exact_frac),
            "match_printed": match_printed, "match_exact": match_exact,
            "max_err": m["max_err"],
            "ed_hist": {str(k): v for k, v in m["ed_hist"].items()},
            "all_underestimate": m["all_underestimate"],
        })
        if verbose:
            print(f"{name:24s} N={m['patterns']:3d} wrong={m['wrong']:2d} "
                  f"MEDC={float(m['MEDC']):.5f} NEDC={ned:.5f} (paper {paper_ned}) "
                  f"{'OK' if (match_printed and match_exact) else 'MISMATCH'} "
                  f"EDhist={ {k: v for k, v in m['ed_hist'].items()} }")
    return rows, ok_all


def table1_dump():
    """Reproduce the 32 grouped rows of Table 1 (Sigma_in, Sigma_b, Sigma_a, Cin).

    Returns list of dicts with exact/inexact value, printed check marks,
    ED = inexact - exact (as printed in the paper, negative), P(row).
    """
    from math import comb
    rows = []
    for sb in range(4):
        for sa in range(4):
            for cin in (0, 1):
                sin = 2 * sb + sa + cin
                # canonical bit pattern for the grouped row
                b_bits = [1] * sb + [0] * (3 - sb)
                a_bits = [1] * sa + [0] * (3 - sa)
                S, Cy, Co = approx_comp(3, 3, True, b_bits, a_bits, cin)
                exact = sin  # 2*sb + sa + cin
                inexact = S + 2 * Cy + 4 * Co
                e_mod = exact & 7
                marks = (
                    "OK" if Co == ((e_mod >> 2) & 1) else "X",
                    "OK" if Cy == ((e_mod >> 1) & 1) else "X",
                    "OK" if S == (e_mod & 1) else "X",
                )
                ways = comb(3, sb) * comb(3, sa)
                rows.append({
                    "Sigma_in": sin, "Sigma_b": sb, "Sigma_a": sa, "Cin": cin,
                    "Cout_mark": marks[0], "Carry_mark": marks[1], "Sum_mark": marks[2],
                    "S": S, "Cy": Cy, "Co": Co,
                    "exact": exact, "inexact": inexact,
                    "ED_printed_inexact_minus_exact": inexact - exact,
                    "absED": abs(exact - inexact),
                    "P_row": f"{ways}/128", "ways": ways,
                })
    rows.sort(key=lambda r: (r["Sigma_in"], r["Sigma_b"], r["Sigma_a"], r["Cin"]))
    return rows


if __name__ == "__main__":
    print("=== Table 6 derived compressors ===")
    rows, ok = verify_table6()
    print("ALL TABLE 6 MATCH:", ok)
    print()
    print("=== Table 1 (32 grouped rows) ===")
    t1 = table1_dump()
    tot_wrong = sum(r["ways"] for r in t1 if "X" in (r["Cout_mark"], r["Carry_mark"], r["Sum_mark"]))
    tot_abs = sum(r["absED"] * r["ways"] for r in t1)
    print(f"rows={len(t1)} wrong ways={tot_wrong}/128  mean|ED|={tot_abs}/128 = {Fraction(tot_abs,128)}")
    for r in t1:
        print(f"Sin={r['Sigma_in']:2d} Sb={r['Sigma_b']} Sa={r['Sigma_a']} Cin={r['Cin']} "
              f"Cout={r['Cout_mark']:2s} Carry={r['Carry_mark']:2s} Sum={r['Sum_mark']:2s} "
              f"exact={r['exact']:2d} inexact={r['inexact']:2d} EDp={r['ED_printed_inexact_minus_exact']:+d} "
              f"P={r['P_row']}")
