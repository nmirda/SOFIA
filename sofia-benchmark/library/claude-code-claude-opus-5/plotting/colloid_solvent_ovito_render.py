#!/usr/bin/env python
"""postprocessing_catalog(name="ovito_render") for an explicit-solvent DPD run.

Renders ONE frame of a colloid+solvent .gsd from four viewpoints (front, right,
top, perspective) and combines each set of four into a single figure:

  fig_render.png               colloids only, solvent deleted   <- the required figure
  fig_render_with_solvent.png  colloids + solvent, with a cut-away and a
                               semi-transparent solvent, as a genuine attempt to
                               keep the network visible through the solvent

Both figures use the SAME camera, the SAME zoom and the SAME colloid colour, so
they can be laid side by side. The camera is computed once by zoom_all() on the
FULL system (solvent included) and then re-applied verbatim to every render, so
deleting the solvent cannot silently re-zoom the picture.

Particle radii are the real ones: the OVITO GSD reader maps the stored diameters
onto a per-particle Radius property, so nothing here sets a marker size.

--combine-only rebuilds the two combined figures from panel PNGs that were
already rendered, reading the metadata back out of the JSON. Use it to fix
layout or caption wording without paying for the renders again.

Three things that are easy to get wrong, all of which look like "the renderer is
broken" rather than like a mistake:

  * TachyonRenderer IGNORES THE MAGNITUDE of the per-particle Transparency
    property (ovito 3.15.5). Measured here: renders at transparency 0.50, 0.90
    and 0.99 are byte-identical to each other and differ only from 0.0. It is an
    opaque/not-opaque flag. Use --renderer ospray if you need to tune how
    strongly the solvent veils the network. OSPRay is 5-15x slower.
  * Ray recursion limits terminate rays inside a dense solvent before they reach
    a colloid, which comes back as a nearly blank white panel. At solvent number
    density rho ~ 3 a line of sight crosses ~60 solvent spheres, i.e. ~120
    surfaces. Tachyon defaults to 50 and OSPRay to 10; both are raised here.
  * zoom_all() fits the cell, not the particle surfaces, so particles straddling
    the periodic boundary are clipped at the image edge. --margin pads the fov.

MUST run under the OVITO venv, which is separate from the HOOMD environment, and
needs the venv's gllibs on LD_LIBRARY_PATH or the import fails with
'libOpenGL.so.0: cannot open shared object file':

  export LD_LIBRARY_PATH=/projects/props/Narges/software/postproc-venv/gllibs:$LD_LIBRARY_PATH
  /projects/props/Narges/software/postproc-venv/bin/python scripts/render_ovito_dpd.py --gsd ...

Rendering is offscreen, so no display is needed.
"""
import argparse
import json
import os
import textwrap
import time

# ---------------------------------------------------------------- conventions
# Fixed colours: keep these identical across runs and across agents so the
# images can be compared side by side.
COLLOID_RGB = (0.855, 0.196, 0.157)   # crimson   -- colloids, both figures
SOLVENT_RGB = (0.478, 0.612, 0.788)   # pale blue -- solvent, second figure only

VIEW_NAMES = ['front', 'right', 'top', 'perspective']
PERSPECTIVE_DIR = (-2.0, 1.0, -1.0)


# ----------------------------------------------------------------- captions
def stamp_of(info):
    return (f"final frame, index {info['frame_rendered']} of "
            f"{info['n_frames']} frames, timestep {info['timestep_rendered']:,}")


def caption_colloids(info):
    return (f"All {info['n_colloid']} colloids at their real radius "
            f"r = {info['colloid_radius']:g}, taken from the stored diameters; the "
            f"{info['n_solvent']:,} solvent particles are hidden, as the convention "
            f"for explicit-solvent runs requires.\n"
            f"Cubic periodic cell L = {info['box_L']:.2f} outlined in black. Same "
            f"camera, zoom and colloid colour as fig_render_with_solvent.png.")


def caption_solvent(info):
    shown = list(info['n_drawn_per_view'].values())
    lo = min(shown) - info['n_colloid']
    hi = max(shown) - info['n_colloid']
    shown_txt = f'{lo:,}' if lo == hi else f'{lo:,}–{hi:,}'
    cut = {'halfspace': 'Cut-away: in each panel the solvent filling the half of '
                        'the cell nearest the camera is removed, so the near half '
                        'of the network is seen against the solvent filling the '
                        'far half.',
           'octant': 'Cut-away: one corner octant of the solvent is removed.',
           'none': 'No cut-away.'}[info['cut_mode']]
    return (f"All {info['n_colloid']} colloids opaque at r = {info['colloid_radius']:g} "
            f"in the same crimson as fig_render.png, plus {shown_txt} of the "
            f"{info['n_solvent']:,} solvent particles at their real "
            f"r = {info['solvent_radius']:g}, semi-transparent. {cut}\n"
            f"Cubic periodic cell L = {info['box_L']:.2f} outlined in black; same "
            f"camera and zoom as fig_render.png. At solvent number density ~3 the "
            f"solvent still hides every colloid behind the cut plane — which is "
            f"why fig_render.png, where all {info['n_colloid']} are visible, is the "
            f"figure to read the network from.")


