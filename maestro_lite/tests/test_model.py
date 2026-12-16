"""Unit tests for maestro_lite.

Runnable with pytest (`python -m pytest tests -q`) or plain Python
(`python tests/test_model.py`).
"""

from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from maestro_lite.directives import (  # noqa: E402
    SpatialMap, TemporalMap, Cluster, parse_directive, parse_dataflow, canon_dim,
    table1_reuse, table2_hw_impl, fig4_directives, fig4_full_directives, fig5_dataflows,
    fig6_directives, table3_dataflows, instantiate_dims, TABLE3_ORDER,
)
from maestro_lite.model import (  # noqa: E402
    Layer, HwConfig, enumerate_mapping, one_d_conv_macs, reuse_classification,
    feature_map, fig6_output_coords, evaluate_dataflow, algorithmic_max_reuse,
)
from maestro_lite.energy import DEFAULT_ENERGY, energy_breakdown, normalized_energy  # noqa: E402
from maestro_lite.lab2 import (  # noqa: E402
    Lab2Config, Lab2Layer, load_configs, predict_naive, predict_iteration_cases,
    validate, pareto_front,
)

DATA_CSV = os.path.join(ROOT, "data", "lab2_2_configs.csv")
DIMS_1D = {"X": 12, "S": 6}


# ---------------------------------------------------------------------------
# directives / parsing
# ---------------------------------------------------------------------------
def test_parse_directives():
    d = parse_directive("SpatialMap(2, 2) X'")
    assert d == SpatialMap(dim="X", size=2, offset=2)
    d = parse_directive("TemporalMap(3,3) S // comment")
    assert d == TemporalMap(dim="S", size=3, offset=3)
    d = parse_directive("Cluster(3)")
    assert d == Cluster(k=3)
    assert parse_directive("   ") is None
    assert parse_directive("// only a comment") is None
    df = parse_dataflow("SpatialMap(2, 2) X'\nTemporalMap(3, 3) S")
    assert df == [SpatialMap("X", 2, 2), TemporalMap("S", 3, 3)]
    # canonical dims: Y'/X' are output-space Y/X
    assert canon_dim("X'") == "X" and canon_dim("Y'") == "Y"


def test_parse_symbolic_and_cluster():
    layer = Layer("t", n=1, k=64, c=3, y=224, x=224, r=3, s=3)
    t3 = dict(table3_dataflows(layer))
    assert set(t3) == set(TABLE3_ORDER)
    yr = t3["YR-P"]
    clusters = [d for d in yr if isinstance(d, Cluster)]
    assert clusters == [Cluster(k=3)]
    assert SpatialMap("Y", 3, 1) in yr          # Sz(R)=3
    assert TemporalMap("X", 3, 1) in yr         # Sz(S)=3
    yx = t3["YX-P"]
    assert TemporalMap("X", 8 + 3 - 1, 8) in yx
    assert Cluster(k=8) in yx
    kc = t3["KC-P"]
    assert Cluster(k=64) in kc and TemporalMap("C", 64, 64) in kc
    # parse errors
    try:
        parse_directive("Bogus(1,1) Z")
        raise AssertionError("expected ValueError")
    except ValueError:
        pass
    try:
        parse_directive("SpatialMap(1, 2) X")  # offset > size
        raise AssertionError("expected ValueError")
    except ValueError:
        pass


def test_fig4_full_directives_parse():
    dirs = fig4_full_directives()
    assert isinstance(dirs[0], TemporalMap) and dirs[0].size == 6
    assert sum(isinstance(d, Cluster) for d in dirs) == 2
    assert len(dirs) == 8   # 2 global + Cluster(3) + 2 PE-level + Cluster(1) + 2 L0 temporal


# ---------------------------------------------------------------------------
# Table 1 / Table 2 lookup
# ---------------------------------------------------------------------------
def test_table1_lookup():
    assert table1_reuse("K", "C") == (("F", "I"), "O", "Reduction")
    assert table1_reuse("X", "K") == (("F", "O"), "I", "Multicast")
    assert table1_reuse("C", "X") == (("I", "O"), "F", "Multicast")
    assert table1_reuse("X'") == (("I", "O"), "F", "Multicast")
    assert table1_reuse("S", "C") == (("F", "I"), "O", "Reduction")
    assert table1_reuse("Y", "R") == (("F", "O"), "I", "Multicast")
    assert len(table2_hw_impl("Spatial", "Reduction")) == 2
    assert "Multiple reads from a buffer (Buf -> MAC)" in table2_hw_impl("Temporal", "Multicast")


