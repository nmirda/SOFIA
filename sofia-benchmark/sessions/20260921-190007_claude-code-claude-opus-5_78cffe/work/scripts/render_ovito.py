#!/usr/bin/env python
"""postprocessing_catalog(name="ovito_render" / "figures"): render one frame of
a trajectory from four viewpoints (front, right, top, perspective) and combine
them into the single required file figures/fig_render.png.

Figure-quality pass over the earlier version:
  * particles are coloured with the gel/equilibrium convention colour instead
    of default white, so the montage matches the line plots;
  * bigger tiles, cropped white margins, and tighter panel packing, so the
    four views fill the canvas instead of floating in whitespace;
  * a zoom-out margin, because zoom_all() frames the simulation cell exactly
    and the particles poking out through the periodic faces were being sliced
    off at the tile border;
  * each panel says which axes it shows, and the caption states the frame
    index, the timestep and the box size, as the catalog requires, in lines
    short enough to fit the canvas;
  * everything is drawn through constrained_layout so no text is clipped.

Render the ONE-FRAME file produced by extract_frame.py, not the full
trajectory: OVITO loading the 68 MB / 3001-frame gelation GSD gets the process
OOM-killed on the login node.  --source-frame / --source-nframes carry the
index the frame had in the original trajectory into the caption, so the
picture still says exactly which frame it is.

MUST run under the OVITO venv, with the venv's gllibs on LD_LIBRARY_PATH or
the import fails with 'libOpenGL.so.0: cannot open shared object file':

  export LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:$LD_LIBRARY_PATH
  /projects/props/Narges/software/postproc-venv/bin/python scripts/render_ovito.py ...

Tachyon offscreen renderer, so no display is needed.  Run it on a compute
node: Tachyon gets killed by the login-node resource limits.
"""
import argparse
import json
import os
import textwrap

import numpy as np
from ovito.io import import_file
from ovito.modifiers import ComputePropertyModifier
from ovito.vis import TachyonRenderer, Viewport

# what each orthographic view actually shows, for the panel captions
VIEW_AXES = {
    'front': 'front view  ($x$-$z$ plane, looking along $-y$)',
    'right': 'right view  ($y$-$z$ plane, looking along $-x$)',
    'top': 'top view  ($x$-$y$ plane, looking along $-z$)',
    'perspective': 'perspective view  (all three axes)',
}
CAP_WIDTH = 96   # characters per caption line that fit this canvas at fontsize 10


def crop_white(img, tol=0.997, pad=6):
    """Trim the uniform white border Tachyon leaves around the box."""
    a = img[..., :3] if img.ndim == 3 else img
    mask = a.min(axis=2) < tol if a.ndim == 3 else a < tol
    rows, cols = np.where(mask)
    if rows.size == 0:
        return img
    r0, r1 = max(0, rows.min() - pad), min(img.shape[0], rows.max() + pad + 1)
    c0, c1 = max(0, cols.min() - pad), min(img.shape[1], cols.max() + pad + 1)
    return img[r0:r1, c0:c1]


