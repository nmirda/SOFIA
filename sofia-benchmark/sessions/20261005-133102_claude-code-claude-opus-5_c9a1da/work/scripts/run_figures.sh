#!/bin/bash
# All figures: the eleven catalogue names per run (figures/runA, figures/runB)
# plus the three figures the task asks for at the top of figures/.
#
# Kept off the login node: an earlier session's login-node figure run was
# killed part way through and left three of five PNGs on disk.
set -uo pipefail
cd "$(dirname "$0")/.."

for RUN in A B; do
  [ -s outputs/run${RUN}-gel-analysis.json ] || { echo "run $RUN: no analysis json, skipped"; continue; }
  EQCLEAR=$([ "$RUN" = A ] && echo outputs/runA-refeq-analysis.json \
                           || echo outputs/runB-eq-analysis.json)
  echo "################ run $RUN catalogue figures ################"
  python scripts/make_figures.py --run "$RUN" \
    --gel outputs/run${RUN}-gel-analysis.json \
    --eq outputs/run${RUN}-eqbase-analysis.json \
    --eqclear "$EQCLEAR" \
    --gel-extras outputs/run${RUN}-gel-extras.json \
    --eq-extras outputs/run${RUN}-eqbase-extras.json \
    --arrest-table outputs/arrest-table.json \
    --poresize outputs/run${RUN}-poresize.json \
    --poresize-npz outputs/run${RUN}-poresize-samples.npz \
    --verdict outputs/run${RUN}-verdict.json \
    --kT 0.1 --outdir "figures/run$RUN"
done

echo "################ combined task figures ################"
python scripts/make_figures.py \
  --arrest-table outputs/arrest-table.json \
  --gel-A outputs/runA-gel-analysis.json \
  --gel-B outputs/runB-gel-analysis.json \
  --extras-A outputs/runA-gel-extras.json \
  --extras-B outputs/runB-gel-extras.json \
  --cap-A 3e8 --cap-B 2e8 \
  --only arrest,percolation_both,density_profile \
  --outdir figures

echo "DONE figures"
ls -la figures figures/runA figures/runB 2>/dev/null
