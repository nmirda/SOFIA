"""ovito_render for task bd-gel-phi010: render the final gel configuration
from front/right/top/perspective and combine into figures/fig_render.png,
with each panel labelled and a caption stating the frame/timestep rendered.

Must run in the postproc-venv with LD_LIBRARY_PATH pointing at its gllibs
folder (see postprocessing_catalog note), e.g.:
  LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:$LD_LIBRARY_PATH \
    /projects/props/Narges/software/postproc-venv/bin/python3 scripts/render_ovito.py
"""
import numpy as np
from ovito.io import import_file
from ovito.vis import Viewport, TachyonRenderer
from PIL import Image, ImageDraw, ImageFont

PATH = "outputs/Gelation-BD.gsd"
SIZE = (600, 600)
LABEL_H = 34
CAPTION_H = 40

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

try:
    font = ImageFont.truetype("DejaVuSans.ttf", 20)
    font_cap = ImageFont.truetype("DejaVuSans.ttf", 18)
except OSError:
    font = ImageFont.load_default()
    font_cap = font

panels = []
for name, vtype in views:
    vp = Viewport(type=vtype)
    vp.zoom_all()
    out_path = "figures/_render_%s.png" % name
    vp.render_image(size=SIZE, filename=out_path, frame=frame, renderer=renderer)
    img = Image.open(out_path).convert("RGB")

    # panel with a labelled header strip above the render
    panel = Image.new("RGB", (SIZE[0], SIZE[1] + LABEL_H), "white")
    panel.paste(img, (0, LABEL_H))
    draw = ImageDraw.Draw(panel)
    bbox = draw.textbbox((0, 0), name, font=font)
    tw = bbox[2] - bbox[0]
    draw.text(((SIZE[0] - tw) // 2, 6), name, fill="black", font=font)
    panels.append(panel)

w, h = panels[0].size
combined = Image.new("RGB", (2 * w, 2 * h + CAPTION_H), "white")
combined.paste(panels[0], (0, 0))
combined.paste(panels[1], (w, 0))
combined.paste(panels[2], (0, h))
combined.paste(panels[3], (w, h))

draw = ImageDraw.Draw(combined)
caption = ("fig_render: final gel configuration, %d particles -- frame index %d, timestep %d (of %s)"
           % (data.particles.count, frame, step, PATH))
bbox = draw.textbbox((0, 0), caption, font=font_cap)
cw = bbox[2] - bbox[0]
draw.text(((2 * w - cw) // 2, 2 * h + (CAPTION_H - (bbox[3] - bbox[1])) // 2), caption,
          fill="black", font=font_cap)

combined.save("figures/fig_render.png")
print("Wrote figures/fig_render.png from frame %d (timestep %d), views: front,right,top,perspective" % (frame, step))
