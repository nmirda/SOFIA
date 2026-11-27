#!/bin/bash
# Rebuild fig_render_with_solvent.png of the DPD gelation final frame with the
# perspective panel UNCUT.
#
# The problem being fixed: the near-half solvent cut-away had been applied to all
# four panels. In the three parallel projections (front, right, top) the cut
# plane is perpendicular to the line of sight and reads correctly. In the
# PERSPECTIVE panel the same plane is seen obliquely, so the emptied near half
# reads as a large physical cavity in the sample. There is no cavity: the sampled
# void fraction is 0.89992 against 1 - phi = 0.90000, so the solvent fills the
# whole cell. Only the region the render deleted was empty.
#
# What this does, and what it deliberately does NOT do:
#   * front, right, top   -- NOT re-rendered. The panel PNGs from session
#     20260928-182124_claude-code-claude-opus-5_0634a7 were copied in and are
#     reused byte for byte (--reuse-views), so those three panels cannot drift.
#   * perspective         -- re-rendered with --no-cut-views perspective, i.e.
#     all 56,548 solvent particles present, full box.
#   * camera              -- NOT recomputed. --camera-json replays the camera
#     recorded by that earlier run verbatim, so the zoom and framing are
#     identical to both the old figure and fig_render.png.
#   * fig_render.png      -- not touched at all (--only solvent). The copy in
#     figures/ is the byte-identical original, sha256 541e295c6f402c3a...
#
# Everything else matches the earlier render: OSPRay, 900x900, 12 samples/pixel,
# ray recursion 400, solvent transparency 0.70, crimson colloids at r = 1,
# solvent at r = 0.5, black cell outline, same panel order, same title.
#
# Renderer choice: OSPRay, not Tachyon. Tachyon in ovito 3.15.5 ignores the
# MAGNITUDE of the per-particle Transparency property (0.50, 0.90 and 0.99 came
# back byte-identical); OSPRay honours it.
#
# Must be submitted, not run on the login node: login-node runs of this render
# were SIGKILLed, and the uncut perspective panel is the heaviest one yet
# (57,048 particles, ~56.5k of them semi-transparent).
set -euo pipefail

PY=/projects/props/Narges/software/postproc-venv/bin/python
export LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:${LD_LIBRARY_PATH:-}

GSD=/projects/props/Narges/agent-benchmark/sessions/20260925-191016_claude-code-claude-opus-5_b0243c/work/outputs/Gelation-DPD-part00.gsd
FRAME=192
TITLE="DPD gelation, phi = 0.10, N = 500 colloids + 56548 solvent"
PREV=outputs/render_solvent_prev.json

echo "=== python:  $PY"
echo "=== gsd:     $GSD"
echo "=== frame:   $FRAME"
echo "=== camera:  replayed from $PREV"
sha256sum figures/render_solvent_front.png figures/render_solvent_right.png \
          figures/render_solvent_top.png figures/fig_render.png

"$PY" scripts/render_ovito_dpd.py \
    --gsd "$GSD" --frame "$FRAME" \
    --only solvent \
    --renderer ospray --size 900 900 --samples-per-pixel 12 \
    --max-ray-recursion 400 --max-scattering-events 400 \
    --cut-mode halfspace --solvent-transparency 0.70 \
    --no-cut-views perspective \
    --reuse-views front,right,top \
    --camera-json "$PREV" \
    --void-fraction 0.89992 --void-target 0.90000 \
    --title "$TITLE" \
    --json-out outputs/render_solvent.json

echo "=== after: the three reused panels and fig_render.png must be unchanged"
sha256sum figures/render_solvent_front.png figures/render_solvent_right.png \
          figures/render_solvent_top.png figures/fig_render.png
echo "=== done"
ls -l figures/
