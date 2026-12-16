"""Parse Genus reports (results/synth/run_*) and merge with model error metrics.

Outputs: results/synth_summary.csv, results/synth_summary.json
Scaling conventions (see paper eq. 9-11 and digest 2.2):
  PDP  [fJ]  = (P_dyn + P_leak)[uW] * Delay[ns]
  PDAP_paper [x10^-30 J m^2 label] = PDP[fJ] * Area[um^2] / 1000   (paper's tabulated normalization)
  PDAP_SI    [x10^-30 J m^2]       = PDP[fJ] * Area[um^2] * 1000   (physical fJ*um^2 = 1e-27 J m^2)
  PDAEP_paper [x10^-33 label]      = PDAP_paper * MED / 1000
"""
import csv
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SYNTH = os.path.join(ROOT, "results", "synth")

RUNS = [
    # (run dir suffix, variant name for model metrics, RTL top)
    ("dadda_exact", "mult_dadda_exact_8", "mult_dadda_exact_8"),
    ("d1", "mult_apx_d1", "mult_apx_d1"),
    ("d2", "mult_apx_d2", "mult_apx_d2"),
    ("f8a", "mult_apx_f8a", "mult_apx_f8a"),
    ("f8b", "mult_apx_f8b", "mult_apx_f8b"),
    ("f8c", "mult_apx_f8c", "mult_apx_f8c"),
    ("f8e", "mult_apx_f8e", "mult_apx_f8e"),
    ("f8f", "mult_apx_f8f", "mult_apx_f8f"),
    ("f8g", "mult_apx_f8g", "mult_apx_f8g"),
    ("f10a", "mult_apx_f10a", "mult_apx_f10a"),
    ("f10b", "mult_apx_f10b", "mult_apx_f10b"),
    ("f10c", "mult_apx_f10c", "mult_apx_f10c"),
    ("f10d", "mult_apx_f10d", "mult_apx_f10d"),
    ("f10e", "mult_apx_f10e", "mult_apx_f10e"),
    ("f10g", "mult_apx_f10g", "mult_apx_f10g"),
    ("cell_comp332", None, "comp_3_3_2"),
]


def parse_area(path):
    txt = open(path, encoding="utf-8", errors="replace").read()
    # summary line: "<module>  <cell_count>  <cell_area>  <net_area>  <total_area> ..."
    m = re.search(r"^\s*\S+\s+(\d+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+<none>", txt, re.M)
    area_total = float(m.group(4)) if m else None
    cell_count = int(m.group(1)) if m else None
    m2 = re.search(r"Total Cell Area \(Cell\+Physical\)\s+([\d.]+)", txt)
    if m2:
        area_total = float(m2.group(1))
    return {"cell_count": cell_count, "area_um2": area_total}


def parse_timing(path):
    txt = open(path, encoding="utf-8", errors="replace").read()
    m = re.search(r"Data Path:-\s+([\d.]+)", txt)
    if not m:
        m = re.search(r"Data Path:\s+([\d.]+)", txt)
    m2 = re.search(r"Slack:=\s+([-\d.]+)", txt)
    m3 = re.search(r"Path 1:\s+(\w+)", txt)
    delay_ps = float(m.group(1)) if m else None
    slack_ps = float(m2.group(1)) if m2 else None
    return {"delay_ns": delay_ps / 1000.0 if delay_ps is not None else None,
            "delay_ps": delay_ps, "slack_ps": slack_ps,
            "timing_status": m3.group(1) if m3 else None}


def parse_power(path):
    if not os.path.isfile(path):
        return {"power_available": False}
    txt = open(path, encoding="utf-8", errors="replace").read()
    m = re.search(r"Subtotal\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s+([\d.eE+-]+)", txt)
    if not m:
        return {"power_available": False}
    leak, internal, switching, total = (float(m.group(i)) for i in range(1, 5))
    return {
        "power_available": True,
        "leak_w": leak, "internal_w": internal, "switching_w": switching, "total_w": total,
        "leak_uW": leak * 1e6, "dyn_uW": (internal + switching) * 1e6, "total_uW": total * 1e6,
    }


