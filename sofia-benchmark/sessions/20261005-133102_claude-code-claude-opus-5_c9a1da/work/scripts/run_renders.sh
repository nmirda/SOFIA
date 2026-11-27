#!/bin/bash
# fig_render.png for both runs: four views of the final configuration.
#
# Two things make a wrapper necessary rather than passing the command to
# submit_job: OVITO lives in a separate venv that also needs its own gllibs on
# LD_LIBRARY_PATH (without them the import dies with
# "libOpenGL.so.0: cannot open shared object file"), and submit_job echoes the
# command inside double quotes, so a quoted --title with spaces becomes a bash
# syntax error in the generated sbatch wrapper.  Never run this on the login
# node: a direct run there was SIGKILLed (exit 137).
#
# These are single-type Brownian runs with no explicit solvent, so the render
# script's solvent machinery is switched off by pointing --solvent-type at a
# type id that no particle has (-1).  Every particle is then drawn as a colloid
# at its stored radius.
set -euo pipefail
cd "$(dirname "$0")/.."

VENV=/projects/props/Narges/software/postproc-venv
export LD_LIBRARY_PATH=$VENV/gllibs:${LD_LIBRARY_PATH:-}
PY=$VENV/bin/python

render () {   # $1 = run letter, $2 = gsd, $3 = N, $4 = L
  local run=$1 gsd=$2 N=$3 L=$4
  mkdir -p "figures/run$run"
  echo "=== run $run: $gsd ==="
  $PY scripts/render_ovito.py \
    --gsd "$gsd" --frame -1 --colloid-type 1 --solvent-type -1 \
    --solvent hide --size 900 900 \
    --prefix "run${run}" --outdir "figures/run$run/tiles" \
    --combined "figures/run$run/fig_render.png" \
    --json-out "outputs/run${run}-render.json" \
    --title "Run $run: BD colloidal gel, N = $N, phi = 0.10, D0 = 20 kT - final frame" \
    --caption "Final configuration of the gelation run. $N colloids drawn at their stored radius 1.0; no explicit solvent in a Brownian run. Black wireframe = periodic simulation cell, L = $L. Particles straddling the wireframe are at the periodic boundary and are not wrapped. Views: front, right, top, perspective, all from one camera fixed by the simulation cell so run A and run B are directly comparable."
}

LASTA=$(ls outputs/RunA-Gelation-part*.gsd 2>/dev/null | sort | tail -1)
LASTB=$(ls outputs/RunB-Gelation-part*.gsd 2>/dev/null | sort | tail -1)
[ -n "$LASTA" ] && render A "$LASTA" 500 27.564674
[ -n "$LASTB" ] && render B "$LASTB" 3000 50.088338

echo "=== done ==="
ls -la figures/runA figures/runB 2>/dev/null || true
