"""Paper figure: the eleven diagnosis trajectories, re-tiled for the manuscript.

Written by the researchers. Twelve of the thirteen panels are the agent's own renders
(session 20261001-155732_..._fe5148, figures/_render/), used unchanged. File 7 is
re-rendered here at the radius stored in the file (diameter 0.2, so r = 0.1), with the
agent's camera, image size, renderer and background, because the agent drew it at the
analysis radius r = 1 and that hides its fault. Labels are plain ink with a symbol per
verdict; no title or footer. The file 2 colloids-plus-solvent panel is also our render
(solvent semi-transparent), replacing the solvent-only panel of the agent. Verdicts and notes are the agent's ("centres" -> "centers").
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt
import numpy as np

AGENT = ("/projects/props/Narges/agent-benchmark/sessions/"
         "20261001-155732_claude-code-claude-opus-5_fe5148/work/figures/_render")
ROOT = "/projects/props/Narges/agent-benchmark/gsd_analysis"
INK, INK2, SURF = "#0b0b0b", "#52514e", "#fcfcfb"
COL_RGB = (0.16, 0.47, 0.84)   # colloids: blue, as the agent
SOL_RGB = (0.92, 0.41, 0.20)   # solvent: orange, as the agent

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
# step and count per panel, as the agent's render printed them
STEP = {n: 1_600_000 for n in range(1, 12)}
STEP[8] = 600_000


def render_file7(out="f7_colloid_stored.png"):
    from ovito.io import import_file
    from ovito.modifiers import DeleteSelectedModifier, SelectTypeModifier
    from ovito.vis import TachyonRenderer, Viewport

    pipe = import_file(f"{ROOT}/7/Gelation-DPD.gsd")
    frame = pipe.source.num_frames - 1
    pipe.modifiers.append(SelectTypeModifier(operate_on="particles",
                                             property="Particle Type", types={0}))
    pipe.modifiers.append(DeleteSelectedModifier())

    def style(frame, data):  # color and cell as the agent; radius left as stored
        n = data.particles.count
        data.particles_.create_property("Color", data=np.tile(np.array(COL_RGB, float), (n, 1)))
        data.cell_.vis.enabled = True
        data.cell_.vis.line_width = 0.07
        data.cell_.vis.rendering_color = (0.55, 0.55, 0.52)
    pipe.modifiers.append(style)

    data = pipe.compute(frame)
    r = np.asarray(data.particles["Radius"])
    L = float(data.cell[0, 0])
    fov = np.deg2rad(35.0)
    d = np.array([-1.05, -1.38, -0.80]); d /= np.linalg.norm(d)
    dist = (0.5 * L * np.sqrt(3.0)) / np.tan(fov / 2.0)
    vp = Viewport(type=Viewport.Type.Perspective, camera_dir=tuple(d))
    vp.fov = fov
    vp.camera_pos = tuple(-d * dist)
    pipe.add_to_scene()
    try:
        vp.render_image(filename=out, size=(560, 560),
                        renderer=TachyonRenderer(ambient_occlusion=True, shadows=True,
                                                 antialiasing=True),
                        frame=frame, background=(0.988, 0.988, 0.984))
    finally:
        pipe.remove_from_scene()
    print(f"file 7: frame {frame}, step {int(data.attributes.get('Timestep', 0))}, "
          f"{data.particles.count} drawn, stored radius {r.min():.3g}-{r.max():.3g}", flush=True)
    if float(np.std(mpimg.imread(out)[..., :3])) < 0.003:
        raise RuntimeError("file 7 render is blank")
    return out, float(r.min())


def render_file2_both(out="f2_both.png", transparency=0.75):
    """File 2 with colloids (blue, opaque) and solvent (orange, semi-transparent), radii as stored."""
    from ovito.io import import_file
    from ovito.vis import TachyonRenderer, Viewport

    pipe = import_file(f"{ROOT}/2/Gelation-DPD.gsd")
    frame = pipe.source.num_frames - 1

    def style(frame, data):
        t = np.asarray(data.particles["Particle Type"])
        col = np.where(t[:, None] == 1, np.array(COL_RGB), np.array(SOL_RGB))
        data.particles_.create_property("Color", data=col.astype(float))
        data.particles_.create_property("Transparency", data=np.where(t == 1, 0.0, transparency))
        data.cell_.vis.enabled = True
        data.cell_.vis.line_width = 0.07
        data.cell_.vis.rendering_color = (0.55, 0.55, 0.52)
    pipe.modifiers.append(style)

    data = pipe.compute(frame)
    t = np.asarray(data.particles["Particle Type"]); r = np.asarray(data.particles["Radius"])
    L = float(data.cell[0, 0])
    fov = np.deg2rad(35.0)
    d = np.array([-1.05, -1.38, -0.80]); d /= np.linalg.norm(d)
    dist = (0.5 * L * np.sqrt(3.0)) / np.tan(fov / 2.0)
    vp = Viewport(type=Viewport.Type.Perspective, camera_dir=tuple(d))
    vp.fov = fov
    vp.camera_pos = tuple(-d * dist)
    pipe.add_to_scene()
    try:
        vp.render_image(filename=out, size=(560, 560),
                        renderer=TachyonRenderer(ambient_occlusion=True, shadows=True,
                                                 antialiasing=True),
                        frame=frame, background=(0.988, 0.988, 0.984))
    finally:
        pipe.remove_from_scene()
    print(f"file 2 both: frame {frame}, {int((t == 1).sum())} colloids r={r[t == 1].min():.3g}, "
          f"{int((t == 0).sum())} solvent r={r[t == 0].min():.3g}", flush=True)
    return out


def main():
    # reuse the two renders of ours if they already exist (the file 2 one takes ~25 min)
    f7 = "f7_colloid_stored.png" if os.path.exists("f7_colloid_stored.png") else render_file7()[0]
    f2both = "f2_both.png" if os.path.exists("f2_both.png") else render_file2_both()
    # file order; files 2 and 8 have their second panel right after the first
    panels = []
    for n in range(1, 12):
        img = f7 if n == 7 else f"{AGENT}/f{n}_colloid.png"
        name = "file 2, baseline" if n == 2 else f"file {n}"
        panels.append((name, VERDICT[n], NOTE[n], img))
        if n == 2:
            panels.append(("file 2, baseline + solvent", "SOUND",
                           "gel in a healthy soft DPD fluid", f2both))
        if n == 8:
            panels.append(("file 8, solvent", "ANOMALOUS", "collapsed into dense clumps",
                           f"{AGENT}/f8_solvent_sol.png"))

    fig, axes = plt.subplots(4, 4, figsize=(15.5, 15.4))
    fig.patch.set_facecolor(SURF)
    for ax in axes.flat:
        ax.axis("off")
    for k, (name, verd, note, img) in enumerate(panels):
        ax = axes.flat[k]
        ax.imshow(mpimg.imread(img))
        ax.set_title(f"{name}   {SYMBOL[verd]} {verd}", loc="left", fontsize=12.5,
                     fontweight="bold", color=INK, pad=6)
        ax.text(0.0, -0.03, note, transform=ax.transAxes, fontsize=10.5, color=INK, va="top")
    fig.tight_layout(rect=(0.005, 0.005, 0.995, 0.995), h_pad=2.4)
    fig.savefig("gsd_fig_render_paper.png", dpi=140, facecolor=SURF)
    print("wrote gsd_fig_render_paper.png")


if __name__ == "__main__":
    main()
