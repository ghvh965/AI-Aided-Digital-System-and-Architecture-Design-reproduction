# Karimi et al. 8-bit approximate multiplier reproduction - local regeneration
# Usage:  make all       (runs all local Python steps, ~30 s, no node needed)
#         make summary   (only rebuild results/summary.json)
# Node steps (Xcelium/VCS simulations, Genus synthesis) are documented in README.md
# and implemented in tb/run_sim.sh and scripts/run_synth_all.sh.

PYTHON ?= python

.PHONY: all summary rtl metrics sweeps image bias assignment synth-parse

all:
	$(PYTHON) run_all.py

summary:
	$(PYTHON) scripts/make_summary.py

rtl:
	$(PYTHON) scripts/gen_rtl.py

metrics:
	$(PYTHON) model/metrics.py

sweeps:
	$(PYTHON) model/sweeps.py

image:
	$(PYTHON) model/image_sharpen.py

bias:
	$(PYTHON) model/bias_analysis.py

assignment:
	$(PYTHON) scripts/assignment_study.py

synth-parse:
	$(PYTHON) scripts/parse_synth.py
