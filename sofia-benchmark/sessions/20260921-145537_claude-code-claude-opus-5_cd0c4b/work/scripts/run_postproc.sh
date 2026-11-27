#!/bin/bash
# Post-processing chain: the five comparison figures, the OVITO renders, and
# the snapshot QC.  Kept as a script because submit_job echoes the command line
# inside double quotes, so a command containing its own double quotes (figure
# titles) breaks the generated sbatch wrapper.
set -euo pipefail

OVITO_PY=/projects/props/Narges/software/postproc-venv/bin/python
export LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:${LD_LIBRARY_PATH:-}

echo "=== FIGURES ==="
python scripts/make_figures.py \
  --gel outputs/gel-analysis.json \
  --eq outputs/eq-analysis.json \
  --verdict outputs/verdict.json \
  --kT 0.1 --outdir figures --json-out outputs/figures.json

echo "=== RENDER GEL (final frame) ==="
$OVITO_PY scripts/render_ovito.py \
  --gsd outputs/Gelation-BD.gsd --frame -1 \
  --prefix render_gel --combined figures/fig_render.png \
  --title "gel run: N=500, phi=0.10, D0=20 kT, kappa=30 (final frame)" \
  --json-out outputs/render.json

echo "=== RENDER EQUILIBRIUM (final frame, baseline) ==="
$OVITO_PY scripts/render_ovito.py \
  --gsd outputs/Equilibrium-BD.gsd --frame -1 \
  --prefix render_eq --combined figures/fig_render_equilibrium.png \
  --title "equilibrium run (D0=0), final frame" \
  --json-out outputs/render_eq.json

echo "=== SNAPSHOT QC ==="
python scripts/snapshot_qc.py \
  --render-json outputs/render.json \
  --analysis outputs/gel-analysis.json \
  --out outputs/snapshot_qc.json

echo "=== DONE ==="
ls -la figures/
