#!/bin/bash
# Does OSPRay honour the MAGNITUDE of the per-particle Transparency property,
# where Tachyon does not? Vary only the transparency, front view, small image.
set -euo pipefail

PY=/projects/props/Narges/software/postproc-venv/bin/python
export LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:${LD_LIBRARY_PATH:-}

GSD=/projects/props/Narges/agent-benchmark/sessions/20260925-191016_claude-code-claude-opus-5_b0243c/work/outputs/Gelation-DPD-part00.gsd
COMMON="--gsd $GSD --frame 192 --only solvent --views front --size 500 500 --outdir figures/t3 --renderer ospray --samples-per-pixel 8"

for t in 0.70 0.90 0.98; do
    for cut in none halfspace; do
        tag="${cut}_t${t}"
        /usr/bin/time -f "    wall %e s" "$PY" scripts/render_ovito_dpd.py $COMMON \
            --tag "_$tag" --solvent-transparency "$t" --cut-mode "$cut" \
            --fig-solvent "figures/t3/fig_$tag.png" \
            --json-out "outputs/t3_$tag.json" >/dev/null
        echo "cut=$cut transparency=$t  md5=$(md5sum figures/t3/render_solvent_${tag}_front.png | cut -c1-32)"
    done
done
echo "=== done"
