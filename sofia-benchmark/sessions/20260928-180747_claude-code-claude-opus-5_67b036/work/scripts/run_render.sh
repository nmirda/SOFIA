#!/usr/bin/env bash
# OVITO renders of the two final configurations, plus the snapshot QC.
#
# Kept as a script because submit_job echoes the command line inside double
# quotes, so the quoted --title arguments would break the generated sbatch
# wrapper before anything ran.
#
# The renders MUST use the separate post-processing venv with its gllibs on
# LD_LIBRARY_PATH, or the ovito import dies with
#   ImportError: libOpenGL.so.0: cannot open shared object file
set -euo pipefail

OVITO_PY=/projects/props/Narges/software/postproc-venv/bin/python
export LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:${LD_LIBRARY_PATH:-}

echo "=== RENDER GEL (final frame, step 1e8) ==="
$OVITO_PY scripts/render_ovito.py \
  --gsd outputs/Gelation-BD-part00.gsd --frame -1 \
  --prefix render_gel --combined figures/fig_render.png \
  --title "gel, final frame: N=500, phi=0.10, D0=20 kT, kappa=30, 1e8 BD steps" \
  --json-out outputs/render.json

echo "=== RENDER EQUILIBRIUM (final frame of the D0=0 baseline) ==="
$OVITO_PY scripts/render_ovito.py \
  --gsd outputs/EquilibriumBaseline-BD.gsd --frame -1 \
  --prefix render_eq --combined figures/fig_render_equilibrium.png \
  --title "equilibrium run (D0=0), final frame -- the free-diffusion baseline" \
  --json-out outputs/render_eq.json

echo "=== SNAPSHOT QC ==="
python scripts/snapshot_qc.py \
  --render-json outputs/render.json \
  --analysis outputs/gel-analysis.json \
  --out outputs/snapshot_qc.json

echo "=== DONE ==="
ls -la figures/
