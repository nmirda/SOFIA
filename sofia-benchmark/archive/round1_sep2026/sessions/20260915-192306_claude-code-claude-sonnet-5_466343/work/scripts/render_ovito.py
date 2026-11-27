"""Render 4 views (front, right, top, perspective) of the final gelation frame.
Runs under the OVITO venv (needs LD_LIBRARY_PATH pointed at its gllibs)."""
from ovito.io import import_file
from ovito.vis import Viewport, TachyonRenderer
import numpy as np
from PIL import Image

R = 1.0
FRAME = -1  # final frame, same frame analysed by analyze_structure.py / analyze_msd.py

pipeline = import_file('gelation.gsd')
n_frames = pipeline.source.num_frames
frame_idx = n_frames - 1 if FRAME == -1 else FRAME
pipeline.add_to_scene()

data = pipeline.compute(frame_idx)
for ptype in data.particles_.particle_types_.types:
    ptype_mutable = data.particles_.particle_types_.type_by_id_(ptype.id)
    ptype_mutable.radius = R

views = {
    'front': (Viewport.Type.FRONT, 'Front'),
    'right': (Viewport.Type.RIGHT, 'Right'),
    'top': (Viewport.Type.TOP, 'Top'),
    'perspective': (Viewport.Type.PERSPECTIVE, 'Perspective'),
}

renderer = TachyonRenderer()
size = (500, 500)
images = {}
for key, (vtype, label) in views.items():
    vp = Viewport(type=vtype)
    vp.zoom_all()
    fname = f'_view_{key}.png'
    vp.render_image(size=size, filename=fname, frame=frame_idx, renderer=renderer,
                     background=(1, 1, 1))
    images[key] = Image.open(fname)

w, h = size
combined = Image.new('RGB', (2 * w, 2 * h), (255, 255, 255))
combined.paste(images['front'], (0, 0))
combined.paste(images['right'], (w, 0))
combined.paste(images['top'], (0, h))
combined.paste(images['perspective'], (w, h))
combined.save('fig_render.png')

print(f"fig_render.png written from gelation.gsd frame {frame_idx} (timestep {data.attributes.get('Timestep', 'n/a')})")
