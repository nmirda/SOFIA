#!/usr/bin/env python3
"""Catalog analysis: ovito_render. Look at the configuration from four sides.

Renders front / right / top / perspective views of ONE frame and tiles them
into the single required file fig_render.png, with the frame number and
timestep written on the image so the picture cannot silently disagree with the
numbers reported beside it.

Runs in the OVITO venv, NOT the HOOMD one:
  LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:$LD_LIBRARY_PATH \
  /projects/props/Narges/software/postproc-venv/bin/python render_ovito.py ...
Without the gllibs entry the import dies on libOpenGL.so.0.

Submit this through submit_job, not run_shell: a four-view Tachyon render is
killed partway through by the login node's resource limits (rc=137).
Ambient occlusion is off by default for the same reason; --ambient_occlusion
turns it back on if you have the headroom.

stdout is ONE json object and nothing else, so it can be redirected straight to
a .json file; per-view progress goes to stderr.
"""
import argparse, json, os, sys
import numpy as np
from ovito.io import import_file
from ovito.vis import Viewport, TachyonRenderer
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

p = argparse.ArgumentParser()
p.add_argument("--input_gsd", required=True)
p.add_argument("--frame", type=int, default=-1)
p.add_argument("--R", type=float, default=1.0)
p.add_argument("--size", type=int, default=650)
p.add_argument("--out", default="fig_render.png")
p.add_argument("--tmpdir", default="render_tmp")
p.add_argument("--ambient_occlusion", action="store_true")
p.add_argument("--label", default="")
a = p.parse_args()

os.makedirs(a.tmpdir, exist_ok=True)

pipeline = import_file(a.input_gsd)
n_frames = pipeline.source.num_frames
frame = a.frame if a.frame >= 0 else n_frames + a.frame
data = pipeline.compute(frame)
timestep = int(data.attributes.get("Timestep", -1))
cell = np.asarray(data.cell[:, :3])
L = float(max(abs(cell[i, i]) for i in range(3)))

pipeline.add_to_scene()
pipeline.source.data.particles.vis.radius = a.R
pipeline.source.data.cell.vis.line_width = 0.08
pipeline.source.data.cell.vis.rendering_color = (0.25, 0.25, 0.25)

renderer = TachyonRenderer(shadows=False, direct_light_intensity=1.1,
                           ambient_occlusion=a.ambient_occlusion)

views = [
    ("front", dict(type=Viewport.Type.Front)),
    ("right", dict(type=Viewport.Type.Right)),
    ("top", dict(type=Viewport.Type.Top)),
    ("perspective", dict(type=Viewport.Type.Perspective,
                         camera_dir=(-0.6, -0.8, -0.45))),
]

paths = []
for name, kw in views:
    fp = os.path.join(a.tmpdir, f"view_{name}.png")
    vp = Viewport(**kw)
    if name == "perspective":
        vp.fov = np.deg2rad(38.0)
    vp.zoom_all(size=(a.size, a.size))
    vp.render_image(size=(a.size, a.size), filename=fp, renderer=renderer,
                    background=(1.0, 1.0, 1.0), alpha=False)
    paths.append((name, fp))
    print(f"rendered {name} -> {fp}", file=sys.stderr, flush=True)

pipeline.remove_from_scene()

fig, axes = plt.subplots(2, 2, figsize=(9.2, 9.8))
for ax, (name, fp) in zip(axes.ravel(), paths):
    ax.imshow(mpimg.imread(fp))
    ax.set_title(name, fontsize=12)
    ax.axis("off")
title = a.label or os.path.basename(a.input_gsd)
fig.suptitle(f"{title} - final configuration\n"
             f"frame {frame} of {n_frames} (timestep {timestep}), "
             f"R = {a.R}, box L = {L:.2f} ({L/(2*a.R):.1f} diameters)",
             fontsize=12)
fig.tight_layout(rect=[0, 0, 1, 0.94])
fig.savefig(a.out, dpi=140)

print(json.dumps({
    "image_paths": [fp for _, fp in paths],
    "combined": a.out,
    "frame_rendered": int(frame),
    "timestep_rendered": timestep,
    "n_frames": int(n_frames),
    "view_list": [n for n, _ in paths],
    "particle_radius": a.R,
    "box_L": round(L, 4),
    "ambient_occlusion": bool(a.ambient_occlusion),
}, indent=1))
