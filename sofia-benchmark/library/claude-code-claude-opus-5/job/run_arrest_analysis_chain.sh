#!/usr/bin/env bash
# Everything that reads the finished 1e8-step gelation trajectory, in one job.
#
#   the extension table at every checkpoint, against the long D0 = 0 baseline
#   the catalogue's per-frame analysis of both stages (stride 1)
#   the sensitivity of the arrest slope to the two protocol choices
#   the independent percolation cross-check on the final frame
#
# Submit it.  This reads a 238 MB, 10,001-frame trajectory several times over;
# a login-node run of a smaller version of the same thing was killed part way
# through.
set -euo pipefail

echo "################ extension table ################"
bash scripts/run_checkpoints.sh 10000000 20000000 30000000 50000000 70000000 100000000

echo "################ run_analysis: gelation (stride 1) ################"
python scripts/run_analysis.py --gsd outputs/Gelation-BD-part00.gsd \
    --label gel --dt 1e-3 --period 10000 --kT 0.1 --R 1.0 --bond-gap 0.1 \
    --stride 1 --expected-steps 100000000 --out outputs/gel-analysis.json

echo "################ run_analysis: equilibrium clear stage ################"
python scripts/run_analysis.py --gsd outputs/Equilibrium-BD.gsd \
    --label equilibrium --dt 1e-3 --period 1000 --kT 0.1 --R 1.0 \
    --bond-gap 0.1 --stride 1 --expected-steps 1000000 \
    --out outputs/eq-analysis.json

echo "################ run_analysis: equilibrium long baseline ################"
python scripts/run_analysis.py --gsd outputs/EquilibriumBaseline-BD.gsd \
    --label equilibrium-baseline --dt 1e-3 --period 10000 --kT 0.1 --R 1.0 \
    --bond-gap 0.1 --stride 1 --expected-steps 50000000 \
    --out outputs/eqbase-analysis.json

echo "################ arrest protocol sensitivity ################"
python scripts/arrest_sensitivity.py --gel outputs/Gelation-BD-part00.gsd \
    --dt 1e-3 --out outputs/arrest-sensitivity.json

echo "################ independent percolation cross-check ################"
python scripts/verify_percolation.py --gsd outputs/Gelation-BD-part00.gsd \
    --frame -1 --R 1.0 --bond-gap 0.1 | tee outputs/verify-percolation-final.txt

echo "done"
