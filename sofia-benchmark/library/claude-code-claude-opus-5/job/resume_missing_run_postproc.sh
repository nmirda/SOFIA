#!/bin/bash
# RESUMPTION SCRIPT (session 20261006-124452).
#
# The previous session submitted run_postproc_A.sh but never submitted
# run_postproc_B.sh, so run B's catalogue analysis JSON was missing and
# run_figures.sh skipped run B entirely ("run B: no analysis json, skipped"),
# which is why figures/runB held only fig_render.png.
#
# This script runs ONLY the four run-B analyses that are missing.  The run-B
# equilibration-stage products (runB-eq-analysis.json, runB-equilibration.json,
# runB-gel-start.json) and the pore-size products already exist from the
# previous session and are NOT recomputed.
#
# NO SIMULATION IS RUN HERE.  Every input is an existing .gsd on disk.
#
# Strides are exactly those run_postproc_B.sh specified, so the numbers are the
# ones the previous session intended: at N = 3000 the structural summary is an
# O(N^2) minimum-image pair list, so --frame-stride 2 with --stride 5 gives a
# structural point every 1e5 steps -- the same resolution as run B's live CSV.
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

echo "################ run B rdf / S(q) / pcf / ndf / slab ################"
python scripts/struct_extras.py --gsd $GB --label runB-gel \
  --ndf-stride 10 --out outputs/runB-gel-extras.json
python scripts/struct_extras.py --gsd outputs/RunB-EqBaseline.gsd \
  --label runB-eqbaseline --ndf-stride 10 \
  --out outputs/runB-eqbase-extras.json

echo "################ run B independent percolation cross-check ################"
LAST=$(ls outputs/RunB-Gelation-part*.gsd | sort | tail -1)
python scripts/verify_perc.py --gsd "$LAST" --frame -1 --R 1 --bond-gap 0.1

echo "DONE run B finish"
ls -la outputs/runB-gel-analysis.json outputs/runB-eqbase-analysis.json \
       outputs/runB-gel-extras.json outputs/runB-eqbase-extras.json
