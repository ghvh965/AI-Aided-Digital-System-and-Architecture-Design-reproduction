#!/bin/bash
# Exhaustive RTL simulation driver (run on the XLAB node inside ~/karimi_repro/sim_work).
# Covers all 15 RTL designs: 14 approximate variants + the exact Dadda baseline.
# Expects in the current directory:
#   rtl/            (rtl_emit-generated + hand-written Verilog)
#   tb/tb_mult.v
#   golden/<variant>.txt   (copy from results/rtl_sim/golden/*.txt of the repo)
#   scripts/compare_golden.py
# Produces: dumps/<variant>.txt (Xcelium), dumps_vcs/<variant>.txt (VCS, key designs),
#           logs/*.log, compare_xrun.json, compare_vcs.json
set -u
source /etc/profile.d/eda.sh >/dev/null 2>&1
mkdir -p dumps dumps_vcs logs xcelium.d
COMMON="rtl/comp_3x3_2.v rtl/approx_comp_derived.v rtl/exact_blocks.v"
declare -A TOP
TOP[mult_apx_d1]="rtl/mult_apx_d1.v"
TOP[mult_apx_d2]="rtl/mult_apx_d2.v"
TOP[mult_dadda_exact_8]="rtl/mult_dadda_exact_8.v"
for v in a b c e f g; do TOP[mult_apx_f8$v]="rtl/generated/mult_apx_f8$v.v"; done
for v in a b c d e g; do TOP[mult_apx_f10$v]="rtl/generated/mult_apx_f10$v.v"; done
ORDER="mult_dadda_exact_8 mult_apx_d1 mult_apx_d2 mult_apx_f8a mult_apx_f8b mult_apx_f8c mult_apx_f8e mult_apx_f8f mult_apx_f8g mult_apx_f10a mult_apx_f10b mult_apx_f10c mult_apx_f10d mult_apx_f10e mult_apx_f10g"
FAILED=0
for name in $ORDER; do
  top=${TOP[$name]}
  rm -f rtl_dump.txt
  timeout 180 xrun -64bit -q -clean -define DUT_MOD=$name $COMMON $top tb/tb_mult.v -l logs/xrun_${name}.log >/dev/null 2>&1
  rc=$?
  if [ -f rtl_dump.txt ]; then
    mv rtl_dump.txt dumps/${name}.txt
    grep -E "SIM_DONE|EXACT_CHECK|ERROR|\*E" logs/xrun_${name}.log | tail -3
    echo "xrun $name rc=$rc lines=$(wc -l < dumps/${name}.txt)"
  else
    echo "xrun $name FAILED rc=$rc (see logs/xrun_${name}.log)"
    tail -20 logs/xrun_${name}.log
    FAILED=1
  fi
done
# second simulator (VCS) for the three key designs
for name in mult_dadda_exact_8 mult_apx_d1 mult_apx_d2; do
  top=${TOP[$name]}
  rm -f rtl_dump.txt
  timeout 240 vcs -full64 +define+DUT_MOD=$name $COMMON $top tb/tb_mult.v -o simv_${name} -Mdir=csrc_${name} -l logs/vcs_compile_${name}.log >/dev/null 2>&1
  timeout 120 ./simv_${name} -l logs/vcs_run_${name}.log >/dev/null 2>&1
  if [ -f rtl_dump.txt ]; then
    mv rtl_dump.txt dumps_vcs/${name}.txt
    grep -E "SIM_DONE|EXACT_CHECK" logs/vcs_run_${name}.log | tail -2
    echo "vcs $name lines=$(wc -l < dumps_vcs/${name}.txt)"
  else
    echo "vcs $name FAILED (see logs/vcs_compile_${name}.log)"
    tail -10 logs/vcs_compile_${name}.log
  fi
done
python3 scripts/compare_golden.py golden dumps compare_xrun.json 2>&1 | tee logs/compare_xrun.txt
python3 scripts/compare_golden.py golden dumps_vcs compare_vcs.json mult_dadda_exact_8 mult_apx_d1 mult_apx_d2 2>&1 | tee logs/compare_vcs.txt
echo "SIM_DRIVER_DONE failed=$FAILED"
