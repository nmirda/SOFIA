#!/bin/bash
# Three-phase occupancy on the FINAL FRAME of the four explicit-solvent DPD runs.
# Analysis only -- no simulation is run here.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p outputs figures

B=/projects/props/Narges/agent-benchmark
AG=$B/sessions/20260925-191016_claude-code-claude-opus-5_b0243c/work/outputs

run () {   # label  title  gsd
  echo "=============================================================="
  python scripts/occupancy.py \
      --gsd "$3" --label "$1" --title "$2" --frame -1 \
      --grids 96 128 160 192 256 320 --prod-grid 320 \
      --radius-check-grid 192 \
      --radius-factors 0.6 0.8 0.9 1.0 1.1 1.2 1.4 \
      --out "outputs/occ_$1.json" --slice-out "outputs/slice_$1.npz"
}

run A "agent DPD gelation"                 "$AG/Gelation-DPD-part00.gsd"
run B "agent DPD equilibration (no attraction)" "$AG/Equilibrium-DPD.gsd"
run C "reference f_contact = 100"          "$B/reference-dpd/refB/3-gelation/Gelation-DPD.gsd"
run D "reference f_contact = 1000"         "$B/reference-dpd/refA/3-gelation/Gelation-DPD.gsd"

echo "=============================================================="
echo "all four done"
ls -la outputs/
