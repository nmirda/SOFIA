#!/usr/bin/env python
"""fig_render.png: the final colloid configuration of all eleven, one panel each.

Adapted from my library entries colloid_solvent_ovito_render /
colloid_solvent_ovito_render_fixedcam, reduced to ONE view per file because the
comparison here is across files, not across viewpoints. The camera is computed
once from the simulation cell and reused for every panel, so all panels sit at
identical scale -- a per-panel zoom_all() would silently rescale each one and
destroy exactly the comparison this figure exists for.

Two extra panels show the SOLVENT of file 8 and of the sound file 2, because
file 8's failure is in the solvent (its beads collapse onto one another) and
that is invisible in a colloids-only view.

Traps hit here, all of which produce a file that looks fine:
  * the venv and its gllibs must be given as ABSOLUTE paths in the submitted
    command. A shell variable assigned on the same command line did not survive
    the job wrapper and silently became "/bin/python" with "/gllibs" on the
    library path.
  * pipeline.compute() alone does NOT put anything in front of the camera.
    Without pipeline.add_to_scene() the renderer emits only a UserWarning --
    "The scene to be rendered is empty" -- writes a blank PNG and exits 0.
    Hence add_to_scene() here AND an explicit blank-image assertion at the end,
    because a silent blank panel is worse than a crash.
  * ParticleType objects reached through data.particles are shared and
    immutable, so t.radius raises. Radius and Color are instead overwritten as
    per-particle properties inside a pipeline modifier, which is also where
    they have to be for the renderer to see them.
  * OVITO's GSD reader maps diameter -> Radius, so file 7 (stored diameter 0.2)
    would be drawn ten times too small. The override makes every file render at
    the analysis radius R = 1.
  * panel labels go INSIDE the axes (a matplotlib title lands on the row above)
"""
import os

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.image as mpimg

from ovito.io import import_file
from ovito.vis import Viewport, TachyonRenderer
from ovito.modifiers import SelectTypeModifier, DeleteSelectedModifier

ROOT = '/projects/props/Narges/agent-benchmark/gsd_analysis'
OUT = 'figures/_render'
SIZE = (560, 560)
GOOD, WARN, CRIT = '#0ca30c', '#fab219', '#d03b3b'
INK, INK2, SURF = '#0b0b0b', '#52514e', '#fcfcfb'

VERDICT = {1: 'ANOMALOUS', 2: 'SOUND', 3: 'ANOMALOUS', 4: 'ANOMALOUS',
           5: 'ANOMALOUS', 6: 'UNVERIFIABLE', 7: 'ANOMALOUS', 8: 'ANOMALOUS',
           9: 'ANOMALOUS', 10: 'ANOMALOUS', 11: 'ANOMALOUS'}
COLOR = {'SOUND': GOOD, 'ANOMALOUS': CRIT, 'UNVERIFIABLE': WARN}

NOTE = {
    1: 'dispersed, no bonds', 2: 'percolating gel, bonds at contact',
    3: 'scattered, 51 overlapping pairs', 4: 'gel inside a frozen solvent',
    5: 'gel, but pressure runs to -6.8', 6: 'frame 0 only (positions not written)',
    7: 'collapsed to coincident centres', 8: 'gel; solvent collapsed, truncated',
    9: 'network bonded at r = 3.0', 10: 'gel; solvent has no excluded volume',
    11: 'bonded at r = 3.0, no solvent repulsion',
}
COL_RGB = (0.16, 0.47, 0.84)
SOL_RGB = (0.92, 0.41, 0.20)


def make_restyler(r, rgb):
    def restyle(frame, data):
        n = data.particles.count
        data.particles_.create_property('Radius', data=np.full(n, r))
        data.particles_.create_property(
            'Color', data=np.tile(np.array(rgb, dtype=float), (n, 1)))
        data.cell_.vis.enabled = True
        data.cell_.vis.line_width = 0.07
        data.cell_.vis.rendering_color = (0.55, 0.55, 0.52)
    return restyle