# ---------------------------------------------------------------------------
# Figure 4 (exact)
# ---------------------------------------------------------------------------
def test_fig4_mapping_and_macs():
    dirs = fig4_directives()
    steps = enumerate_mapping(DIMS_1D, dirs, num_pes=3)
    assert len(steps) == 4
    # Figure 4(e), time steps 0 and 1
    exp0 = [((0, 2), (0, 3)), ((2, 4), (0, 3)), ((4, 6), (0, 3))]
    exp1 = [((0, 2), (3, 6)), ((2, 4), (3, 6)), ((4, 6), (3, 6))]
    got0 = [(ch["X"], ch["S"]) for ch in steps[0].pe_chunks]
    got1 = [(ch["X"], ch["S"]) for ch in steps[1].pe_chunks]
    assert got0 == exp0
    assert got1 == exp1
    # time steps 2,3: outer fold over x'=6..11
    got2 = [(ch["X"], ch["S"]) for ch in steps[2].pe_chunks]
    got3 = [(ch["X"], ch["S"]) for ch in steps[3].pe_chunks]
    assert got2 == [((6, 8), (0, 3)), ((8, 10), (0, 3)), ((10, 12), (0, 3))]
    assert got3 == [((6, 8), (3, 6)), ((8, 10), (3, 6)), ((10, 12), (3, 6))]
    assert one_d_conv_macs(steps, dirs, 3) == 72
    assert feature_map() == {"input_width": 17, "x_out": 12, "s": 6}


def test_fig4_chunks_within_bounds():
    for st in enumerate_mapping(DIMS_1D, fig4_directives(), 3):
        for ch in st.pe_chunks:
            for dim, lim in DIMS_1D.items():
                b, e = ch[dim]
                assert 0 <= b <= e <= lim


# ---------------------------------------------------------------------------
# Figure 5 A-F
# ---------------------------------------------------------------------------
def test_fig5_cases_and_reuse_classification():
    dims = {"X": 12, "S": 6}
    got = {}
    for cid, name, dirs, paper in fig5_dataflows():
        npes = 6 if cid == "F" else 3
        steps = enumerate_mapping(dims, dirs, npes)
        macs = one_d_conv_macs(steps, dirs, npes)
        assert macs == 72, (cid, macs)
        rc = reuse_classification(steps)
        got[cid] = (len(steps), rc, steps)
    # A: output-stationary -> temporal output reduction + spatial weight multicast
    assert got["A"][0] == 24
    assert got["A"][1]["temporal"]["output_reduction"] is True
    assert got["A"][1]["spatial"]["weight_multicast"] is True
    assert got["A"][1]["temporal"]["weight_multicast"] is False
    # B: weight-stationary -> temporal + spatial weight multicast
    assert got["B"][1]["temporal"]["weight_multicast"] is True
    assert got["B"][1]["spatial"]["weight_multicast"] is True
    assert got["B"][1]["spatial"]["output_reduction"] is False
    # C: collaborative OS -> temporal + spatial output reduction
    assert got["C"][1]["temporal"]["output_reduction"] is True
    assert got["C"][1]["spatial"]["output_reduction"] is True
    assert got["C"][1]["spatial"]["weight_multicast"] is False
    # D: collaborative WS -> temporal weight multicast + spatial output reduction
    assert got["D"][1]["temporal"]["weight_multicast"] is True
    assert got["D"][1]["spatial"]["output_reduction"] is True
    # E: size-2 S tile -> partial temporal input multicast; 12 steps, 2 S per PE
    assert got["E"][0] == 12
    assert got["E"][1]["temporal"]["input_multicast_partial"] is True
    assert got["E"][1]["temporal"]["weight_multicast"] is True
    e_step0 = [(ch["X"], ch["S"]) for ch in got["E"][2][0].pe_chunks]
    assert e_step0 == [((0, 1), (0, 2)), ((0, 1), (2, 4)), ((0, 1), (4, 6))]
    # F: clustered -> 12 steps per cluster slot; S split inside cluster, X' across clusters
    assert got["F"][0] == 12
    assert got["F"][1]["temporal"]["weight_multicast"] is True
    assert got["F"][1]["spatial"]["output_reduction"] is True
    f0 = got["F"][2][0].pe_chunks
    assert [ch["S"] for ch in f0] == [(0, 1), (1, 2), (2, 3)]      # PEs split S within cluster
    assert [ch["X"] for ch in f0] == [(0, 1), (0, 1), (0, 1)]      # same X' across cluster 0
    assert [ch["X"] for ch in got["F"][2][1].pe_chunks] == [(2, 3)] * 3  # cluster 1: X' = {2}


