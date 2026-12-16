"""Cross-check of a lab2_2-specific closed-form cycle formula against the
lab2_2 RTL sweep (9 configs of an output-stationary conv accelerator).

IMPORTANT FRAMING: this is a *white-box closed-form recomputation* of the
lab2_2 RTL FSM cycle count, not an independent MAESTRO directive-driven
prediction.  The occupancy/drain formula below is algebraically identical to
the lab2_2 cycle-model note (347c81ab/report/notes/lab22_cycle_model.md
§1.3/§1.5: T = S*[G*IN_C*ceil(NTAPS/P_K) + OUT_C] and T_OVL = NGROUPS*Cg +
active_last), so the 0% deviation from measured cycles is constructive (by
construction the formula cannot disagree on this dataset).  The genuinely
informative results are (a) how far the naive peak-MAC lower bound
ceil(MACs/(P_OC*P_K)) is below the measured cycles, and (b) the area-aware
ADP / Pareto recomputation (which agrees with
347c81ab/report/notes/lab22_dse_analysis.md §4).

Fixed layer in lab2_2: IN 5x6x2, OUT_C=3, K 3x3, STRIDE 1, PAD 1 -> OUT 5x6
(30 output pixels, 90 output elements, 1620 MACs).

RTL architecture (from the lab2_2 audit notes):
  * output-stationary: P_OC output channels computed in parallel, each in its
    own accumulator;
  * P_K kernel taps computed in parallel per cycle (flattened kernel tap
    loop; NTAPS = K_H*K_W = 9; a last partial tap block is masked but still
    costs one cycle);
  * per output pixel the output channels are processed in groups of P_OC:
    G = ceil(OUT_C / P_OC) groups, group g has active_c = min(P_OC, OUT_C -
    g*P_OC) active lanes;
  * CALC cycles per group = IN_C * ceil(NTAPS / P_K);  EMIT cycles per group
    = active_c (one output beat per output element, out_ready=1);
  * default variants do CALC then EMIT serially; the OVL variant has two
    accumulator banks so EMIT of group g overlaps CALC of group g+1, leaving
    only the final group's EMIT exposed.

Two quantities are compared with the measured average cycles:
  (a) naive peak-MAC lower bound  ceil(MACs / (P_OC*P_K))  (ignores edges,
      masked lanes, occupancy loss and EMIT/drain) -- a throughput-only
      roofline baseline;
  (b) the lab2_2 closed-form occupancy/drain recomputation: per-case CALC +
      EMIT with masked/under-utilised lanes and full-init serialisation
      (non-OVL), or double-buffered overlap (OVL).  This is a cross-check /
      explanation of the measured RTL cycles, NOT an independent prediction
      from MAESTRO's directives or mapping engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import ceil
from typing import Dict, Iterable, List, Optional, Tuple


@dataclass(frozen=True)
class Lab2Layer:
    in_h: int = 5
    in_w: int = 6
    in_c: int = 2
    out_c: int = 3
    k_h: int = 3
    k_w: int = 3
    stride: int = 1
    pad: int = 1

    @property
    def out_h(self) -> int:
        return (self.in_h + 2 * self.pad - self.k_h) // self.stride + 1

    @property
    def out_w(self) -> int:
        return (self.in_w + 2 * self.pad - self.k_w) // self.stride + 1

    @property
    def pixels(self) -> int:
        return self.out_h * self.out_w

    @property
    def outputs(self) -> int:
        return self.pixels * self.out_c

    @property
    def n_taps(self) -> int:
        return self.k_h * self.k_w

    @property
    def macs(self) -> int:
        return self.outputs * self.n_taps * self.in_c


@dataclass
class Lab2Config:
    name: str
    p_oc: int
    p_k: int
    ovl: bool
    measured_cycles: float
    area_um2: float
    slack_ns: float
    cells: int


def predict_naive(cfg: Lab2Config, layer: Lab2Layer = Lab2Layer()) -> int:
    """Peak-MAC throughput lower bound: ignores edges, masked lanes, EMIT."""
    return ceil(layer.macs / (cfg.p_oc * cfg.p_k))


def predict_iteration_cases(cfg: Lab2Config, layer: Lab2Layer = Lab2Layer()) -> Dict[str, float]:
    """Closed-form occupancy/drain cycle recomputation for the lab2_2 RTL FSM.

    Cross-check / explanation of the measured RTL cycle counts, NOT an
    independent prediction from MAESTRO directives: the formula is the same
    closed form as the lab2_2 note (lab22_cycle_model.md §1.3/§1.5), so the
    resulting 0% deviation from measured cycles is by construction.
    """
    n_groups_per_pixel = ceil(layer.out_c / cfg.p_oc)
    active = [min(cfg.p_oc, layer.out_c - g * cfg.p_oc) for g in range(n_groups_per_pixel)]
    calc_per_group = layer.in_c * ceil(layer.n_taps / cfg.p_k)
    # masked tail taps in the last tap block of each channel
    tail_taps_masked = ceil(layer.n_taps / cfg.p_k) * cfg.p_k - layer.n_taps
    emit_cycles = sum(active)
    if cfg.ovl:
        # double-buffered banks: EMIT hidden under next group's CALC; only the
        # last group's EMIT is exposed (drain)
        cycles = layer.pixels * (n_groups_per_pixel * calc_per_group) + active[-1]
        drain = active[-1]
    else:
        cycles = layer.pixels * (n_groups_per_pixel * calc_per_group + emit_cycles)
        drain = emit_cycles
    useful_macs = layer.macs
    lane_cycles = cycles * cfg.p_oc * cfg.p_k
    return {
        "calc_per_group": calc_per_group,
        "emit_per_pixel": emit_cycles,
        "groups_per_pixel": n_groups_per_pixel,
        "tail_taps_masked": tail_taps_masked,
        "emit_cycles_total": layer.pixels * emit_cycles,
        "drain_cycles_exposed": drain,
        "analytic_cycles": cycles,
        "lane_utilization": useful_macs / lane_cycles if lane_cycles else 0.0,
    }


def load_configs(path: str) -> List[Lab2Config]:
    """Load the snapshot CSV (data/lab2_2_configs.csv)."""
    import csv

    out: List[Lab2Config] = []
    with open(path, newline="", encoding="utf-8") as fh:
        lines = [ln for ln in fh if not ln.lstrip().startswith("#")]
    for row in csv.DictReader(lines):
            if not row.get("config"):
                continue
            out.append(Lab2Config(
                name=row["config"],
                p_oc=int(row["P_OC"]),
                p_k=int(row["P_K"]),
                ovl=row["OVL"].strip().lower() in ("1", "true", "yes"),
                measured_cycles=float(row["avg_cycles"]),
                area_um2=float(row["area_um2"]),
                slack_ns=float(row["slack_ns"]),
                cells=int(float(row["cells"])),
            ))
    return out


def pareto_front(points: Iterable[Tuple[str, float, float]]) -> List[str]:
    """Names of non-dominated points minimising (x, y)."""
    pts = list(points)
    front = []
    for n, x, y in pts:
        dominated = any(
            (x2 <= x and y2 <= y and (x2 < x or y2 < y)) for m, x2, y2 in pts if m != n
        )
        if not dominated:
            front.append(n)
    return front


def validate(configs: List[Lab2Config], layer: Optional[Lab2Layer] = None) -> List[Dict[str, object]]:
    layer = layer or Lab2Layer()
    rows: List[Dict[str, object]] = []
    for cfg in configs:
        naive = predict_naive(cfg, layer)
        ic = predict_iteration_cases(cfg, layer)
        pred = ic["analytic_cycles"]
        meas = cfg.measured_cycles
        adp = cfg.area_um2 * meas
        rows.append({
            "config": cfg.name,
            "P_OC": cfg.p_oc,
            "P_K": cfg.p_k,
            "OVL": int(cfg.ovl),
            "measured_cycles": meas,
            "naive_peak_cycles": naive,
            "naive_err_pct": 100.0 * (naive - meas) / meas,
            "analytic_cycles": pred,
            "analytic_abs_err": pred - meas,
            "analytic_err_pct": 100.0 * (pred - meas) / meas,
            "whitebox_derived": True,
            "total_macs": layer.macs,
            "lane_utilization_pct": 100.0 * ic["lane_utilization"],
            "calc_per_group": ic["calc_per_group"],
            "tail_taps_masked": ic["tail_taps_masked"],
            "groups_per_pixel": ic["groups_per_pixel"],
            "drain_cycles_exposed": ic["drain_cycles_exposed"],
            "area_um2": cfg.area_um2,
            "cells": cfg.cells,
            "slack_ns": cfg.slack_ns,
            "adp_area_x_cycles": adp,
            "adp_rel_to_P_OC1": 0.0,  # filled below
            "macs_per_cycle": layer.macs / meas,
            "macs_per_cycle_per_mm2": (layer.macs / meas) / (cfg.area_um2 / 1e6),
            "energy_proxy_rel": 0.0,  # filled below
        })
    base_adp = next(r["adp_area_x_cycles"] for r in rows if r["config"] == "P_OC1")
    for r in rows:
        r["adp_rel_to_P_OC1"] = r["adp_area_x_cycles"] / base_adp
        r["energy_proxy_rel"] = r["adp_area_x_cycles"] / base_adp
    return rows
