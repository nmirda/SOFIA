#!/usr/bin/env bash
# Rebuild the arrest extension table from scratch at the requested cumulative
# gelation-step checkpoints, all against the SAME long equilibrium baseline so
# every row is comparable.
#
#   bash scripts/run_checkpoints.sh 10000000 20000000 30000000 ...
#
# Submit it; do not run it on the login node.  Reading the late window of a
# 10,000-frame trajectory plus a 5,001-frame baseline is minutes of I/O and a
# login-node run of exactly this got killed part way through.
set -euo pipefail

GEL=${GEL:-outputs/Gelation-BD-part00.gsd}
EQ=${EQ:-outputs/EquilibriumBaseline-BD.gsd}
CSV=${CSV:-outputs/gel-live-part00.csv}
TABLE=${TABLE:-outputs/arrest-table.json}

rm -f "$TABLE"
for UPTO in "$@"; do
  echo "############ checkpoint: up to $UPTO gelation steps ############"
  python scripts/arrest_msd.py \
      --gel "$GEL" --eq "$EQ" --live-csv "$CSV" \
      --upto "$UPTO" --dt 1e-3 --R 1.0 --table "$TABLE"
  echo
done
echo "extension table written to $TABLE"
