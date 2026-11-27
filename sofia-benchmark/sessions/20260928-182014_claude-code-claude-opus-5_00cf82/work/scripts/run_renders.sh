#!/bin/bash
# Both OVITO renders of the final frame, in one compute-node job.
# A wrapper is used because submit_job echoes the command inside double quotes,
# so --title 'text with spaces' would break the generated sbatch script; and
# because a direct login-node run of the same command was Killed (exit 137).
set -euo pipefail

VENV=/projects/props/Narges/software/postproc-venv
export LD_LIBRARY_PATH=$VENV/gllibs:${LD_LIBRARY_PATH:-}
PY=$VENV/bin/python

GSD=outputs/Gelation-DPD-part00.gsd
COMMON="--gsd $GSD --frame -1 --colloid-type 1 --solvent-type 0 --size 900 900"

echo "=== colloids only ==="
$PY scripts/render_ovito.py $COMMON \
  --solvent hide \
  --prefix colloids \
  --combined figures/fig_render.png \
  --json-out outputs/render_colloids.json \
  --title 'DPD colloidal gel, phi = 0.10  -  COLLOIDS ONLY (solvent hidden)' \
  --caption 'Final configuration. 500 colloids drawn at their stored radius 1.0; all 56,548 solvent particles hidden, as the ovito_render convention requires. Black wireframe = periodic simulation cell, L = 27.565. Particles straddling the wireframe are at the periodic boundary and are not wrapped. Same camera, zoom and colloid colour as fig_render_with_solvent.png.'

echo "=== colloids + solvent ==="
$PY scripts/render_ovito.py $COMMON \
  --solvent show \
  --prefix withsolv \
  --combined figures/fig_render_with_solvent.png \
  --json-out outputs/render_with_solvent.json \
  --title 'DPD colloidal gel, phi = 0.10  -  COLLOIDS + SOLVENT' \
  --caption 'Same frame, camera, zoom and colloid colour as fig_render.png. All 56,548 solvent particles are shown, but drawn at marker radius 0.10 instead of their real radius 0.5 and at 93% transparency, so the colloid network stays visible through them. At the real solvent radius this image is a featureless block.'

echo "=== done ==="
ls -la figures figures/tiles