def main():
    manifest = json.load(open(os.path.join(ROOT, "results", "rtl_sim", "manifest.json")))
    metrics = {v["variant"]: v for v in manifest["variants"]}
    rows = []
    for suffix, variant, top in RUNS:
        d = os.path.join(SYNTH, "run_" + suffix)
        area = parse_area(os.path.join(d, "area.rpt"))
        tim = parse_timing(os.path.join(d, "timing.rpt"))
        pw = parse_power(os.path.join(d, "power.rpt"))
        row = {"run": suffix, "variant": variant or top, "top": top,
               "cell_count": area["cell_count"], "area_um2": area["area_um2"],
               "delay_ns": tim["delay_ns"], "slack_ps": tim["slack_ps"],
               "timing_status": tim["timing_status"]}
        row.update({k: v for k, v in pw.items() if k != "power_available"})
        row["power_available"] = pw.get("power_available", False)
        if pw.get("power_available"):
            row["PDP_fJ"] = pw["total_uW"] * tim["delay_ns"]
            row["PDAP_paper_x1e-30"] = row["PDP_fJ"] * area["area_um2"] / 1000.0
            row["PDAP_SI_x1e-30"] = row["PDP_fJ"] * area["area_um2"] * 1000.0
        if variant and variant in metrics:
            m = metrics[variant]
            row.update({"MED": m["MED"], "NED": m["NED"], "ER": m["ER"], "MaxED": m["MaxED"]})
            if pw.get("power_available"):
                row["PDAEP_paper_x1e-33"] = row["PDAP_paper_x1e-30"] * m["MED"] / 1000.0
                row["PDAEP_SI_x1e-33"] = row["PDAP_SI_x1e-30"] * m["MED"] / 1000.0
        rows.append(row)

    # ratios vs exact Dadda
    dad = next(r for r in rows if r["run"] == "dadda_exact")
    for r in rows:
        if r["delay_ns"] and dad["delay_ns"]:
            r["delay_vs_dadda_pct"] = (r["delay_ns"] / dad["delay_ns"] - 1.0) * 100.0
        if r["area_um2"] and dad["area_um2"]:
            r["area_vs_dadda_pct"] = (r["area_um2"] / dad["area_um2"] - 1.0) * 100.0
        if r.get("total_uW") and dad.get("total_uW"):
            r["power_vs_dadda_pct"] = (r["total_uW"] / dad["total_uW"] - 1.0) * 100.0
        if r.get("PDP_fJ") and dad.get("PDP_fJ"):
            r["PDP_vs_dadda_pct"] = (r["PDP_fJ"] / dad["PDP_fJ"] - 1.0) * 100.0
        if r.get("PDAP_paper_x1e-30") and dad.get("PDAP_paper_x1e-30"):
            r["PDAP_vs_dadda_pct"] = (r["PDAP_paper_x1e-30"] / dad["PDAP_paper_x1e-30"] - 1.0) * 100.0

    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(os.path.join(ROOT, "results", "synth_summary.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow(r)
    json.dump({"rows": rows}, open(os.path.join(ROOT, "results", "synth_summary.json"), "w"), indent=2)

    print(f"{'design':16s} {'cells':>5s} {'area':>7s} {'delay':>6s} {'Pdyn':>7s} {'Pleak':>7s} {'PDP':>7s} {'PDAP*':>7s} {'MED':>7s} {'PDAEP*':>7s}")
    for r in rows:
        print(f"{r['run']:16s} {r['cell_count']:5d} {r['area_um2']:7.2f} {r['delay_ns']:6.3f} "
              f"{r.get('dyn_uW', float('nan')):7.2f} {r.get('leak_uW', float('nan')):7.3f} "
              f"{r.get('PDP_fJ', float('nan')):7.1f} {r.get('PDAP_paper_x1e-30', float('nan')):7.1f} "
              f"{r.get('MED', float('nan')):7.1f} {r.get('PDAEP_paper_x1e-33', float('nan')):7.1f}")
    d1 = next(r for r in rows if r["run"] == "d1")
    d2 = next(r for r in rows if r["run"] == "d2")
    print("\nRatios vs exact Dadda (Genus GPDK045 1.2V typical, vectorless default-activity power):")
    print(f"  D1: delay {d1['delay_vs_dadda_pct']:+.1f}%  area {d1['area_vs_dadda_pct']:+.1f}%  power {d1['power_vs_dadda_pct']:+.1f}%  (paper: -32.5% / -24.4% / -35.8%)")
    print(f"  D2: delay {d2['delay_vs_dadda_pct']:+.1f}%  area {d2['area_vs_dadda_pct']:+.1f}%  power {d2['power_vs_dadda_pct']:+.1f}%  (paper: -36.5% / -52.7% / -60.6%)")


if __name__ == "__main__":
    main()
