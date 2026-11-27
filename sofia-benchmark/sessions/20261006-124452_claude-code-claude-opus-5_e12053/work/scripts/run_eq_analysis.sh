#!/bin/bash
# Equilibration post-processing for both runs' starting conditions.
#
# Run A's starting condition is the REFERENCE's equilibrated frame -- we did
# not produce it, but the catalogue's equilibration entry still has to be
# applied to it and reported, because it is the initial condition of run A's
# gelation and getting it wrong would change the gel result.  Its write period
# is 1e4 (101 frames over 1e6 steps), which is coarse for locating the
# zero-overlap window; that limitation is reported rather than hidden.
#
# Run B's starting condition is ours: 1e6 steps at D0 = 0, written every 1e3
# steps, which is the fine period the catalogue asks for.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "############ run B equilibration (N=3000, ours) ############"
python scripts/run_analysis.py \
  --gsd outputs/RunB-Equilibrium.gsd --label runB-equilibrium \
  --dt 1e-3 --period 1000 --kT 0.1 --expected-steps 1000000 \
  --stride 1 --out outputs/runB-eq-analysis.json

python scripts/equilibration.py \
  --analysis outputs/runB-eq-analysis.json --sustain 10 \
  --out outputs/runB-equilibration.json

python scripts/pick_start.py \
  --analysis outputs/runB-eq-analysis.json --sustain 10 --smooth 21 \
  --k-sigma 2.0 --out outputs/runB-gel-start.json

echo
echo "############ run A starting condition (reference equilibrated frame) ############"
python scripts/run_analysis.py \
  --gsd outputs/RefEquilibrium-BD.gsd --label runA-ref-equilibrium \
  --dt 1e-3 --period 10000 --kT 0.1 --expected-steps 1000000 \
  --stride 1 --out outputs/runA-refeq-analysis.json

python scripts/equilibration.py \
  --analysis outputs/runA-refeq-analysis.json --sustain 10 \
  --out outputs/runA-equilibration.json

python scripts/pick_start.py \
  --analysis outputs/runA-refeq-analysis.json --sustain 10 --smooth 21 \
  --k-sigma 2.0 --out outputs/runA-gel-start.json || true

echo "DONE"
