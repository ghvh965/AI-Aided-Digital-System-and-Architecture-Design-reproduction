# Standalone Cadence Genus synthesis script for a combinational 8x8 multiplier.
# Environment variables:
#   TOP        : top module name (e.g. mult_apx_d1)
#   RTL_FILES  : space-separated list of Verilog files
#   LIB        : liberty file (GPDK045 typical corner, 1.2 V, 25 C; aiarch teaching lib)
#   OUTDIR     : output directory for reports
#   CLK_PERIOD : virtual clock period in ns (timing over-constrained? 10 ns is relaxed,
#                so mapping is area-oriented; report_timing gives the real path delay)
if {[catch {
    set top $::env(TOP)
    set rtl_files [split $::env(RTL_FILES) " "]
    set lib $::env(LIB)
    set outdir $::env(OUTDIR)
    set period $::env(CLK_PERIOD)

    set_db max_cpus_per_server 2
    set_db syn_generic_effort medium
    set_db syn_map_effort medium
    set_db syn_opt_effort medium
    set_db hdl_error_on_blackbox true
    set_db library $lib
    foreach f $rtl_files {
        read_hdl -sv $f
    }
    elaborate $top

    # identical constraints for every design: virtual clock, 0 I/O delay so that
    # the report_timing data arrival time equals the combinational path delay,
    # 0.1 ns input transition, 0.01 pF output load.
    create_clock -name vclk -period $period
    set_input_delay 0.0 -clock vclk [all_inputs]
    set_output_delay 0.0 -clock vclk [all_outputs]
    set_input_transition 0.1 [all_inputs]
    set_load 0.01 [all_outputs]

    check_design -unresolved > $outdir/check_design.rpt
    syn_generic
    syn_map
    syn_opt
    report_area > $outdir/area.rpt
    report_gates > $outdir/gates.rpt
    report_timing > $outdir/timing.rpt
    report_qor > $outdir/qor.rpt
    write_hdl > $outdir/mapped.v

    # Power: Genus needs an activity model for dynamic power.  Apply a declared
    # uniform input activity (toggle rate 0.1, static probability 0.5) so that
    # the numbers are comparable across our designs, then report leakage too.
    set pw_ok 0
    if {![catch { set_switching_activity -toggle_rate 0.1 -static_probability 0.5 [get_ports *] } perr]} {
        set pw_ok 1
    } else {
        puts "ACTIVITY_CMD_FAILED: $perr"
    }
    if {![catch { report_power > $outdir/power.rpt } perr2]} {
        puts "POWER_REPORT_OK activity=$pw_ok"
    } else {
        puts "POWER_REPORT_FAILED activity=$pw_ok: $perr2"
    }
    puts "SYNTH_DONE TOP=$top"
} reason]} {
    puts stderr "SYNTH_FAILED: $reason"
    exit 1
}
exit
