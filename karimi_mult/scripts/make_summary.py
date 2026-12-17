"""Build the top-level summary manifest results/summary.json for the review."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "model"))
sys.path.insert(0, HERE)

import compressor_model as cm


def load(rel):
    p = os.path.join(ROOT, "results", rel)
    if not os.path.isfile(p):
        return None
    return json.load(open(p, encoding="utf-8"))


def main():
    results = os.path.join(ROOT, "results")
    metrics = load("metrics_all.json")
    synth = load("synth_summary.json")
    sweeps = load("sweeps.json")
    image = load("image_metrics.json")
    bias = load("bias_analysis.json")
    gg = load("golden_gate_debug.json")
    rtl_manifest = load("rtl_sim/manifest.json")
    cmp_xrun = load("rtl_sim/compare_xrun.json")
    cmp_vcs = load("rtl_sim/compare_vcs.json")

    t6_rows, t6_ok = cm.verify_table6(verbose=False)
    t1 = cm.table1_dump()
    t1_wrong = sum(r["ways"] for r in t1 if "X" in (r["Cout_mark"], r["Carry_mark"], r["Sum_mark"]))
    t1_abs = sum(r["absED"] * r["ways"] for r in t1)

    d1 = metrics["mult_apx_d1"]; d2 = metrics["mult_apx_d2"]
    paper_t4 = {
        "D1": {"MED": 297.9, "NED": 4.58e-3, "ER": 66.9},
        "D2": {"MED": 409.7, "NED": 6.30e-3, "ER": 94.5},
        "Dadda": {"delay_ns": 1.26, "area_um2": 1040, "power_uW": 582.33},
        "D1_hw": {"delay_ns": 0.85, "area_um2": 786, "power_uW": 373.90, "PDAP": 249.82, "PDAEP": 74.43},
        "D2_hw": {"delay_ns": 0.80, "area_um2": 492, "power_uW": 229.31, "PDAP": 90.22, "PDAEP": 36.96},
    }
    ours = {"D1": {"MED": d1["MED"], "NED": d1["NED"], "ER": d1["ER_pct"], "MaxED": d1["MaxED"]},
            "D2": {"MED": d2["MED"], "NED": d2["NED"], "ER": d2["ER_pct"], "MaxED": d2["MaxED"]}}
    if gg:
        gA = gg["A_row_order"]
        gC = gg["C_orientation_masks"]
        gF = gg["F_random_permutations"]
        gG_single = gg["G_swaps"]
        gG = gG_single["two_swap"]
        c_er = (gC["ER_min"], gC["ER_max"])
        debug_summary = (
            "figure-decoded netlists verified dot-by-dot; "
            f"{gC['n_masks']} per-column PP orientation masks (D1 ER range {c_er[0]:.2f}-{c_er[1]:.2f}%), "
            f"1024 Cin-cascade variants, "
            f"{gG_single['n_single_swaps']} single swaps + {gG['n_ordered_pair_products']} ordered two-swap pair products "
            f"({gG['n_unique_two_swap_assignments']} unique two-swap assignments, "
            f"{gG['n_unique_assignments_identity_plus_single_plus_two']} unique assignments incl. identity/singles), "
            f"{gF['n_samples']} seeded random permutations, stage-2 cascade on/off all explored; "
            f"no explored assignment matches the paper's D1 MED together with ER "
            f"(closest to paper MED=297.9: MED {gG['closest_to_paper_MED_297.9']['MED']:.3f} with ER "
            f"{gG['closest_to_paper_MED_297.9']['ER']:.3f}%; best MED among ER-matching swaps: "
            f"{gG['min_MED_among_ER_matching']:.3f}); "
            f"D1/D2 MED are {gF['corr_D1MED_D2MED']:.4f}-correlated across the {gF['n_samples']} random assignments while the "
            f"paper's D1->D2 MED gap ({gF['paper_D2_minus_D1_MED']:.1f}) exceeds the "
            f"{gF['D2_minus_D1_MED_range'][0]:.2f}-{gF['D2_minus_D1_MED_range'][1]:.2f} range of those samples. "
            "No asymmetric box port-swap search is implemented."
        )
    else:
        debug_summary = None
    golden = {
        "compressor_table1": {
            "rows": len(t1), "wrong_patterns": f"{t1_wrong}/128", "wrong_fraction": t1_wrong / 128.0,
            "mean_abs_ED": f"{t1_abs}/128 = 13/16 = {t1_abs/128.0}", "normalization_denominator": 10, "max_observed_abs_ED": 4,
            "NEDC": "13/160 = 0.08125", "all_errors_underestimates": True,
            "ED_values": {"2": 44, "4": 4},
            "matches_paper_table1": True,
        },
        "compressor_table6": {
            "all_match": bool(t6_ok),
            "compressors": [{"name": r["name"], "NEDC_ours": r["NEDC"], "NEDC_float": r["NEDC_float"],
                             "paper": r["paper_NEDC"], "wrong": f"{r['wrong']}/{r['patterns']}",
                             "all_underestimate": r["all_underestimate"]} for r in t6_rows],
            "note": "paper prints 0.0555 for 3,3:2 Without Cin; exact value is 1/18=0.055556 (rounding)",
        },
        "multiplier_table4": {
            "paper": paper_t4,
            "ours_row_order_PP_assignment": ours,
            "status": {
                "D1_ER": "MATCH (66.954% vs 66.9%)",
                "D2_ER": "MATCH (94.446% vs 94.5%)",
                "D1_MED": "MISMATCH (+18.7%: 353.70 vs 297.9); NED 5.44e-3 vs 4.58e-3",
                "D2_MED": "MISMATCH (+4.6%: 428.53 vs 409.7); NED 6.59e-3 vs 6.30e-3",
                "D1_NED": "MISMATCH (5.44e-3 vs 4.58e-3)",
                "D2_NED": "MISMATCH (6.59e-3 vs 6.30e-3)",
                "exact_match": False,
                "all_errors_underestimates": True,
                "overestimates_D1_D2": [d1["n_negative"], d2["n_negative"]],
            },
            "debug_evidence": {
                "file": "results/golden_gate_debug.json",
                "summary": debug_summary,
                "checks": {
                    "orientation_masks_n": gC["n_masks"] if gg else None,
                    "orientation_masks_D1_ER_range": [gC["ER_min"], gC["ER_max"]] if gg else None,
                    "single_swaps_n": gg["G_swaps"]["n_single_swaps"] if gg else None,
                    "two_swap_unique_assignments": gg["G_swaps"]["two_swap"]["n_unique_two_swap_assignments"] if gg else None,
                    "two_swap_min_MED_given_ER_within_0.06_of_66.9": gg["G_swaps"]["two_swap"]["min_MED_among_ER_matching"] if gg else None,
                    "two_swap_closest_to_paper_MED_297.9": gg["G_swaps"]["two_swap"]["closest_to_paper_MED_297.9"] if gg else None,
                    "random_permutations_D1_ER_range": gF["D1_ER_range"] if gg else None,
                    "random_permutations_D2_minus_D1_MED_range": gF["D2_minus_D1_MED_range"] if gg else None,
                    "port_swap_search_implemented": False,
                },
            },
        },
        "rtl_simulation": {
            "xrun_all_variants_bit_exact": bool(cmp_xrun and cmp_xrun.get("all_pass")),
            "vcs_dadda_d1_d2_bit_exact": bool(cmp_vcs and cmp_vcs.get("all_pass")),
            "variants": [v["variant"] for v in rtl_manifest["variants"]] if rtl_manifest else [],
            "dadda_exact_passes_65536": bool(cmp_xrun and cmp_xrun["results"]["mult_dadda_exact_8"]["bit_exact_pass"]),
            "evidence": ["results/rtl_sim/compare_xrun.json", "results/rtl_sim/compare_vcs.json",
                         "results/rtl_sim/logs/", "results/rtl_sim/manifest.json"],
        },
    }

    synth_summary = {}
    if synth:
        rows = {r["run"]: r for r in synth["rows"]}
        for k in ["dadda_exact", "d1", "d2"]:
            r = rows[k]
            synth_summary[k] = {kk: r.get(kk) for kk in
                                ["cell_count", "area_um2", "delay_ns", "dyn_uW", "leak_uW", "total_uW",
                                 "PDP_fJ", "PDAP_paper_x1e-30", "PDAP_SI_x1e-30", "MED",
                                 "PDAEP_paper_x1e-33", "delay_vs_dadda_pct", "area_vs_dadda_pct",
                                 "power_vs_dadda_pct", "PDP_vs_dadda_pct", "PDAP_vs_dadda_pct"]}
        synth_summary["ratios_vs_dadda_ours"] = {
            "D1": {k: rows["d1"].get(k) for k in ["delay_vs_dadda_pct", "area_vs_dadda_pct", "power_vs_dadda_pct", "PDP_vs_dadda_pct", "PDAP_vs_dadda_pct"]},
            "D2": {k: rows["d2"].get(k) for k in ["delay_vs_dadda_pct", "area_vs_dadda_pct", "power_vs_dadda_pct", "PDP_vs_dadda_pct", "PDAP_vs_dadda_pct"]},
        }
        synth_summary["ratios_vs_dadda_paper"] = {
            "D1": {"delay_pct": -32.5, "power_pct": -35.8, "area_pct": -24.4},
            "D2": {"delay_pct": -36.5, "power_pct": -60.6, "area_pct": -52.7},
            "paper_abs": {"Dadda": {"delay_ns": 1.26, "area_um2": 1040, "power_uW": 582.33},
                          "D1": {"delay_ns": 0.85, "area_um2": 786, "power_uW": 373.90},
                          "D2": {"delay_ns": 0.80, "area_um2": 492, "power_uW": 229.31}},
        }
        synth_summary["flow"] = {
            "tool": "Cadence Genus 19.17 (legacy UI, medium effort, syn_generic/syn_map/syn_opt)",
            "library": "aiarch_lab2_2.lib (GPDK045 typical corner, 1.2 V, 25 C; derived from GPDK045 typical.lib)",
            "constraints": "virtual clock 10 ns; input/output delay 0; input transition 0.1 ns; output load 0.01 pF; purely combinational",
            "delay_metric": "report_timing 'Data Path' (ps) of worst input->output path, converted to ns",
            "power_metric": "report_power after syn_opt with Genus vectorless default activity (no SAIF/VCD; set_switching_activity unavailable in Genus 19.1 legacy UI); dynamic power is therefore comparable across our designs but NOT to the paper's absolute values (paper states a 1 V supply, but toggle rate, frequency and wireload are not stated)",
            "area_metric": "report_area Total Cell Area (um^2), physical-only cells excluded",
            "scaling": "PDP[fJ]=(Pdyn+Pleak)[uW]*delay[ns]; PDAP_paper=PDP*area/1000 (paper normalization); PDAP_SI=PDP*area*1000; PDAEP_paper=PDAP_paper*MED/1000",
        }
        synth_summary["standalone_comp_3_3_2"] = {kk: rows["cell_comp332"].get(kk) for kk in
                                                  ["cell_count", "area_um2", "delay_ns", "total_uW"]}

    sweeps_summary = {}
    if sweeps:
        sweeps_summary = {
            "fig8_checks": sweeps["checks_fig8"],
            "fig10_checks": sweeps["checks_fig10"],
            "fig8_table": sweeps["fig8"],
            "fig10_table": sweeps["fig10"],
            "files": ["results/sweeps_fig8.csv", "results/sweeps_fig10.csv",
                      "results/plots/fig8_sweep.png", "results/plots/fig10_sweep.png"],
        }

    image_summary = {}
    if image:
        image_summary = {
            "paper_table5_means": {"D1": {"PSNR": 28.29, "SSIM": 0.946871}, "D2": {"PSNR": 22.47, "SSIM": 0.892929}},
            "ours_means_substitute_images": {
                "D1": {"PSNR": image["summary"]["mult_apx_d1"]["PSNR_mean"], "SSIM": image["summary"]["mult_apx_d1"]["SSIM_mean"]},
                "D2": {"PSNR": image["summary"]["mult_apx_d2"]["PSNR_mean"], "SSIM": image["summary"]["mult_apx_d2"]["SSIM_mean"]},
            },
            "ours_per_image": {
                "D1": {k: {"PSNR": v["PSNR"], "SSIM": v["SSIM"]} for k, v in image["summary"]["mult_apx_d1"]["per_image"].items()},
                "D2": {k: {"PSNR": v["PSNR"], "SSIM": v["SSIM"]} for k, v in image["summary"]["mult_apx_d2"]["per_image"].items()},
            },
            "all_variants_means": {k: {"PSNR": v["PSNR_mean"], "SSIM": v["SSIM_mean"]} for k, v in image["summary"].items()},
            "n_approximate_variants_in_image_metrics": len(image["summary"]),
            "n_images": image.get("n_images", len(image["images"])),
            "unique_images": image.get("unique_images"),
            "images": image["images"],
            "image_source_sha256": image.get("image_source_sha256"),
            "sensitivity": image["sensitivity"],
            "pipeline": image["pipeline"],
            "substitution_note": (
                f"Local Image Sharpness Database (sharpnessmapdb.zip) could not be downloaded (no internet); "
                f"{image.get('n_images', len(image['images']))} pairwise-distinct scikit-image RGB images "
                f"({', '.join(image['images'])}) resized to 384x284 are used instead. "
                f"skimage.data.cat() is byte-identical to skimage.data.chelsea(), so it is NOT used; "
                f"image_sharpen.py asserts pairwise-distinct SHA-256 hashes of the 6 source and 6 resized images. "
                f"Absolute PSNR/SSIM differ from Table 5; ordering D1>D2 and magnitude ranges agree."),
            "files": ["results/image_metrics.csv", "results/image_metrics.json",
                      "results/plots/fig_image_psnr_ssim.png", "results/plots/fig_image_sharpening_samples.png",
                      "results/images/"],
        }

    new_findings = {}
    if bias:
        new_findings["bias_analysis"] = {
            "all_variants_strictly_underestimate": True,
            "D1_signed_error": bias["signed_error"]["mult_apx_d1"],
            "D2_signed_error": bias["signed_error"]["mult_apx_d2"],
            "constant_bias_correction": {
                "D1": {k: v for k, v in bias["bias_correction"]["mult_apx_d1"].items() if k != "curve"},
                "D2": {k: v for k, v in bias["bias_correction"]["mult_apx_d2"].items() if k != "curve"},
            },
            "image_bias_experiment": image["bias_corrected"] if image else None,
            "operand_profile": bias["operand_profile"],
        }
        new_findings["error_pattern_vs_image_quality"] = {
            "n_variants": bias["error_pattern_analysis"].get("n_variants", len(bias["error_pattern_analysis"]["variants"])),
            "variants_note": bias["error_pattern_analysis"].get("note_variants"),
            "feature_correlations_spearman_vs_PSNR": {k: v["spearman_vs_PSNR"] for k, v in bias["error_pattern_analysis"]["feature_correlations"].items()},
            "feature_correlations_p_PSNR": {k: v["p_PSNR"] for k, v in bias["error_pattern_analysis"]["feature_correlations"].items()},
            "statistics_note": bias["error_pattern_analysis"].get("statistics_note"),
            "examples": bias["error_pattern_analysis"]["examples"],
            "files": ["results/bias_analysis.json", "results/error_pattern_analysis.json",
                      "results/plots/fig_bias_correction.png", "results/plots/fig_error_pattern_vs_psnr.png",
                      "results/plots/fig_heatmap_ED_D1_D2.png", "results/ed_map_mult_apx_d1.npy",
                      "results/ed_map_mult_apx_d2.npy"],
        }

    summary = {
        "paper": "Karimi, Mirzaee, Fakeri-Tabrizi, Roohi, 'Design and evaluation of ultra-fast 8-bit approximate multipliers using novel multicolumn inexact compressors', Int. J. Circuit Theory Appl. 51(7):3454-3479, 2023 (arXiv:2107.11881)",
        "golden_gate": golden,
        "sweeps": sweeps_summary,
        "synthesis": synth_summary,
        "image_sharpening": image_summary,
        "new_findings": new_findings,
        "assumptions": [
            "PP assignment of the paper's stylized triangle: row r of column c -> canonical pp_c{c}_{r-|c-7|} (A index ascending = standard array column order). The paper does not specify this mapping; it affects MED strongly (ER much less).",
            "Design #2 I3' (3,3:2 @ (8,7) rows r2-4) has its Cin tied 0 (no carry arrow in Fig. 10(f)); verified as the only choice without overestimates. S4' stage-2 box Cin tied 0.",
            "Exact 4:2 compressor in the MSB chain uses the standard convention (Cout weight 2^(k+1), feeds the Cin of the 4:2 at column k+1); exact chain verified value-preserving in Python.",
            "Image sharpening pipeline choices: edge-replicate padding, per-channel 8-bit, B=clip(round_half_up(N/273),0,255), S=clip(round_half_up(I+1.5*(I-B)),0,255), PSNR/SSIM via skimage against exact-sharpened reference; 6 pairwise-distinct substitute images (scikit-image: astronaut, coffee, chelsea, rocket, stereo_motorcycle left view, hubble_deep_field) resized to 384x284; exact Dadda baseline is the reference, correlations use the 14 approximate variants.",
            "Genus synthesis: GPDK045 typical corner 1.2 V (paper used Synopsys DC 45 nm 1 V), vectorless default-activity power, 10 ns virtual clock, 0 I/O delays. Ratios/rankings comparable; absolute values differ.",
            "VCS/Xcelium exhaustive vectors (65536) match Python bit-exactly for all 15 variants; Python golden model is the reference.",
        ],
        "limitations": [
            "Paper Table 4 MED/NED for Design #1 and #2 could not be matched exactly: ER matches <=0.06 pp, MED is +18.7% (D1) and +4.6% (D2) with the figure-faithful row-order assignment. Extensive debugging (see results/golden_gate_debug.json) over all explored families (8192 orientation masks, 1024 Cin-cascade toggles, 140 single swaps + 9534 unique two-swap assignments, 60 random permutations, stage-2 cascade off) did not find any PP assignment or structural toggle reproducing both paper MED and ER; across the 60 explored random assignments the paper's D1->D2 MED gap (111.8) is well outside the observed 74.8-79.4 range. (An independent checker in research/karimi_golden_check.md found a D2-only witness wiring; the joint D1+D2 Table 4 pair remains unmatched in all explored families.) ER alone is not treated as validation of the assignment because ER spans ~6 pp across masks/permutations and the paper's ER values fall inside that range.",
            "Fig. 8(a)-(c),(e)-(g) and Fig. 10(a)-(e),(g) bit-level netlists were decoded from the PDF vector primitives (dot rows, boxes, carry arrows); PP-to-dot assignment assumption applies to all.",
            "No exact 6:2-compressor accurate baseline (reference [40]) implemented; not required for the golden gate.",
            "Absolute synthesis numbers (area/power/delay) and all dynamic power numbers differ from paper's Synopsys DC flow (paper: 45 nm, 1 V supply; ours: GPDK045 typical 1.2 V); power uses Genus vectorless default activity because the paper does not state toggle rate/frequency/wireload and Genus 19.1 legacy UI has no set_switching_activity.",
            "Image experiment uses 6 substitute images (original Local Image Sharpness Database unavailable offline); absolute PSNR/SSIM therefore differ from Table 5.",
        ],
        "evidence_files": {
            "compressor_truth_table": "results/../model/compressor_model.py output (regenerate with python model/compressor_model.py)",
            "pdf_figure_decode": ["results/fig_vector_decode.json", "results/fig_structures.json", "results/pdf_pages/"],
            "rtl_sim": ["results/rtl_sim/compare_xrun.json", "results/rtl_sim/compare_vcs.json",
                        "results/rtl_sim/logs/", "results/rtl_sim/dumps/", "results/rtl_sim/golden/"],
            "synth": ["results/synth_summary.csv", "results/synth_summary.json", "results/synth/run_*/"],
            "metrics": ["results/metrics_all.json", "results/ed_hist_d1_d2.csv", "results/ed_map_mult_apx_d1.npy", "results/ed_map_mult_apx_d2.npy"],
            "sweeps": ["results/sweeps.json", "results/sweeps_fig8.csv", "results/sweeps_fig10.csv"],
            "image": ["results/image_metrics.csv", "results/image_metrics.json", "results/images/"],
            "bias": ["results/bias_analysis.json", "results/bias_correction.csv", "results/error_pattern_analysis.json"],
            "plots": "results/plots/",
        },
    }
    json.dump(summary, open(os.path.join(results, "summary.json"), "w", encoding="utf-8"), indent=2)
    print("summary.json written")
    print(json.dumps(golden["multiplier_table4"]["status"], indent=1))
    print("synth ratios ours:", json.dumps(synth_summary.get("ratios_vs_dadda_ours"), indent=1))
    print("image means:", json.dumps(image_summary.get("ours_means_substitute_images"), indent=1))
    print("table6 all match:", golden["compressor_table6"]["all_match"], "rtl xrun all pass:", golden["rtl_simulation"]["xrun_all_variants_bit_exact"])


if __name__ == "__main__":
    main()
