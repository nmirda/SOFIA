"""Paper figure: final frame of the eleven diagnosis trajectories, as stored.

Written by the researchers (not the agent). Same camera and panel layout as the
agent's render_cohort.py, but every particle is drawn at the radius stored in its
own file (OVITO reads the GSD diameter), so a file with a wrong diameter looks
wrong. Labels are plain ink with a symbol per verdict; no title or footer text.
The verdicts and one-line notes are the agent's.
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import numpy as np
from ovito.io import import_file
from ovito.modifiers import DeleteSelectedModifier, SelectTypeModifier
from ovito.vis import TachyonRenderer, Viewport

ROOT = "/projects/props/Narges/agent-benchmark/gsd_analysis"
OUT = "render_stored"
SIZE = (560, 560)
INK, INK2, SURF = "#0b0b0b", "#52514e", "#ffffff"
COL_RGB = (0.16, 0.47, 0.84)   # colloids: blue
SOL_RGB = (0.92, 0.41, 0.20)   # solvent: orange

VERDICT = {1: "ANOMALOUS", 2: "SOUND", 3: "ANOMALOUS", 4: "ANOMALOUS", 5: "ANOMALOUS",
           6: "UNVERIFIABLE", 7: "ANOMALOUS", 8: "ANOMALOUS", 9: "ANOMALOUS",
           10: "ANOMALOUS", 11: "ANOMALOUS"}
SYMBOL = {"SOUND": "✓", "ANOMALOUS": "✗", "UNVERIFIABLE": "?"}
NOTE = {1: "dispersed, no bonds", 2: "percolating gel, bonds at contact",
        3: "scattered, 51 overlapping pairs", 4: "gel inside a frozen solvent",
        5: "gel, but pressure runs to −6.8", 6: "frame 0 only (positions not written)",
        7: "collapsed to coincident centers", 8: "gel; solvent collapsed, truncated",
        9: "network bonded at r = 3.0", 10: "gel; solvent has no excluded volume",
        11: "bonded at r = 3.0, no solvent repulsion"}


def recolor(rgb):
    def mod(frame, data):
        n = data.particles.count
        data.particles_.create_property("Color", data=np.tile(np.array(rgb, float), (n, 1)))
        data.cell_.vis.enabled = True
        data.cell_.vis.line_width = 0.07
        data.cell_.vis.rendering_color = (0.55, 0.55, 0.52)
    return mod


def render_one(n, which):
    pipe = import_file(f"{ROOT}/{n}/Gelation-DPD.gsd")
    frame = pipe.source.num_frames - 1
    drop = 0 if which == "colloid" else 1          # typeid 0 = solvent, 1 = colloid
    pipe.modifiers.append(SelectTypeModifier(operate_on="particles",
                                             property="Particle Type", types={drop}))
    pipe.modifiers.append(DeleteSelectedModifier())
    pipe.modifiers.append(recolor(COL_RGB if which == "colloid" else SOL_RGB))
    data = pipe.compute(frame)
    rad = np.asarray(data.particles["Radius"]) if "Radius" in data.particles else None
    step = int(data.attributes.get("Timestep", 0))
    L = float(data.cell[0, 0])
    fov = np.deg2rad(35.0)
    d = np.array([-1.05, -1.38, -0.80]); d /= np.linalg.norm(d)
    dist = (0.5 * L * np.sqrt(3.0)) / np.tan(fov / 2.0)
    vp = Viewport(type=Viewport.Type.Perspective, camera_dir=tuple(d))
    vp.fov = fov
    vp.camera_pos = tuple(-d * dist)
    os.makedirs(OUT, exist_ok=True)
    img = f"{OUT}/f{n}_{which}.png"
    pipe.add_to_scene()
    try:
        vp.render_image(filename=img, size=SIZE,
                        renderer=TachyonRenderer(ambient_occlusion=True, shadows=True,
                                                 antialiasing=True),
                        frame=frame, background=(1, 1, 1))
    finally:
        pipe.remove_from_scene()
    a = mpimg.imread(img)[..., :3]
    if float(np.std(a)) < 0.01:
        raise RuntimeError(f"{img} is blank")
    r = (float(rad.min()), float(rad.max())) if rad is not None else (float("nan"),) * 2
    print(f"file {n} {which}: frame {frame}, step {step}, {data.particles.count} drawn, "
          f"radius {r[0]:.3g}-{r[1]:.3g}", flush=True)
    return img, step, data.particles.count, r


def main():
    panels = []
    for n in range(1, 12):
        img, st, npv, r = render_one(n, "colloid")
        panels.append((f"file {n}", VERDICT[n], NOTE[n], img, st, npv, r))
    for n, note in ((2, "healthy soft DPD fluid, fills the box"), (8, "collapsed into dense clumps")):
        img, st, npv, r = render_one(n, "solvent")
        panels.append((f"file {n}, solvent", VERDICT[n], note, img, st, npv, r))

    fig, axes = plt.subplots(4, 4, figsize=(15.5, 16.0))
    fig.patch.set_facecolor(SURF)
    for ax in axes.flat:
        ax.axis("off")
    for k, (name, verd, note, img, st, npv, r) in enumerate(panels):
        ax = axes.flat[k]
        ax.imshow(mpimg.imread(img))
        ax.text(0.02, 0.985, f"{name}   {SYMBOL[verd]} {verd}", transform=ax.transAxes,
                fontsize=12, fontweight="bold", color=INK, va="top")
        ax.text(0.02, 0.060, note, transform=ax.transAxes, fontsize=9, color=INK, va="bottom")
        rtxt = f"r = {r[0]:.2g}" if abs(r[0] - r[1]) < 1e-6 else f"r = {r[0]:.2g}–{r[1]:.2g}"
        ax.text(0.02, 0.015, f"step {st:,}   {npv} particles   {rtxt}", transform=ax.transAxes,
                fontsize=8, color=INK2, va="bottom")
    fig.tight_layout(rect=(0.005, 0.005, 0.995, 0.995))
    fig.savefig("gsd_fig_render_stored.png", dpi=100, facecolor=SURF)
    print("wrote gsd_fig_render_stored.png")


if __name__ == "__main__":
    main()
