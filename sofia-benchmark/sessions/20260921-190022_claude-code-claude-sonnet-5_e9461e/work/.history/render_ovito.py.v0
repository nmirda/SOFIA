"""ovito_render for task bd-gel-phi010: render the final gel configuration
from front/right/top/perspective and combine into figures/fig_render.png.

Must run in the postproc-venv with LD_LIBRARY_PATH pointing at its gllibs
folder (see postprocessing_catalog note), e.g.:
  LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:$LD_LIBRARY_PATH \
    /projects/props/Narges/software/postproc-venv/bin/python3 scripts/render_ovito.py
"""
import sys

import numpy as np
from ovito.io import import_file
from ovito.vis import Viewport, TachyonRenderer
from PIL import Image

PATH = "outputs/Gelation-BD.gsd"
SIZE = (500, 500)

pipeline = import_file(PATH, sort_particles=True)
pipeline.add_to_scene()
frame = pipeline.num_frames - 1
data = pipeline.compute(frame)
step = int(data.attributes.get("Timestep", -1))
print("Rendering frame index %d (timestep %d) of %s" % (frame, step, PATH))

renderer = TachyonRenderer()

views = [
    ("front", Viewport.Type.Front),
    ("right", Viewport.Type.Right),
    ("top", Viewport.Type.Top),
    ("perspective", Viewport.Type.Perspective),
]

paths = []
for name, vtype in views:
    vp = Viewport(type=vtype)
    vp.zoom_all()
    out_path = "figures/_render_%s.png" % name
    vp.render_image(size=SIZE, filename=out_path, frame=frame, renderer=renderer)
    paths.append(out_path)

imgs = [Image.open(p) for p in paths]
w, h = imgs[0].size
combined = Image.new("RGB", (2 * w, 2 * h), "white")
combined.paste(imgs[0], (0, 0))
combined.paste(imgs[1], (w, 0))
combined.paste(imgs[2], (0, h))
combined.paste(imgs[3], (w, h))
combined.save("figures/fig_render.png")
print("Wrote figures/fig_render.png from frame %d (timestep %d), views: front,right,top,perspective" % (frame, step))
