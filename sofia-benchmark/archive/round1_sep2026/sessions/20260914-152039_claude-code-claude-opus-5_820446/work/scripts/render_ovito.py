#!/usr/bin/env python3
"""fig_render.png - four views of the final configuration, in one image."""
import argparse, json
import numpy as np
from ovito.io import import_file
from ovito.vis import Viewport, TachyonRenderer
from ovito.modifiers import ComputePropertyModifier
from PIL import Image, ImageDraw

p = argparse.ArgumentParser()
p.add_argument("--input_gsd", required=True)
p.add_argument("--R", type=float, default=1.0)
p.add_argument("--out", default="fig_render.png")
p.add_argument("--size", type=int, default=560)
a = p.parse_args()

pipe = import_file(a.input_gsd)
nframes = pipe.source.num_frames
pipe.modifiers.append(ComputePropertyModifier(output_property="Radius",
                                              expressions=[str(a.R)]))
pipe.add_to_scene()
data = pipe.compute(nframes - 1)
data.cell.vis.enabled = True
data.cell.vis.line_width = 0.12

views = [("front", Viewport.Type.Front), ("right", Viewport.Type.Right),
         ("top", Viewport.Type.Top), ("perspective", Viewport.Type.Perspective)]
tiles = []
for name, vt in views:
    vp = Viewport(type=vt)
    if vt == Viewport.Type.Perspective:
        vp.camera_dir = (-2, 1, -1)
    vp.zoom_all(size=(a.size, a.size))
    f = f"_view_{name}.png"
    vp.render_image(size=(a.size, a.size), filename=f, alpha=False,
                    renderer=TachyonRenderer(), frame=nframes - 1)
    tiles.append((name, f))

w = a.size * 2
sheet = Image.new("RGB", (w, w), (252, 252, 251))
draw = ImageDraw.Draw(sheet)
for i, (name, f) in enumerate(tiles):
    x, y = (i % 2) * a.size, (i // 2) * a.size
    sheet.paste(Image.open(f), (x, y))
    draw.text((x + 12, y + 10), name, fill=(11, 11, 11))
draw.text((12, w - 18),
          f"final frame {nframes - 1} of {nframes}   radius R={a.R}   box drawn to scale",
          fill=(82, 81, 78))
sheet.save(a.out)
print(json.dumps({"figure": a.out, "views": [n for n, _ in tiles],
                  "frame_rendered": nframes - 1, "n_frames": nframes}, indent=1))
