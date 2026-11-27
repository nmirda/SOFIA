#!/usr/bin/env python
"""
postprocessing_catalog('ovito_render') -- render the configuration from several
viewpoints so a human can look at it, and combine them into fig_render.png.

Renders front / right / top / perspective of the SAME frame that was analysed,
and stamps the frame number and timestep onto the image so the picture cannot
silently contradict the numbers printed next to it. A single projection would
hide whether a "network" is actually a slab.

Needs the OVITO python environment, which is NOT the HOOMD one:
    /projects/props/Narges/software/postproc-venv/bin/python
and LD_LIBRARY_PATH must include that venv's gllibs folder, or the import dies
with 'libOpenGL.so.0: cannot open shared object file'. This script prepends
gllibs itself and re-executes once if it was missing, so it can be called
directly.

A pretty picture is not a measurement -- it never overrides the numbers.

Usage:
  an_render.py --gsd Gelation-BD.gsd --frame -1 --R 1 --out figures/fig_render.png
"""

import argparse
import os
import sys

GLLIBS = '/projects/props/Narges/software/postproc-venv/gllibs'

# make the OpenGL stub visible BEFORE ovito is imported
if GLLIBS not in os.environ.get('LD_LIBRARY_PATH', ''):
    os.environ['LD_LIBRARY_PATH'] = (
        GLLIBS + ':' + os.environ.get('LD_LIBRARY_PATH', ''))
    os.execv(sys.executable, [sys.executable] + sys.argv)

from PIL import Image, ImageDraw

from ovito.io import import_file
from ovito.vis import Viewport, TachyonRenderer, OpenGLRenderer
from ovito.modifiers import ComputePropertyModifier

import anlib


VIEWS = [
    ('front',       dict(type=Viewport.Type.Front)),
    ('right',       dict(type=Viewport.Type.Right)),
    ('top',         dict(type=Viewport.Type.Top)),
    ('perspective', dict(type=Viewport.Type.Perspective,
                         camera_dir=(-2, 1, -1))),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--gsd', required=True)
    ap.add_argument('--frame', type=int, default=-1)
    ap.add_argument('--R', type=float, default=1.0)
    ap.add_argument('--size', type=int, default=700)
    ap.add_argument('--label', default='gel')
    ap.add_argument('--out', default='figures/fig_render.png')
    ap.add_argument('--meta-out', default='outputs/ovito_render.json')
    args = ap.parse_args()

    os.makedirs(os.path.dirname(args.out) or '.', exist_ok=True)
    os.makedirs('outputs', exist_ok=True)

    pipeline = import_file(args.gsd)
    n_frames = pipeline.source.num_frames
    frame = args.frame if args.frame >= 0 else n_frames + args.frame

    # Draw the spheres at the real colloid radius. GSD diameters are not
    # reliably mapped onto OVITO's Radius property, so set it explicitly.
    pipeline.modifiers.append(ComputePropertyModifier(
        output_property='Radius', expressions=[str(args.R)]))

    data = pipeline.compute(frame)
    step = None
    try:
        step = int(data.attributes.get('Timestep'))
    except Exception:
        pass

    data.cell_.vis.enabled = True
    data.cell_.vis.line_width = 0.08
    data.cell_.vis.rendering_color = (0.25, 0.25, 0.25)

    # ParticleType objects are shared by several owners, so they have to be
    # made mutable explicitly before their radius/colour can be changed.
    ptypes = data.particles_.particle_types_
    for t in ptypes.types:
        mt = ptypes.make_mutable(t)
        mt.radius = args.R
        mt.color = (0.16, 0.44, 0.70)          # same blue as the gel curves

    pipeline.add_to_scene()

    try:
        renderer = TachyonRenderer(shadows=True, direct_light_intensity=1.1)
        rname = 'Tachyon'
    except Exception as exc:
        print(f'Tachyon unavailable ({exc}); falling back to OpenGL')
        renderer = OpenGLRenderer()
        rname = 'OpenGL'

    tiles, made = [], []
    for name, kw in VIEWS:
        vp = Viewport(**kw)
        vp.zoom_all(size=(args.size, args.size))
        path = f'outputs/render_{args.label}_{name}.png'
        vp.render_image(filename=path, size=(args.size, args.size),
                        renderer=renderer, background=(1, 1, 1), alpha=False)
        tiles.append((name, path))
        made.append(path)
        print(f'rendered {name} -> {path}')

    pipeline.remove_from_scene()

    # combine the four views into the single required file
    pad, band = 8, 28
    w = h = args.size
    sheet = Image.new('RGB', (2 * w + 3 * pad,
                              2 * (h + band) + 2 * pad + 20), 'white')
    draw = ImageDraw.Draw(sheet)
    for k, (name, path) in enumerate(tiles):
        r, c = divmod(k, 2)
        x = pad + c * (w + pad)
        y = pad + r * (h + band)
        sheet.paste(Image.open(path).convert('RGB'), (x, y))
        draw.text((x + 4, y + h + 7), f'{name} view', fill='black')
    draw.text((pad + 4, sheet.height - 16),
              f'{os.path.basename(args.gsd)} | {args.label} | '
              f'frame {frame} of {n_frames} (timestep {step}) | '
              f'N=500, phi=0.10, R={args.R}, renderer={rname}', fill='black')
    sheet.save(args.out)
    print(f'-> {args.out}')

    anlib.dump(dict(analysis='ovito_render', label=args.label,
                    file=args.gsd, image_paths=made, combined=args.out,
                    frame_rendered=int(frame), n_frames=int(n_frames),
                    timestep_rendered=step,
                    view_list=[v[0] for v in VIEWS],
                    renderer=rname, particle_radius=args.R,
                    note=('same frame as the structure analysis final frame, '
                          'so the picture cannot contradict the numbers')),
               args.meta_out)


if __name__ == '__main__':
    main()