def combine(paths, view_names, out, suptitle, caption, panel=5.0, wrap=118):
    """2x2 contact sheet of already-rendered panels, with a wrapped caption."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.image as mpimg
    import matplotlib.pyplot as plt

    cap = '\n'.join(line for para in caption.split('\n')
                    for line in (textwrap.wrap(para, wrap) or ['']))
    ncap = cap.count('\n') + 1
    # Headroom for the two-line suptitle, and footroom that grows with the
    # caption, so neither can ever land on top of a panel.
    head_in, foot_in = 1.05, 0.30 + 0.20 * ncap
    fig_h = 2 * panel + head_in + foot_in
    fig, axes = plt.subplots(2, 2, figsize=(2 * panel, fig_h))
    for ax, name, fn in zip(axes.ravel(), view_names, paths):
        ax.imshow(mpimg.imread(fn))
        ax.set_title(name, fontsize=13, pad=6)
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
    fig.suptitle(suptitle, fontsize=14, y=1 - 0.22 / fig_h)
    fig.text(0.5, 0.10 / fig_h, cap, ha='center', va='bottom', fontsize=10)
    fig.tight_layout(rect=[0, foot_in / fig_h, 1, 1 - head_in / fig_h],
                     h_pad=3.0, w_pad=1.2)
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f'combined -> {out}', flush=True)


# ------------------------------------------------------------------ rendering
def make_renderer(kind, args):
    from ovito.vis import OSPRayRenderer, TachyonRenderer
    if kind == 'tachyon':
        return TachyonRenderer(shadows=False, direct_light_intensity=1.1,
                               ambient_occlusion=True,
                               max_ray_recursion=args.max_ray_recursion)
    return OSPRayRenderer(samples_per_pixel=args.samples_per_pixel,
                          refinement_iterations=args.refinement_iterations,
                          max_ray_recursion=args.max_ray_recursion,
                          max_scattering_events=args.max_scattering_events,
                          roulette_depth=args.max_scattering_events,
                          direct_light_intensity=1.1,
                          ambient_brightness=0.9,
                          denoising_enabled=True)


def colour_modifier(colloid_type):
    """Per-particle Color: colloid crimson, everything else pale blue."""
    from ovito.modifiers import ComputePropertyModifier

    def expr(i):
        return f'ParticleType=={colloid_type} ? {COLLOID_RGB[i]} : {SOLVENT_RGB[i]}'
    return ComputePropertyModifier(output_property='Color',
                                   expressions=(expr(0), expr(1), expr(2)))


def viewport_types(view_names):
    from ovito.vis import Viewport
    lookup = {'front': Viewport.Type.Front, 'right': Viewport.Type.Right,
              'top': Viewport.Type.Top, 'perspective': Viewport.Type.Perspective}
    return [(n, lookup[n]) for n in view_names]


def build_camera(views, size, margin, persp_margin):
    """zoom_all() on the full system once; reuse for every later render."""
    from ovito.vis import Viewport
    cams = {}
    for name, vtype in views:
        vp = Viewport(type=vtype)
        persp = vtype == Viewport.Type.Perspective
        if persp:
            vp.camera_dir = PERSPECTIVE_DIR
        vp.zoom_all(size=tuple(size))
        cams[name] = dict(pos=tuple(float(c) for c in vp.camera_pos),
                          dir=tuple(float(c) for c in vp.camera_dir),
                          fov=float(vp.fov) * (persp_margin if persp else margin))
    return cams


def halfspace_expression(cam, solvent_type):
    """Delete the solvent in the half of the box NEAREST the camera.

    The camera looks along cam['dir'], so a particle's depth is
    s = Position . dir_hat; small s is near the camera. The box is centred on
    the origin, so s < 0 is the near half. Only the solvent is ever cut -- every
    one of the colloids is drawn in every panel.
    """
    import numpy as np
    d = np.asarray(cam['dir'], dtype=float)
    d /= np.linalg.norm(d)
    return (f'ParticleType=={solvent_type} && '
            f'({d[0]:.6f}*Position.X + {d[1]:.6f}*Position.Y '
            f'+ {d[2]:.6f}*Position.Z) < 0')


def render_set(pipeline, cams, views, size, outdir, prefix, renderer, frame,
               per_view_cut=None):
    """Render every view. per_view_cut(cam) -> selection expression or None."""
    from ovito.modifiers import DeleteSelectedModifier, ExpressionSelectionModifier
    from ovito.vis import Viewport
    paths, counts = [], {}
    for name, vtype in views:
        cam = cams[name]
        cut_mods = []
        if per_view_cut is not None:
            expr = per_view_cut(cam)
            if expr:
                cut_mods = [ExpressionSelectionModifier(expression=expr),
                            DeleteSelectedModifier()]
                for m in cut_mods:
                    pipeline.modifiers.append(m)
        counts[name] = int(pipeline.compute(frame).particles.count)

        vp = Viewport(type=vtype)
        vp.camera_pos = cam['pos']
        vp.camera_dir = cam['dir']
        vp.fov = cam['fov']
        fn = os.path.join(outdir, f'{prefix}_{name}.png')
        t0 = time.time()
        vp.render_image(size=tuple(size), filename=fn, renderer=renderer,
                        frame=frame, background=(1, 1, 1))
        print(f'  {prefix}/{name} -> {fn}  ({counts[name]} drawn, '
              f'{time.time() - t0:.1f} s)', flush=True)
        paths.append(fn)

        for m in cut_mods:
            pipeline.modifiers.remove(m)
    return paths, counts


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--gsd', default='')
    p.add_argument('--frame', type=int, default=-1, help='-1 = last frame')
    p.add_argument('--size', type=int, nargs=2, default=[900, 900])
    p.add_argument('--outdir', default='figures')
    p.add_argument('--title', default='')
    p.add_argument('--colloid-type', type=int, default=1)
    p.add_argument('--solvent-type', type=int, default=0)
    p.add_argument('--solvent-transparency', type=float, default=0.70)
    p.add_argument('--cut-mode', default='halfspace',
                   choices=['halfspace', 'octant', 'none'],
                   help='which solvent cut-away to use in the solvent figure')
    p.add_argument('--renderer', default='ospray', choices=['tachyon', 'ospray'])
    p.add_argument('--max-ray-recursion', type=int, default=400)
    p.add_argument('--max-scattering-events', type=int, default=400)
    p.add_argument('--samples-per-pixel', type=int, default=12)
    p.add_argument('--refinement-iterations', type=int, default=4)
    p.add_argument('--cell-line-width', type=float, default=0.13)
    p.add_argument('--margin', type=float, default=1.14,
                   help='fov safety margin for the parallel views')
    p.add_argument('--persp-margin', type=float, default=0.93)
    p.add_argument('--views', default=','.join(VIEW_NAMES))
    p.add_argument('--only', default='both', choices=['both', 'colloids', 'solvent'])
    p.add_argument('--combine-only', action='store_true',
                   help='rebuild the combined figure from existing panel PNGs')
    p.add_argument('--fig-colloids', default='')
    p.add_argument('--fig-solvent', default='')
    p.add_argument('--tag', default='')
    p.add_argument('--json-out', default='outputs/render.json')
    a = p.parse_args()

    view_names = [v.strip() for v in a.views.split(',') if v.strip()]
    fig_colloids = a.fig_colloids or os.path.join(a.outdir, 'fig_render.png')
    fig_solvent = a.fig_solvent or os.path.join(a.outdir,
                                                'fig_render_with_solvent.png')

    # ------------------------------------------------------ combine-only path
    if a.combine_only:
        with open(a.json_out) as f:
            info = json.load(f)
        head = a.title or info.get('title') or os.path.basename(info['gsd'])
        panels = info['image_paths'][:len(info['view_list'])]
        if a.only == 'colloids':
            combine(panels, info['view_list'], fig_colloids,
                    f'{head} — colloid network, solvent hidden\n{stamp_of(info)}',
                    caption_colloids(info))
        else:
            combine(panels, info['view_list'], fig_solvent,
                    f'{head} — colloids AND solvent\n{stamp_of(info)}',
                    caption_solvent(info))
        return

    # ------------------------------------------------------------- render path
    import numpy as np
    from ovito.io import import_file
    from ovito.modifiers import (ComputePropertyModifier, DeleteSelectedModifier,
                                 ExpressionSelectionModifier)

    if not a.gsd:
        p.error('--gsd is required unless --combine-only is given')
    views = viewport_types(view_names)

    os.makedirs(a.outdir, exist_ok=True)
    pipeline = import_file(a.gsd)
    nframes = pipeline.source.num_frames
    frame = (nframes - 1) if a.frame < 0 else a.frame

    data = pipeline.compute(frame)
    step = int(data.attributes['Timestep'])
    tid = np.asarray(data.particles['Particle Type'])
    rad = np.asarray(data.particles['Radius'])
    n_colloid = int((tid == a.colloid_type).sum())
    n_solvent = int((tid == a.solvent_type).sum())
    r_colloid = float(np.unique(rad[tid == a.colloid_type])[0])
    r_solvent = float(np.unique(rad[tid == a.solvent_type])[0])
    L = float(np.asarray(data.cell)[0, 0])
    print(f'frame {frame}/{nframes - 1}  timestep {step}  L={L:.3f}\n'
          f'  colloids {n_colloid} r={r_colloid}   solvent {n_solvent} r={r_solvent}',
          flush=True)

    # Draw the simulation cell, a little heavier than the OVITO default so it
    # survives being downscaled into a 2x2 panel.
    cell_vis = pipeline.source.data.cell.vis
    cell_vis.enabled = True
    cell_vis.line_width = a.cell_line_width
    cell_vis.rendering_color = (0.0, 0.0, 0.0)

    pipeline.add_to_scene()
    cams = build_camera(views, a.size, a.margin, a.persp_margin)

    head = a.title or os.path.basename(a.gsd)
    info = {'gsd': a.gsd, 'title': head, 'frame_rendered': frame,
            'n_frames': nframes, 'timestep_rendered': step,
            'view_list': view_names, 'box_L': L, 'n_colloid': n_colloid,
            'n_solvent': n_solvent, 'colloid_radius': r_colloid,
            'solvent_radius': r_solvent, 'colloid_colour_rgb': COLLOID_RGB,
            'solvent_colour_rgb': SOLVENT_RGB, 'camera': cams, 'size': a.size,
            'image_paths': [], 'renderer': a.renderer,
            'max_ray_recursion': a.max_ray_recursion}

    # ------------------------------------------------ figure 1: colloids only
    if a.only in ('both', 'colloids'):
        print('rendering colloids only (solvent deleted)', flush=True)
        pipeline.modifiers.clear()
        pipeline.modifiers.append(colour_modifier(a.colloid_type))
        pipeline.modifiers.append(
            ExpressionSelectionModifier(expression=f'ParticleType=={a.solvent_type}'))
        pipeline.modifiers.append(DeleteSelectedModifier())
        assert pipeline.compute(frame).particles.count == n_colloid
        paths, _ = render_set(pipeline, cams, views, a.size, a.outdir,
                              'render_colloids' + a.tag,
                              make_renderer(a.renderer, a), frame)
        info['image_paths'] += paths
        info['fig_render'] = fig_colloids
        combine(paths, view_names, fig_colloids,
                f'{head} — colloid network, solvent hidden\n{stamp_of(info)}',
                caption_colloids(info))
        info['image_paths'].append(fig_colloids)

    # -------------------------------- figure 2: colloids + solvent (cut-away)
    if a.only in ('both', 'solvent'):
        print(f'rendering colloids + solvent ({a.renderer}, transparency '
              f'{a.solvent_transparency}, cut {a.cut_mode}, '
              f'recursion {a.max_ray_recursion})', flush=True)
        pipeline.modifiers.clear()
        pipeline.modifiers.append(colour_modifier(a.colloid_type))
        pipeline.modifiers.append(ComputePropertyModifier(
            output_property='Transparency',
            expressions=(f'ParticleType=={a.solvent_type} ? '
                         f'{a.solvent_transparency} : 0.0',)))
        per_view_cut = None
        if a.cut_mode == 'halfspace':
            per_view_cut = lambda cam: halfspace_expression(cam, a.solvent_type)
        elif a.cut_mode == 'octant':
            pipeline.modifiers.append(ExpressionSelectionModifier(
                expression=(f'ParticleType=={a.solvent_type} && Position.X>0 '
                            f'&& Position.Y>0 && Position.Z>0')))
            pipeline.modifiers.append(DeleteSelectedModifier())
        paths, counts = render_set(pipeline, cams, views, a.size, a.outdir,
                                   'render_solvent' + a.tag,
                                   make_renderer(a.renderer, a), frame,
                                   per_view_cut=per_view_cut)
        info['image_paths'] += paths
        info['fig_render_with_solvent'] = fig_solvent
        info['solvent_transparency'] = a.solvent_transparency
        info['cut_mode'] = a.cut_mode
        info['n_drawn_per_view'] = counts
        combine(paths, view_names, fig_solvent,
                f'{head} — colloids AND solvent\n{stamp_of(info)}',
                caption_solvent(info))
        info['image_paths'].append(fig_solvent)

    os.makedirs(os.path.dirname(a.json_out) or '.', exist_ok=True)
    with open(a.json_out, 'w') as f:
        json.dump(info, f, indent=2)
    print(json.dumps({k: v for k, v in info.items() if k != 'camera'}, indent=2))


if __name__ == '__main__':
    main()