# ---------------------------------------------------------------------------
# Figure 6 (row-stationary, 2 clusters x 3 PEs)
# ---------------------------------------------------------------------------
def test_fig6_row_stationary():
    dims = {"N": 2, "K": 4, "C": 6, "Y": 8, "X": 8, "R": 3, "S": 3}
    dirs = fig6_directives()
    st0 = enumerate_mapping(dims, dirs, 6, slot=0)
    st1 = enumerate_mapping(dims, dirs, 6, slot=1)
    # PE0 cluster0, step 0: Y=0, R=0 -> y'=0; PE3 cluster1: Y=1, R=0 -> y'=1
    ch0 = st0[0].pe_chunks
    assert [c["Y"] for c in ch0] == [(0, 1), (1, 2), (2, 3)]
    assert [c["R"] for c in ch0] == [(0, 1), (1, 2), (2, 3)]
    assert all(c["X"] == (0, 3) for c in ch0)
    ch1 = st1[0].pe_chunks
    assert [c["Y"] for c in ch1] == [(1, 2), (2, 3), (3, 4)]
    assert [c["R"] for c in ch1] == [(0, 1), (1, 2), (2, 3)]
    # skew: PE3 (cluster1, r=0) reads Y=1 -> same output row as cluster0
    assert ch1[0]["Y"][0] - ch1[0]["R"][0] == ch0[0]["Y"][0] - ch0[0]["R"][0] + 1
    # time step 1 shifts X window by 1
    assert st0[6].pe_chunks[0]["X"] == (1, 4)
    # output coordinates printed in Fig. 6(d) (PDF p.8):
    #   Cluster 0: y'=0, X'=0 at t=0 and X'=1 at t=1
    #   Cluster 1: y'=1, X'=0 at t=0 and X'=2 at t=1  (printed X'=2 for PE3-PE5)
    # Full table: PE0-PE5 x t=0/1 = all PEs in a cluster share (y', x').
    expected_out = {(0, 0): (0, 0), (0, 1): (0, 1), (1, 0): (1, 0), (1, 1): (1, 2)}
    for slot, steps in ((0, st0), (1, st1)):
        for t, step_idx in ((0, 0), (1, 6)):
            for ch in steps[step_idx].pe_chunks:
                assert fig6_output_coords(ch, slot) == expected_out[(slot, t)], (slot, t)
    # explicit check of the paper's Cluster 1 / time step 1 output cell
    assert fig6_output_coords(st1[6].pe_chunks[0], 1) == (1, 2)
    # MAC invariant over both clusters
    uniq = {}
    for d in dirs:
        if not isinstance(d, Cluster):
            uniq[d.dim] = d.offset
    total = 0
    for st in st0 + st1:
        for ch in st.pe_chunks:
            vol = 1
            for dim, (b, e) in ch.items():
                vol *= min(e - b, uniq.get(dim, e - b))
            total += vol
    assert total == 2 * 4 * 6 * 6 * 6 * 3 * 3 == 15552


