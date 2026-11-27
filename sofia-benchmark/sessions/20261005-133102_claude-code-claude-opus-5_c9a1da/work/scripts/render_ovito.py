#!/usr/bin/env python
"""postprocessing_catalog(name="ovito_render"): render one frame of a
colloid+solvent trajectory from four viewpoints (front, right, top,
perspective) and combine them into one figure.

Two modes, driven by --solvent:

  --solvent hide   colloids only  -> the required figures/fig_render.png
  --solvent show   colloids + solvent, solvent drawn as small, highly
                   transparent markers so the colloid network stays visible
                   -> figures/fig_render_with_solvent.png

The camera is derived from the simulation cell, NOT from zoom_all(), so the
two renders share an identical camera, zoom and framing even though one of
them has 100x fewer particles in the scene.  Colloid colour is fixed in
COLLOID_COLOR and is the same in both.  Colloid radii come from the stored
per-particle diameters (OVITO's GSD reader maps diameter -> Radius); only the
solvent markers are deliberately shrunk, and only in 'show' mode.

MUST run under the OVITO venv, which is separate from the HOOMD environment,
and needs the venv's gllibs on LD_LIBRARY_PATH or the import fails with
'libOpenGL.so.0: cannot open shared object file':

  export LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:$LD_LIBRARY_PATH
  /projects/props/Narges/software/postproc-venv/bin/python scripts/render_ovito.py ...

Run it in a submitted job, not on the login node: a login-node run of the
57k-particle frame was Killed (exit 137) before writing anything.
"""
import argparse
import json
import math
import os
import textwrap

import numpy as np
from ovito.io import import_file
from ovito.vis import TachyonRenderer, Viewport

# --- fixed appearance conventions: identical across both renders and runs ---
COLLOID_COLOR = (0.87, 0.35, 0.12)    # warm orange
SOLVENT_COLOR = (0.55, 0.68, 0.86)    # pale blue
SOLVENT_RADIUS = 0.10                 # marker, not the real 0.5, so we can see in
SOLVENT_TRANSPARENCY = 0.93
CELL_COLOR = (0.0, 0.0, 0.0)
ORTHO_MARGIN = 1.06                   # ortho half-height = margin * L/2
PERSP_FOV_DEG = 35.0
# camera distance = PERSP_FIT * half_diagonal / tan(fov/2).  LARGER pulls the
# camera BACK: 1.0 frames the cell's circumscribed sphere, which leaves a
# comfortable margin round the cube itself.  0.82 and 0.70 both clipped corners.
PERSP_FIT = 1.00
PERSP_DIR = (-0.62, -0.50, -0.34)     # looking down onto a corner
PANEL_LABELS = ['(a)', '(b)', '(c)', '(d)']


def build_pipeline(gsd, solvent_mode, colloid_type, solvent_type):
    pipeline = import_file(gsd)

    def style(frame, data):
        types = np.asarray(data.particles['Particle Type'])
        n = types.shape[0]
        is_solvent = types == solvent_type

        # real radii from the stored diameters
        if 'Radius' in data.particles:
            radii = np.asarray(data.particles['Radius'], dtype=float).copy()
        else:
            radii = np.full(n, 0.5)

        colors = np.empty((n, 3))
        colors[:] = COLLOID_COLOR
        colors[is_solvent] = SOLVENT_COLOR

        transp = np.zeros(n)
        if solvent_mode == 'show':
            radii[is_solvent] = SOLVENT_RADIUS
            transp[is_solvent] = SOLVENT_TRANSPARENCY

        data.particles_.create_property('Radius', data=radii)
        data.particles_.create_property('Color', data=colors)
        data.particles_.create_property('Transparency', data=transp)

        data.cell_.vis.enabled = True
        data.cell_.vis.line_width = 0.10
        data.cell_.vis.rendering_color = CELL_COLOR

    pipeline.modifiers.append(style)

    if solvent_mode == 'hide':
        from ovito.modifiers import DeleteSelectedModifier, SelectTypeModifier
        pipeline.modifiers.append(
            SelectTypeModifier(property='Particle Type', types={solvent_type}))
        pipeline.modifiers.append(DeleteSelectedModifier())

    return pipeline


def make_viewports(cell_matrix, persp_fit=PERSP_FIT):
    """Cameras fixed by the simulation cell so both renders match exactly."""
    lengths = np.linalg.norm(cell_matrix[:, :3], axis=0)
    origin = cell_matrix[:, 3]
    center = origin + 0.5 * cell_matrix[:, :3].sum(axis=1)
    half_max = 0.5 * float(lengths.max())
    half_diag = 0.5 * float(np.linalg.norm(lengths))

    ortho_fov = ORTHO_MARGIN * half_max

    fov = math.radians(PERSP_FOV_DEG)
    dist = persp_fit * half_diag / math.tan(0.5 * fov)
    d = np.array(PERSP_DIR, dtype=float)
    d /= np.linalg.norm(d)
    persp_pos = center - d * dist

    vps = []
    for name, vtype in [('front', Viewport.Type.Front),
                        ('right', Viewport.Type.Right),
                        ('top', Viewport.Type.Top)]:
        vp = Viewport(type=vtype)
        vp.camera_pos = tuple(center)
        vp.fov = ortho_fov
        vps.append((name, vp))

    vp = Viewport(type=Viewport.Type.Perspective)
    vp.camera_dir = tuple(d)
    vp.camera_pos = tuple(persp_pos)
    vp.fov = fov
    vps.append(('perspective', vp))
    return vps, dict(center=center.tolist(), ortho_fov=ortho_fov,
                     persp_fov_deg=PERSP_FOV_DEG, persp_fit=persp_fit,
                     persp_dist=dist,
                     persp_pos=persp_pos.tolist(), persp_dir=d.tolist())


