#!/bin/bash
# OVITO rendering for fig_render.png.
# Must run on a compute node: the Tachyon renderer gets OOM-killed by the
# login-node resource limits, even on a single-frame 27 kB GSD.
set -x
export LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:$LD_LIBRARY_PATH
PY=/projects/props/Narges/software/postproc-venv/bin/python

$PY -u scripts/render_ovito.py \
  --gsd outputs/Gelation-final.gsd --source-frame 3000 --source-nframes 3001 \
  --title 'Gel run, colloid BD: $\phi$ = 0.10, $N$ = 500, $D_0$ = 20 $k_BT$, $\kappa$ = 30, $k_BT$ = 0.1' \
  --subtitle 'verdict: arrested_not_percolating (largest cluster winds in $x$ and $z$, not in $y$)' \
  --colour '#0072B2' --prefix render_gel \
  --combined figures/fig_render.png --json-out outputs/render.json

# the equilibrium run's final frame, same recipe, orange, for side-by-side use
$PY -u scripts/render_ovito.py \
  --gsd outputs/Equilibrium-final.gsd --source-frame 200 --source-nframes 201 \
  --title 'Equilibrium run ($D_0$ = 0, purely repulsive): $\phi$ = 0.10, $N$ = 500' \
  --subtitle 'no attraction: 463 clusters, largest = 3 particles, no percolation' \
  --colour '#E69F00' --prefix render_eq \
  --combined figures/fig_render_equilibrium.png --json-out outputs/render_eq.json