# ---------------------------------------------------------------------------
# Analytical evaluator: MAC invariant and sanity
# ---------------------------------------------------------------------------
def _layers():
    return [
        Layer("early_r50c1", n=1, k=64, c=3, y=230, x=230, r=7, s=7, stride=2),
        Layer("early_vgg16_c1", n=1, k=64, c=3, y=224, x=224, r=3, s=3, stride=1),
        Layer("late_vgg16_c11", n=1, k=512, c=512, y=14, x=14, r=3, s=3, stride=1),
        Layer("pointwise", n=1, k=64, c=256, y=56, x=56, r=1, s=1, stride=1),
        Layer("depthwise", n=1, k=1, c=32, y=112, x=112, r=3, s=3, stride=1, depthwise=True),
    ]


def test_mac_invariant_all_dataflows():
    hw = HwConfig(num_pes=256, noc_bw_gbps=32.0)
    for layer in _layers():
        assert layer.macs == layer.n * (layer.c if layer.depthwise else layer.k * layer.c) \
            * layer.y_out * layer.x_out * layer.r * layer.s
        for name, dirs in table3_dataflows(layer):
            r = evaluate_dataflow(layer, dirs, hw, name)
            rel = abs(r.macs - layer.macs) / layer.macs
            assert rel < 1e-9, (layer.name, name, r.macs, layer.macs)


def test_evaluator_result_sanity():
    layer = Layer("late_vgg16_c11", n=1, k=512, c=512, y=14, x=14, r=3, s=3)
    hw = HwConfig()
    res = {n: evaluate_dataflow(layer, d, hw, n) for n, d in table3_dataflows(layer)}
    # deterministic
    r2 = evaluate_dataflow(layer, dict(table3_dataflows(layer))["YR-P"], hw, "YR-P")
    assert r2.runtime_cycles == res["YR-P"].runtime_cycles
    for n, r in res.items():
        assert r.runtime_cycles >= layer.macs / (hw.num_pes * hw.macs_per_pe_per_cycle) * 0.999  # compute bound
        assert r.act_reuse >= 1.0 - 1e-9
        assert r.filter_reuse >= 1.0 - 1e-9
        assert r.bw_req_gbps > 0 and r.bw_used_gbps > 0
        assert r.l2_rd_sum >= 0 and r.l2_wr_sum > 0
        # L1 reads: one input + one weight operand per MAC
        assert r.l1_rd_input == r.macs and r.l1_rd_weight == r.macs
        # reuse factor == local accesses per fetch (paper Sec. 5.1 definition)
        assert abs(r.act_reuse - r.macs / r.l2_rd_input) < 1e-6
        assert abs(r.filter_reuse - r.macs / r.l2_rd_weight) < 1e-6
    # C-P late: every PE handles distinct C, zero temporal reuse -> reuse 1.0
    assert abs(res["C-P"].act_reuse - 1.0) < 1e-9
    assert abs(res["C-P"].filter_reuse - 1.0) < 1e-9
    # buffer requirement: factor 2 of worst-case (paper Fig. 8)
    # KC-P per-PE chunk: K=1, C=1 (spatial across 64 PEs), R=3, S=3, one output px
    br = res["KC-P"].buffer_req_elems
    assert br["downstream_weight_elems"] == 2.0 * 1 * 1 * 3 * 3
    assert br["downstream_input_elems"] == 2.0 * 1 * 3 * 3
    assert br["upstream_weight_elems"] == 2.0 * 1 * 64 * 3 * 3


def test_energy_model():
    layer = Layer("early_vgg16_c1", n=1, k=64, c=3, y=224, x=224, r=3, s=3)
    r = evaluate_dataflow(layer, dict(table3_dataflows(layer))["KC-P"], HwConfig(), "KC-P")
    e = energy_breakdown(r.counts(), DEFAULT_ENERGY)
    assert abs(e["total"] - sum(e[k] for k in ("mac", "l1_rd", "l1_wr", "l2_rd", "l2_wr"))) < 1e-6
    assert abs(e["mac"] - r.macs) < 1e-6
    n = normalized_energy(e, layer.macs)
    assert abs(n["mac"] - 1.0) < 1e-9
    assert abs(n["total"] - e["total"] / layer.macs) < 1e-9
    # disabling spatial multicast / reduction must not lower energy
    hw_no_mc = HwConfig(spatial_multicast=False)
    hw_no_red = HwConfig(spatial_reduction=False)
    d = dict(table3_dataflows(layer))["KC-P"]
    e0 = energy_breakdown(r.counts())["total"]
    e1 = energy_breakdown(evaluate_dataflow(layer, d, hw_no_mc, "KC-P").counts())["total"]
    e2 = energy_breakdown(evaluate_dataflow(layer, d, hw_no_red, "KC-P").counts())["total"]
    assert e1 >= e0 and e2 >= e0


