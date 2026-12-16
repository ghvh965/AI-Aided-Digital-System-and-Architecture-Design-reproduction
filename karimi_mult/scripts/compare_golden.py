#!/usr/bin/env python3
"""Compare RTL simulation dumps against Python golden vectors (Python 3.6 compatible).

Usage: python3 compare_golden.py <golden_dir> <dump_dir> <out_json> [variant ...]
Each dump/golden file: 65536 lines "aa bb ffff" (hex).
"""
import hashlib
import json
import os
import sys


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def compare(golden_path, dump_path):
    with open(golden_path, "r") as fg, open(dump_path, "r") as fd:
        gl = fg.read().splitlines()
        dl = fd.read().splitlines()
    n = min(len(gl), len(dl))
    mism = 0
    first = []
    exact_mism = 0
    for i in range(n):
        g = gl[i].split()
        d = dl[i].split()
        if len(d) != 3 or d[0] != g[0] or d[1] != g[1]:
            mism += 1
            if len(first) < 5:
                first.append((i, gl[i], dl[i] if i < len(dl) else "<eof>"))
            continue
        if d[2].lower() != g[2].lower():
            mism += 1
            if len(first) < 5:
                first.append((i, gl[i], dl[i]))
        a = int(g[0], 16)
        b = int(g[1], 16)
        if int(d[2], 16) != a * b:
            exact_mism += 1
    return {
        "golden_lines": len(gl), "rtl_lines": len(dl), "compared": n,
        "mismatches": mism, "bit_exact_pass": (mism == 0 and len(gl) == len(dl) == 65536),
        "exact_product_mismatches": exact_mism,
        "first_mismatches": first,
        "golden_sha256": sha256_file(golden_path),
        "rtl_dump_sha256": sha256_file(dump_path),
    }


def main():
    golden_dir, dump_dir, out_json = sys.argv[1:4]
    names = sys.argv[4:]
    if not names:
        names = sorted(f[:-4] for f in os.listdir(golden_dir) if f.endswith(".txt"))
    results = {}
    allpass = True
    for name in names:
        gp = os.path.join(golden_dir, name + ".txt")
        dp = os.path.join(dump_dir, name + ".txt")
        if not os.path.isfile(dp):
            results[name] = {"bit_exact_pass": False, "error": "dump missing"}
            allpass = False
            continue
        r = compare(gp, dp)
        if "golden_sha256" in r and "expected_sha256" in r:
            pass
        results[name] = r
        allpass = allpass and r["bit_exact_pass"]
        print("%-22s bit_exact=%s mismatches=%d (golden %d lines, rtl %d lines) exact_prod_mism=%d"
              % (name, "PASS" if r["bit_exact_pass"] else "FAIL", r["mismatches"],
                 r["golden_lines"], r["rtl_lines"], r["exact_product_mismatches"]))
    summary = {"all_pass": allpass, "results": results}
    with open(out_json, "w") as fh:
        json.dump(summary, fh, indent=2)
    print("ALL_BIT_EXACT_PASS" if allpass else "SOME_FAILED")
    sys.exit(0 if allpass else 1)


if __name__ == "__main__":
    main()
