#!/bin/bash
# Catalogue post-processing for RUN A (N = 500), gelation + its D0 = 0 baseline.
#
# Run A's gelation started from the LAST FRAME of the reference's own
# equilibrated trajectory and was never re-equilibrated, so three different
# trajectories are analysed here and must not be confused:
#   RefEquilibrium-BD.gsd  the reference's equilibration stage -- run A's
#                          STARTING CONDITION.  Analysed because the catalogue
#                          requires the equilibration stage to be judged, and
#                          because it is the initial condition of the gel run.
#   RunA-EqBaseline.gsd    our own long D0 = 0 continuation from that same
#                          frame.  NOT an equilibration of run A -- it is the
#                          free-diffusion MSD baseline, long enough to cover
#                          the lag range the gel late window uses.
#   RunA-Gelation-part*.gsd the gelation chain itself.
set -uo pipefail
cd "$(dirname "$0")/.."

GA=$(ls outputs/RunA-Gelation-part*.gsd 2>/dev/null | sort)
echo "run A gelation files: $GA"

echo "################ run A gelation ################"
python scripts/run_analysis.py --gsd $GA --label runA-gel \
  --dt 1e-3 --period 10000 --kT 0.1 --stride 1 --frame-stride 1 \
  --out outputs/runA-gel-analysis.json

echo "################ run A D0=0 baseline ################"
python scripts/run_analysis.py --gsd outputs/RunA-EqBaseline.gsd \
  --label runA-eqbaseline --dt 1e-3 --period 10000 --kT 0.1 \
  --stride 5 --frame-stride 1 --out outputs/runA-eqbase-analysis.json

echo "################ run A reference equilibration stage ################"
python scripts/run_analysis.py --gsd outputs/RefEquilibrium-BD.gsd \
  --label runA-ref-equilibrium --dt 1e-3 --period 10000 --kT 0.1 \
  --stride 1 --out outputs/runA-refeq-analysis.json
python scripts/pressure_from_tensor.py --gsd outputs/RefEquilibrium-BD.gsd \
  --analysis outputs/runA-refeq-analysis.json
python scripts/equilibration.py --analysis outputs/runA-refeq-analysis.json \
  --sustain 10 --out outputs/runA-equilibration.json

echo "################ run A rdf / S(q) / pcf / ndf / slab ################"
python scripts/struct_extras.py --gsd $GA --label runA-gel \
  --ndf-stride 5 --out outputs/runA-gel-extras.json
python scripts/struct_extras.py --gsd outputs/RunA-EqBaseline.gsd \
  --label runA-eqbaseline --ndf-stride 5 \
  --out outputs/runA-eqbase-extras.json

echo "################ run A independent percolation cross-check ################"
LAST=$(ls outputs/RunA-Gelation-part*.gsd | sort | tail -1)
python scripts/verify_perc.py --gsd "$LAST" --frame -1 --R 1 --bond-gap 0.1

echo "DONE run A"