def test_algorithmic_max_reuse():
    layer = Layer("l", n=1, k=4, c=6, y=8, x=8, r=3, s=3)
    a = algorithmic_max_reuse(layer)
    assert abs(a["activation"] - layer.macs / (layer.n * layer.c * layer.y * layer.x)) < 1e-9
    assert abs(a["filter"] - layer.macs / (layer.k * layer.c * layer.r * layer.s)) < 1e-9


# ---------------------------------------------------------------------------
# lab2_2 closed-form cross-check (white-box, not an independent MAESTRO prediction)
# ---------------------------------------------------------------------------
def test_lab2_configs_and_exact_cycles():
    cfg = Lab2Config("t", p_oc=3, p_k=2, ovl=False, measured_cycles=390.0, area_um2=30123.36, slack_ns=0.521, cells=9827)
    layer = Lab2Layer()
    assert layer.macs == 1620 and layer.outputs == 90
    ic = predict_iteration_cases(cfg, layer)
    assert ic["analytic_cycles"] == 390
    assert ic["calc_per_group"] == 10 and ic["tail_taps_masked"] == 1
    assert predict_naive(cfg, layer) == 270
    cfg_ovl = Lab2Config("o", p_oc=3, p_k=2, ovl=True, measured_cycles=303.0, area_um2=33151.36, slack_ns=0.023, cells=11000)
    assert predict_iteration_cases(cfg_ovl, layer)["analytic_cycles"] == 303
    cfg2 = Lab2Config("p2", p_oc=2, p_k=1, ovl=False, measured_cycles=1170.0, area_um2=16009.644, slack_ns=2.441, cells=4610)
    ic2 = predict_iteration_cases(cfg2, layer)
    assert ic2["analytic_cycles"] == 1170 and ic2["groups_per_pixel"] == 2


def test_lab2_validation_table():
    assert os.path.exists(DATA_CSV), "data/lab2_2_configs.csv missing"
    cfgs = load_configs(DATA_CSV)
    assert [c.name for c in cfgs] == ["P_OC1", "P_OC2", "P_OC3", "P_OC3_TK2", "P_OC3_TK3",
                                      "P_OC3_TK5", "P_OC3_TK9", "P_OC2_TK2", "P_OC3_TK2_OVL"]
    rows = validate(cfgs)
    for r in rows:
        # white-box closed-form recomputation of the lab2_2 RTL FSM cycle count:
        # identical to measured cycles by construction (not an independent prediction)
        assert r["whitebox_derived"] is True
        assert abs(r["analytic_err_pct"]) < 1e-9, r
        assert r["analytic_cycles"] == r["measured_cycles"]
    # naive peak-MAC bound ignores edge/occupancy/drain -> under-predicts whenever P_OC*P_K > 1 or OVL
    for r in rows:
        assert r["naive_peak_cycles"] <= r["measured_cycles"]
    by = {r["config"]: r for r in rows}
    assert by["P_OC1"]["naive_err_pct"] > -6 and by["P_OC3_TK9"]["naive_err_pct"] < -59
    # Pareto front (area, cycles) = 8 configs, P_OC2_TK2 dominated (matches lab2_2 report)
    front = pareto_front([(r["config"], r["area_um2"], r["measured_cycles"]) for r in rows])
    assert len(front) == 8 and "P_OC2_TK2" not in front
    # ADP minimum = OVL
    adp = {r["config"]: r["adp_area_x_cycles"] for r in rows}
    assert min(adp, key=adp.get) == "P_OC3_TK2_OVL"


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except Exception as exc:  # noqa: BLE001
                failed += 1
                import traceback
                print(f"FAIL {name}: {exc}")
                traceback.print_exc()
    print("ALL TESTS PASSED" if failed == 0 else f"{failed} TEST(S) FAILED")
    sys.exit(1 if failed else 0)
