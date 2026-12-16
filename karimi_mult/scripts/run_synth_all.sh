#!/bin/bash
# Synthesize all multiplier variants sequentially with Cadence Genus + GPDK045
# (typical corner, 1.2 V, 25 C; aiarch_lab2_2.lib derived from GPDK045 typical.lib).
# Run on the XLAB node from ~/karimi_repro/synth.
set -u
source /etc/profile.d/eda.sh >/dev/null 2>&1
LIB=$HOME/ai-design-2026/lab2/lab2_2/build/dse/lib/aiarch_lab2_2.lib
COMMON="rtl/comp_3x3_2.v rtl/approx_comp_derived.v rtl/exact_blocks.v"
run_one() {
  name=$1; top=$2; shift 2
  files="$*"
  out="run_${name}"
  mkdir -p "$out"
  echo "=== SYNTH $name ($top) ==="
  TOP=$top RTL_FILES="$files" LIB=$LIB OUTDIR=$out CLK_PERIOD=10.0 \
    timeout 300 genus -no_gui -files scripts/synth_genus.tcl -log $out/genus > $out/stdout.log 2>&1
  grep -E "SYNTH_DONE|SYNTH_FAILED|POWER_REPORT|ACTIVITY" $out/stdout.log | tail -3
}
run_one dadda_exact       mult_dadda_exact_8 "$COMMON rtl/mult_dadda_exact_8.v"
run_one d1                mult_apx_d1        "$COMMON rtl/mult_apx_d1.v"
run_one d2                mult_apx_d2        "$COMMON rtl/mult_apx_d2.v"
for v in a b c e f g; do
  run_one f8$v mult_apx_f8$v "$COMMON rtl/generated/mult_apx_f8$v.v"
done
for v in a b c d e g; do
  run_one f10$v mult_apx_f10$v "$COMMON rtl/generated/mult_apx_f10$v.v"
done
run_one cell_comp332 comp_3_3_2 "rtl/comp_3x3_2.v"
echo "ALL_SYNTH_DONE"
