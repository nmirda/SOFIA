#!/bin/bash
# Parameter sweep for the colloids+solvent render, front view only.
# The question: at solvent number density ~3, is there ANY combination of
# transparency / cut-away that leaves the colloid network readable?
set -euo pipefail

PY=/projects/props/Narges/software/postproc-venv/bin/python
export LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:${LD_LIBRARY_PATH:-}

GSD=/projects/props/Narges/agent-benchmark/sessions/20260925-191016_claude-code-claude-opus-5_b0243c/work/outputs/Gelation-DPD-part00.gsd
COMMON="--gsd $GSD --frame 192 --only solvent --views front --size 600 600 --outdir figures/test --max-ray-recursion 400"

run () {  # tag  transparency  cutmode
    echo "=== tag=$1 transparency=$2 cut=$3"
    "$PY" scripts/render_ovito_dpd.py $COMMON \
        --tag "_$1" --solvent-transparency "$2" --cut-mode "$3" \
        --fig-solvent "figures/test/fig_$1.png" \
        --json-out "outputs/test_$1.json" 2>&1 | grep -E '^( |===|render)' || true
}

run a 0.97 halfspace
run b 0.90 halfspace
run c 0.60 halfspace
run d 0.97 octant
run e 0.97 none

echo "=== done"; ls -l figures/test/