def combine(paths, views, out, head, sub, caption):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.image as mpimg
    import matplotlib.pyplot as plt

    cap = textwrap.fill(caption, 104) if caption else ''
    cap_lines = cap.count('\n') + 1 if cap else 0

    fig = plt.figure(figsize=(9.6, 10.9))
    # panel labels go INSIDE the panels: an axes title sits on the image above it
    gs = fig.add_gridspec(2, 2, wspace=0.02, hspace=0.02,
                          left=0.015, right=0.985,
                          top=0.925, bottom=0.018 + 0.021 * cap_lines)
    for i, ((name, _), fn) in enumerate(zip(views, paths)):
        ax = fig.add_subplot(gs[i // 2, i % 2])
        ax.imshow(mpimg.imread(fn))
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
        ax.text(0.015, 0.985, f'{PANEL_LABELS[i]} {name}',
                transform=ax.transAxes, ha='left', va='top', fontsize=12.5,
                bbox=dict(facecolor='white', alpha=0.8, edgecolor='none',
                          boxstyle='square,pad=0.25'))

    fig.suptitle(f'{head}\n{sub}', fontsize=14, y=0.985)
    if cap:
        fig.text(0.5, 0.012, cap, ha='center', va='bottom', fontsize=9.5)
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    fig.savefig(out, dpi=120)
    plt.close(fig)
    print(f'combined -> {out}', flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--gsd', required=True)
    p.add_argument('--frame', type=int, default=-1, help='-1 = last frame')
    p.add_argument('--solvent', choices=['hide', 'show'], default='hide')
    p.add_argument('--colloid-type', type=int, default=1,
                   help='OVITO numeric type id of the colloids (check it: the '
                        'GSD reader kept the 0-based GSD ids for this file)')
    p.add_argument('--solvent-type', type=int, default=0)
    p.add_argument('--size', type=int, nargs=2, default=[900, 900])
    p.add_argument('--persp-fit', type=float, default=PERSP_FIT)
    p.add_argument('--outdir', default='figures/tiles')
    p.add_argument('--prefix', default='render')
    p.add_argument('--combined', default='figures/fig_render.png')
    p.add_argument('--title', default='')
    p.add_argument('--caption', default='')
    p.add_argument('--json-out', default='outputs/render.json')
    p.add_argument('--no-ao', action='store_true')
    p.add_argument('--reuse-tiles', action='store_true',
                   help='skip rendering, just re-assemble existing tiles')
    a = p.parse_args()

    os.makedirs(a.outdir, exist_ok=True)
    pipeline = build_pipeline(a.gsd, a.solvent, a.colloid_type, a.solvent_type)
    nframes = pipeline.source.num_frames
    frame = (nframes - 1) if a.frame < 0 else a.frame

    data = pipeline.compute(frame)
    n_shown = data.particles.count
    try:
        step = int(data.attributes.get('Timestep'))
    except Exception:
        step = None
    cell_matrix = np.asarray(data.cell[...])

    views, cam = make_viewports(cell_matrix, a.persp_fit)
    paths = [os.path.join(a.outdir, f'{a.prefix}_{name}.png')
             for name, _ in views]

    if not a.reuse_tiles:
        pipeline.add_to_scene()
        renderer = TachyonRenderer(shadows=False, direct_light_intensity=1.1,
                                   ambient_occlusion=not a.no_ao)
        for (name, vp), fn in zip(views, paths):
            vp.render_image(size=tuple(a.size), filename=fn, renderer=renderer,
                            frame=frame, background=(1, 1, 1))
            print(f'rendered {name} -> {fn}', flush=True)

    sub = f'frame index {frame} of {nframes} (last)' if frame == nframes - 1 \
        else f'frame index {frame} of {nframes}'
    if step is not None:
        sub += f'   |   timestep {step:,}'
    combine(paths, views, a.combined,
            a.title or os.path.basename(a.gsd), sub, a.caption)

    info = {'image_paths': paths + [a.combined],
            'frame_rendered': frame,
            'n_frames': nframes,
            'timestep_rendered': step,
            'view_list': [v[0] for v in views],
            'particles_rendered': int(n_shown),
            'solvent': a.solvent,
            'camera': cam,
            'colloid_color': COLLOID_COLOR,
            'solvent_render': {'radius': SOLVENT_RADIUS,
                               'transparency': SOLVENT_TRANSPARENCY,
                               'color': SOLVENT_COLOR},
            'gsd': os.path.abspath(a.gsd),
            'size': a.size}
    os.makedirs(os.path.dirname(a.json_out) or '.', exist_ok=True)
    with open(a.json_out, 'w') as f:
        json.dump(info, f, indent=2)
    print(json.dumps(info, indent=2))


if __name__ == '__main__':
    main()