def wrap_caption(lines, width=CAP_WIDTH):
    """Wrap each caption line so nothing runs off the edge of the canvas."""
    out = []
    for line in lines:
        out.extend(textwrap.wrap(line, width=width) or [''])
    return '\n'.join(out)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--gsd', required=True)
    p.add_argument('--frame', type=int, default=-1, help='-1 = last frame')
    p.add_argument('--source-frame', type=int, default=None,
                   help='frame index in the ORIGINAL trajectory, for the caption')
    p.add_argument('--source-nframes', type=int, default=None,
                   help='frame count of the ORIGINAL trajectory, for the caption')
    p.add_argument('--size', type=int, nargs=2, default=[950, 950])
    p.add_argument('--outdir', default='figures')
    p.add_argument('--prefix', default='render')
    p.add_argument('--combined', default='figures/fig_render.png')
    p.add_argument('--title', default='')
    p.add_argument('--subtitle', default='')
    p.add_argument('--colour', default='#0072B2')
    p.add_argument('--radius', type=float, default=1.0)
    p.add_argument('--margin', type=float, default=1.10,
                   help='zoom-out factor applied after zoom_all, so that '
                        'particles straddling the periodic boundary are not '
                        'cut off at the edge of the tile')
    p.add_argument('--json-out', default='outputs/render.json')
    a = p.parse_args()

    os.makedirs(a.outdir, exist_ok=True)
    pipeline = import_file(a.gsd)
    nframes = pipeline.source.num_frames
    frame = (nframes - 1) if a.frame < 0 else a.frame

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import matplotlib.image as mpimg
    from matplotlib.colors import to_rgb

    r, g, b = to_rgb(a.colour)
    pipeline.modifiers.append(ComputePropertyModifier(
        output_property='Color', expressions=(f'{r}', f'{g}', f'{b}')))
    pipeline.modifiers.append(ComputePropertyModifier(
        output_property='Radius', expressions=(f'{a.radius}',)))

    data = pipeline.compute(frame)
    step = None
    try:
        step = int(data.attributes.get('Timestep'))
    except Exception:
        pass
    npart = data.particles.count
    Lx = float(data.cell[0, 0])

    pipeline.add_to_scene()
    renderer = TachyonRenderer(shadows=False, direct_light_intensity=1.05,
                               ambient_occlusion=True,
                               ambient_occlusion_samples=24)

    views = [('front', Viewport.Type.Front),
             ('right', Viewport.Type.Right),
             ('top', Viewport.Type.Top),
             ('perspective', Viewport.Type.Perspective)]

    paths = []
    for name, vtype in views:
        vp = Viewport(type=vtype)
        if vtype == Viewport.Type.Perspective:
            vp.camera_dir = (-2, 1, -1)
        vp.zoom_all(size=tuple(a.size))
        # zoom_all frames the simulation cell exactly; particles poking out
        # through the periodic faces are then sliced by the tile border
        vp.fov = vp.fov * a.margin
        fn = os.path.join(a.outdir, f'{a.prefix}_{name}.png')
        vp.render_image(size=tuple(a.size), filename=fn, renderer=renderer,
                        frame=frame, background=(1, 1, 1))
        paths.append(fn)
        print(f'rendered {name} -> {fn}', flush=True)

    fig, axes = plt.subplots(2, 2, figsize=(8.6, 9.8), constrained_layout=True,
                             dpi=170)
    for ax, (name, _), fn in zip(axes.ravel(), views, paths):
        ax.imshow(crop_white(mpimg.imread(fn)), interpolation='antialiased')
        ax.set_title(VIEW_AXES[name], fontsize=10.5)
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)

    f_show = a.source_frame if a.source_frame is not None else frame
    n_show = a.source_nframes if a.source_nframes is not None else nframes
    lines = [
        a.title or os.path.basename(a.gsd),
        (f'final configuration: frame index {f_show} of {n_show} '
         f'(frames 0-{n_show - 1}), timestep {step:,}'),
        (f'N = {npart} particles of radius R = {a.radius:g}, cubic periodic '
         f'box L = {Lx:.2f} R = {Lx / (2 * a.radius):.1f} particle diameters'),
        'particles are drawn unwrapped, so some cross the drawn box faces',
    ]
    if a.subtitle:
        lines.append(a.subtitle)
    fig.suptitle(wrap_caption(lines), fontsize=10)

    os.makedirs(os.path.dirname(a.combined) or '.', exist_ok=True)
    fig.savefig(a.combined)
    plt.close(fig)
    print(f'combined -> {a.combined}', flush=True)

    info = {'image_paths': paths + [a.combined],
            'frame_rendered': f_show,
            'n_frames': n_show,
            'timestep_rendered': step,
            'view_list': [v[0] for v in views],
            'gsd': a.gsd,
            'N': npart,
            'box_L': Lx,
            'margin': a.margin,
            'size': a.size}
    os.makedirs(os.path.dirname(a.json_out) or '.', exist_ok=True)
    with open(a.json_out, 'w') as f:
        json.dump(info, f, indent=2)
    print(json.dumps(info, indent=2))


if __name__ == '__main__':
    main()
