#!/usr/bin/env python
"""postprocessing_catalog(name="ovito_render"): render one frame from four
viewpoints (front, right, top, perspective) and combine them into the single
required file figures/fig_render.png.

MUST run under the OVITO venv, which is separate from the HOOMD environment,
and needs the venv's gllibs on LD_LIBRARY_PATH or the import fails with
'libOpenGL.so.0: cannot open shared object file':

  export LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:$LD_LIBRARY_PATH
  /projects/props/Narges/software/postproc-venv/bin/python scripts/render_ovito.py ...

Rendering is done with the Tachyon offscreen renderer so no display is needed.
The frame index rendered is printed and written into the JSON so the picture
can never contradict the numbers quoted beside it.
"""
import argparse
import json
import os

from ovito.io import import_file
from ovito.vis import TachyonRenderer, Viewport


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--gsd', required=True)
    p.add_argument('--frame', type=int, default=-1, help='-1 = last frame')
    p.add_argument('--size', type=int, nargs=2, default=[700, 700])
    p.add_argument('--outdir', default='figures')
    p.add_argument('--prefix', default='render')
    p.add_argument('--combined', default='figures/fig_render.png')
    p.add_argument('--title', default='')
    p.add_argument('--json-out', default='outputs/render.json')
    a = p.parse_args()

    os.makedirs(a.outdir, exist_ok=True)
    pipeline = import_file(a.gsd)
    nframes = pipeline.source.num_frames
    frame = (nframes - 1) if a.frame < 0 else a.frame
    data = pipeline.compute(frame)
    step = None
    try:
        step = int(data.attributes.get('Timestep'))
    except Exception:
        pass

    pipeline.add_to_scene()
    renderer = TachyonRenderer(shadows=False, direct_light_intensity=1.1,
                               ambient_occlusion=True)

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
        fn = os.path.join(a.outdir, f'{a.prefix}_{name}.png')
        vp.render_image(size=tuple(a.size), filename=fn, renderer=renderer,
                        frame=frame, background=(1, 1, 1))
        paths.append(fn)
        print(f'rendered {name} -> {fn}')

    # combine into the one required file
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import matplotlib.image as mpimg

    fig, axes = plt.subplots(2, 2, figsize=(10, 10.6))
    for ax, (name, _), fn in zip(axes.ravel(), views, paths):
        ax.imshow(mpimg.imread(fn))
        ax.set_title(name, fontsize=13)
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
    ttl = a.title or os.path.basename(a.gsd)
    fig.suptitle(f'{ttl}\nframe index {frame} of {nframes}'
                 + (f', timestep {step}' if step is not None else ''),
                 fontsize=14)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    os.makedirs(os.path.dirname(a.combined) or '.', exist_ok=True)
    fig.savefig(a.combined, dpi=110)
    print(f'combined -> {a.combined}')

    info = {'image_paths': paths + [a.combined],
            'frame_rendered': frame,
            'n_frames': nframes,
            'timestep_rendered': step,
            'view_list': [v[0] for v in views],
            'gsd': a.gsd,
            'size': a.size}
    os.makedirs(os.path.dirname(a.json_out) or '.', exist_ok=True)
    with open(a.json_out, 'w') as f:
        json.dump(info, f, indent=2)
    print(json.dumps(info, indent=2))


if __name__ == '__main__':
    main()
