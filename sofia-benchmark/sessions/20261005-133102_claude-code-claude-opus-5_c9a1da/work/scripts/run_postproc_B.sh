#!/bin/bash
# Catalogue post-processing for RUN B (N = 3000), gelation + equilibration +
# the D0 = 0 baseline.
#
# Strides: at N = 3000 the structural summary is an O(N^2) minimum-image pair
# list, ~0.7 s a frame, so analysing all 20,001 written frames at stride 1
# would cost eight CPU-hours for no extra information.  --frame-stride 2 with
# --stride 5 gives a structural point every 1e5 steps, which is the SAME
# resolution as run B's live CSV, so the two are directly cross-checkable.
# Run A (N = 500) is analysed at stride 1 because it is cheap there.
set -uo pipefail
cd "$(dirname "$0")/.."

GB=$(ls outputs/RunB-Gelation-part*.gsd 2>/dev/null | sort)
echo "run B gelation files: $GB"

echo "################ run B gelation ################"
python scripts/run_analysis.py --gsd $GB --label runB-gel \
  --dt 1e-3 --period 10000 --kT 0.1 --frame-stride 2 --stride 5 \
  --out outputs/runB-gel-analysis.json

echo "################ run B D0=0 baseline ################"
python scripts/run_analysis.py --gsd outputs/RunB-EqBaseline.gsd \
  --label runB-eqbaseline --dt 1e-3 --period 10000 --kT 0.1 \
  --frame-stride 1 --stride 20 --out outputs/runB-eqbase-analysis.json

echo "################ run B equilibration stage ################"
python scripts/run_analysis.py --gsd outputs/RunB-Equilibrium.gsd \
  --label runB-equilibrium --dt 1e-3 --period 1000 --kT 0.1 \
  --stride 1 --out outputs/runB-eq-analysis.json
python scripts/equilibration.py --analysis outputs/runB-eq-analysis.json \
  --sustain 10 --out outputs/runB-equilibration.json
python scripts/pick_start.py --analysis outputs/runB-eq-analysis.json \
  --sustain 10 --smooth 21 --k-sigma 2.0 --out outputs/runB-gel-start.json

echo "################ run B rdf / S(q) / pcf / ndf / slab ################"
python scripts/struct_extras.py --gsd $GB --label runB-gel \
  --ndf-stride 10 --out outputs/runB-gel-extras.json
python scripts/struct_extras.py --gsd outputs/RunB-EqBaseline.gsd \
  --label runB-eqbaseline --ndf-stride 10 \
  --out outputs/runB-eqbase-extras.json

echo "################ run B independent percolation cross-check ################"
LAST=$(ls outputs/RunB-Gelation-part*.gsd | sort | tail -1)
python scripts/verify_perc.py --gsd "$LAST" --frame -1 --R 1 --bond-gap 0.1

echo "DONE run B"
