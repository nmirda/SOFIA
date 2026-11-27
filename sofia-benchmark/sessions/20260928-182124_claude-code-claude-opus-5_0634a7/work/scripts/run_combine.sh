#!/bin/bash
# Rebuild the two combined 2x2 figures from panel PNGs that are already
# rendered -- layout/caption fixes only, no re-rendering. Cheap, but the login
# node still SIGKILLs it while it holds four 900x900 panels in memory, so it
# goes to a compute node like everything else.
set -euo pipefail

PY=/projects/props/Narges/software/postproc-venv/bin/python
export LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:${LD_LIBRARY_PATH:-}
TITLE="DPD gelation, phi = 0.10, N = 500 colloids + 56548 solvent"

"$PY" scripts/render_ovito_dpd.py --combine-only --only colloids \
    --title "$TITLE" --json-out outputs/render_colloids.json
"$PY" scripts/render_ovito_dpd.py --combine-only --only solvent \
    --title "$TITLE" --json-out outputs/render_solvent.json

echo "=== done"
ls -l figures/fig_render.png figures/fig_render_with_solvent.png
