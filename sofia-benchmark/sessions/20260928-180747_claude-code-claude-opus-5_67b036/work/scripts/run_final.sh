#!/usr/bin/env bash
# Verdict + every figure, in one job.
#
# Order matters: the catalogue's standard set is drawn FIRST and the task's
# seven second, because both define a fig_percolation.png and the task's
# version (which also has to state explicitly when a percolation level is
# never reached) is the one that must survive.
set -euo pipefail

echo "################ verdict ################"
python scripts/verdict.py \
    --gel outputs/gel-analysis.json --eq outputs/eq-analysis.json \
    --arrest outputs/arrest-table.json \
    --runinfo outputs/Gelation-BD-part00-runinfo.json \
    --equilibration outputs/equilibration.json \
    --gel-start outputs/gel-start.json \
    --max-steps-allowed 100000000 \
    --out outputs/verdict.json

echo "################ catalogue standard figures ################"
python scripts/make_figures_std_lib.py --gel outputs/gel-analysis.json \
    --eq outputs/eq-analysis.json --verdict outputs/verdict.json \
    --kT 0.1 --outdir figures --json-out outputs/figures-standard.json

echo "################ the seven task figures ################"
python scripts/make_figures.py --gel outputs/gel-analysis.json \
    --eq outputs/eq-analysis.json --arrest outputs/arrest-table.json \
    --poresize outputs/poresize.json \
    --poresize-npz outputs/poresize-samples.npz \
    --figdir figures --json-out outputs/figures.json

echo "################ figures present ################"
ls -la figures/
