#!/bin/bash
# Does TachyonRenderer actually honour the per-particle Transparency property?
# The data carries it (verified: solvent 0.6, colloid 0.0), but three renders at
# transparency 0.97 / 0.90 / 0.60 came back byte-identical. Isolate it: vary
# ONLY the transparency, keep geometry fixed, compare checksums.
set -euo pipefail

PY=/projects/props/Narges/software/postproc-venv/bin/python
export LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:${LD_LIBRARY_PATH:-}

GSD=/projects/props/Narges/agent-benchmark/sessions/20260925-191016_claude-code-claude-opus-5_b0243c/work/outputs/Gelation-DPD-part00.gsd
COMMON="--gsd $GSD --frame 192 --only solvent --views front --size 300 300 --outdir figures/t2 --max-ray-recursion 400"

for t in 0.0 0.50 0.90 0.99; do
    for cut in none halfspace; do
        tag="${cut}_t${t}"
        "$PY" scripts/render_ovito_dpd.py $COMMON --tag "_$tag" \
            --solvent-transparency "$t" --cut-mode "$cut" \
            --fig-solvent "figures/t2/fig_$tag.png" \
            --json-out "outputs/t2_$tag.json" >/dev/null 2>&1
        echo "cut=$cut transparency=$t  md5=$(md5sum figures/t2/render_solvent_${tag}_front.png | cut -c1-32)"
    done
done
echo "=== done"
