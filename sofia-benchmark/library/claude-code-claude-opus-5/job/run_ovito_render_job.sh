#!/bin/bash
# Produce the two required renders of the FINAL frame of the DPD gelation run.
#
# Why this wrapper exists rather than passing the command to submit_job:
#   1. submit_job sources the HOOMD conda environment; OVITO lives in a
#      SEPARATE venv (/projects/props/Narges/software/postproc-venv) and needs
#      that venv's gllibs on LD_LIBRARY_PATH, or the import dies with
#      'libOpenGL.so.0: cannot open shared object file'.
#   2. submit_job echoes the command line inside double quotes, so a quoted
#      --title argument passed straight through produces a bash syntax error in
#      the generated sbatch wrapper before anything runs.
#
# A direct login-node run of the same command was killed part way through
# (41 s, no output, no traceback), which is why this goes to a compute node.
#
# Renderer choice: OSPRay, not Tachyon. Tachyon in ovito 3.15.5 ignores the
# MAGNITUDE of the per-particle Transparency property (renders at 0.50, 0.90 and
# 0.99 came back byte-identical), which makes the solvent figure untunable.
# OSPRay honours it. Both figures use OSPRay so they match when laid side by side.
set -euo pipefail

PY=/projects/props/Narges/software/postproc-venv/bin/python
export LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:${LD_LIBRARY_PATH:-}

GSD=/projects/props/Narges/agent-benchmark/sessions/20260925-191016_claude-code-claude-opus-5_b0243c/work/outputs/Gelation-DPD-part00.gsd
FRAME=192
TITLE="DPD gelation, phi = 0.10, N = 500 colloids + 56548 solvent"

COMMON="--gsd $GSD --frame $FRAME --renderer ospray --size 900 900 --samples-per-pixel 12"

echo "=== python: $PY"
echo "=== gsd:    $GSD"
echo "=== frame:  $FRAME"

# Colloids only first: it is cheap (500 spheres) and it is the required figure,
# so it exists even if the solvent render turns out to be slow.
echo "=== [1/2] colloids only -> figures/fig_render.png"
"$PY" scripts/render_ovito_dpd.py $COMMON --only colloids \
    --title "$TITLE" --json-out outputs/render_colloids.json

# Solvent figure: half-space cut-away (the solvent in the half of the cell
# nearest the camera is removed, per view) plus a semi-transparent solvent.
# Measured alternatives: no cut-away gives a solid block with only the handful
# of surface colloids visible; a corner-octant cut-away is barely better.
echo "=== [2/2] colloids + solvent -> figures/fig_render_with_solvent.png"
"$PY" scripts/render_ovito_dpd.py $COMMON --only solvent \
    --cut-mode halfspace --solvent-transparency 0.70 \
    --title "$TITLE" --json-out outputs/render_solvent.json

echo "=== done"
ls -l figures/
