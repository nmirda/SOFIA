#!/usr/bin/env bash
# OVITO render of the N=300 DPD solvent.  Needs the postproc venv and its
# gllibs on LD_LIBRARY_PATH; submit_job sources the HOOMD conda env instead,
# which is why this is a wrapper rather than a direct command.
set -euo pipefail
PY=/projects/props/Narges/software/postproc-venv/bin/python
export LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:${LD_LIBRARY_PATH:-}

GSD=outputs/sweep/sw_kT1_s0.gsd
"$PY" scripts/render_solvent.py --gsd "$GSD" --frame -1 \
    --renderer ospray --size 760 760 --samples-per-pixel 10 \
    --transparency 0.35 --out fig_render.png
ls -l figures/