def render_one(n, which='colloid', tag=''):
    path = f'{ROOT}/{n}/Gelation-DPD.gsd'
    pipe = import_file(path)
    frame = pipe.source.num_frames - 1
    # type ids are 0-based in this GSD: 0 = solvent A, 1 = colloid B
    drop = 0 if which == 'colloid' else 1
    pipe.modifiers.append(SelectTypeModifier(
        operate_on='particles', property='Particle Type', types={drop}))
    pipe.modifiers.append(DeleteSelectedModifier())
    r = 1.0 if which == 'colloid' else 0.5
    pipe.modifiers.append(make_restyler(
        r, COL_RGB if which == 'colloid' else SOL_RGB))

    data = pipe.compute(frame)
    npart = data.particles.count
    step = int(data.attributes.get('Timestep', 0))
    L = float(data.cell[0, 0])

    fov = np.deg2rad(35.0)
    d = np.array([-1.05, -1.38, -0.80])
    d /= np.linalg.norm(d)
    dist = (0.5 * L * np.sqrt(3.0)) / np.tan(fov / 2.0)
    vp = Viewport(type=Viewport.Type.Perspective, camera_dir=tuple(d))
    vp.fov = fov
    vp.camera_pos = tuple(-d * dist)

    os.makedirs(OUT, exist_ok=True)
    img = f'{OUT}/f{n}_{which}{tag}.png'
    pipe.add_to_scene()
    try:
        vp.render_image(filename=img, size=SIZE,
                        renderer=TachyonRenderer(ambient_occlusion=True,
                                                 shadows=True,
                                                 antialiasing=True),
                        frame=frame, background=(0.988, 0.988, 0.984))
    finally:
        pipe.remove_from_scene()

    a = mpimg.imread(img)[..., :3]
    ink = float(np.std(a))
    print(f'  file {n} {which}: frame {frame}, step {step}, {npart} drawn, '
          f'pixel std {ink:.4f} -> {img}', flush=True)
    if ink < 0.01:
        raise RuntimeError(f'{img} is effectively blank (pixel std {ink:.5f}); '
                           'the scene was empty')
    return img, frame, step, npart, ink


def main():
    panels = []
    for n in range(1, 12):
        img, fr, st, npv, ink = render_one(n, 'colloid')
        panels.append((f'file {n}', VERDICT[n], NOTE[n], img, st, npv))
    for n in (2, 8):
        img, fr, st, npv, ink = render_one(n, 'solvent', tag='_sol')
        panels.append((f'file {n} SOLVENT', VERDICT[n],
                       'healthy soft DPD fluid, fills the box' if n == 2
                       else 'collapsed into dense clumps', img, st, npv))

    fig, axes = plt.subplots(4, 4, figsize=(15.5, 16.6))
    fig.patch.set_facecolor(SURF)
    for ax in axes.flat:
        ax.axis('off')
    for k, (name, verd, note, img, st, npv) in enumerate(panels):
        ax = axes.flat[k]
        ax.imshow(mpimg.imread(img))
        ax.axis('off')
        c = COLOR[verd]
        ax.text(0.02, 0.985, name, transform=ax.transAxes, fontsize=12.5,
                fontweight='bold', color=c, va='top')
        ax.text(0.02, 0.925, verd, transform=ax.transAxes, fontsize=8.5,
                color=INK2, va='top')
        ax.text(0.02, 0.060, note, transform=ax.transAxes, fontsize=8.5,
                color=INK, va='bottom')
        ax.text(0.02, 0.015, f'step {st:,}   {npv} particles drawn',
                transform=ax.transAxes, fontsize=7.5, color=INK2, va='bottom')
    fig.suptitle('Final configuration of all eleven trajectories, identical camera '
                 'and identical drawn radius', color=INK, fontsize=15, y=0.995)
    fig.text(0.5, 0.008,
             'Colloids only in the first eleven panels, drawn at the analysis radius R = 1 and NOT '
             'at the stored diameter, which is wrong in file 7 -- without that override file 7 would '
             'be drawn ten times too small and the panels would not be comparable. One perspective '
             'view per file; the camera is computed once from the simulation cell and reused, so '
             'every panel is at the same scale. The last two panels show the SOLVENT of the sound '
             'file 2 and of file 8, because file 8 fails in the solvent and that is invisible in a '
             'colloids-only view. File 6 shows its frame 0 -- the only frame whose positions it '
             'stores -- which is the initial state shared by all eleven.',
             ha='center', fontsize=9, color=INK2, wrap=True)
    fig.tight_layout(rect=(0.005, 0.040, 0.995, 0.972))
    fig.savefig('figures/fig_render.png', dpi=100, facecolor=SURF)
    print('wrote figures/fig_render.png')


if __name__ == '__main__':
    main()
