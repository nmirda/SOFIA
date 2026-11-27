#!/usr/bin/env bash
# The post-processing chain for the bd-gel-arrest run, in one submitted job.
#
#   STRIDE=5 FIGONLY=1 bash scripts/run_postproc.sh     (quick validation pass)
#   bash scripts/run_postproc.sh                        (the real thing)
#
# It exists as a shell script rather than a submit_job command line because
# submit_job echoes the command inside double quotes, so a quoted --title
# argument produces a bash syntax error in the generated sbatch wrapper before
# anything runs.  It also keeps the figure work off the login node, where a
# direct run of the same thing got killed part way through.
set -euo pipefail

STRIDE=${STRIDE:-1}
FIGONLY=${FIGONLY:-0}
GEL=${GEL:-outputs/Gelation-BD-part00.gsd}
EQ=${EQ:-outputs/Equilibrium-BD.gsd}
EXPECTED=${EXPECTED:-100000000}

if [ "$FIGONLY" != "1" ]; then
  echo "################ run_analysis: gelation ################"
  python scripts/run_analysis.py --gsd "$GEL" --label gel --dt 1e-3 \
      --period 10000 --kT 0.1 --R 1.0 --bond-gap 0.1 --stride "$STRIDE" \
      --expected-steps "$EXPECTED" --out outputs/gel-analysis.json

  echo "################ run_analysis: equilibrium (clear stage) ################"
  python scripts/run_analysis.py --gsd "$EQ" --label equilibrium --dt 1e-3 \
      --period 1000 --kT 0.1 --R 1.0 --bond-gap 0.1 --stride 1 \
      --expected-steps 1000000 --out outputs/eq-analysis.json
fi

echo "################ figures ################"
python scripts/make_figures.py --gel outputs/gel-analysis.json \
    --eq outputs/eq-analysis.json --arrest outputs/arrest-table.json \
    --poresize outputs/poresize.json \
    --poresize-npz outputs/poresize-samples.npz \
    --figdir figures --json-out outputs/figures.json

echo "done"
