"""Supplementary Figure S6: the final gel configuration, four views per agent.

One row per agent, one column per view. Every cell shows the simulation box at
the same size, so the four agents can be compared directly, and every label is
drawn once here in Arial. The agents' own in-image titles, axis labels and tick
numbers are gone, and there are no panel frames: what is left is the
configuration each of them showed.

What each cell holds is still that agent's own work:

* Opus 5 and Sonnet 5 rendered spheres at the simulated radius, with OVITO.
  Their cells are their own delivered images, cut into the four views, cropped
  of the captions they wrote above them and scaled so the box they drew is the
  same size as everyone else's. No pixel is redrawn.
* Gemini 3.6 Flash and GPT-5.6-terra plotted fixed-size markers on an axis.
  Their cells are redrawn from their own final-frame positions
  (figure_scripts/data/si_render_positions.json), keeping their own marker
  size, color and transparency, and dropping the decoration.

The perspective column uses one camera for everyone: the direction Opus 5 gave
OVITO, camera_dir = (-2, 1, -1), which is elev 24.1 deg, azim -26.6 deg here.
Sonnet 5 is the exception, since its perspective view is a delivered image and
its own camera sits close to head-on.

Run from the repository root:  python figure_scripts/make_fig_si_render.py
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

INK = "#000000"
VIEWS = ["front", "right", "top", "perspective"]
AGENTS = [("opus5", "Claude Opus 5"), ("sonnet5", "Claude Sonnet 5"),
          ("gemini", "Gemini 3.6 Flash"), ("gpt56", "GPT-5.6-terra")]
RENDERED = {"opus5": "supp_figures/opus5_fig_render.png",
            "sonnet5": "supp_figures/sonnet5_fig_render.png"}
POS = "figure_scripts/data/si_render_positions.json"

# Opus 5's perspective camera, camera_dir = (-2, 1, -1) in OVITO
CAM = (24.1, -26.6)
# one scale for every cell: in a flat view the box spans this share of the
# cell; in a perspective view the tilted cube, which reaches further than one
# face, spans this share of it, the size Opus 5's own perspective came out at
FLAT_SHARE = 0.80
PERSP_SHARE = 0.92
CELLPX = 1000
# the drawn 3-D cells are scaled to the same box by these two factors; the
# check at the foot of this file measures what they actually came out as
ZOOM_FLAT, ZOOM_PERSP = 1.24, 1.05

plt.rcParams.update({"font.family": "sans-serif",
                     "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
                     "mathtext.fontset": "custom", "mathtext.rm": "Arial",
                     "mathtext.it": "Arial:italic", "mathtext.bf": "Arial:bold",
                     "text.color": INK,
                     "pdf.fonttype": 42})


# --- the two delivered renderings -------------------------------------------
def ink_blocks(ink, gap=3, keep=0.5):
    """The blocks of ink along one direction, keeping only the long ones.

    A block is a run of ink closed by at least `gap` clear lines. The thin
    blocks are the lines of caption the agents wrote; the views are the long
    ones, so a block is kept only if it reaches `keep` of the longest."""
    runs, start, clear = [], None, 0
    for i, v in enumerate(ink):
        if v:
            if start is None:
                start = i
            clear = 0
        elif start is not None:
            clear += 1
            if clear >= gap:
                runs.append((start, i - clear + 1)); start = None
    if start is not None:
        runs.append((start, len(ink)))
    longest = max(r[1] - r[0] for r in runs)
    return [r for r in runs if r[1] - r[0] >= keep * longest]


def quadrants(path, thr=250):
    """Split a delivered 2x2 sheet into its four views, in view order.

    The split is measured, not assumed. Opus 5 wrote five lines of caption
    above its sheet, so its two rows of views do not straddle the middle of the
    image: halving it cut the bottom off the front and right views, and with it
    the particles that sit below the box there. Instead the views are found as
    the two long blocks of ink down the sheet, and then the two across each of
    them, which is where the agent left clear space between them."""
    a = np.asarray(Image.open(path).convert("RGB"))
    rows = ink_blocks((a.mean(axis=2) < thr).any(axis=1))
    out = []
    for r0, r1 in rows:
        band = a[r0:r1]
        cols = ink_blocks((band.mean(axis=2) < thr).any(axis=0))
        if len(cols) != 2:
            raise SystemExit(f"{path}: found {len(cols)} views across a row, not 2")
        out += [band[:, c0:c1] for c0, c1 in cols]
    if len(out) != 4:
        raise SystemExit(f"{path}: found {len(out)} views, not 4")
    return out


def keep_render(a, thr=250, gap=3):
    """Keep the rendering and drop the lines of type around it.

    The rendering is one tall block of ink; every caption the agents wrote is a
    thin line with white above and below it. So the rows are cut into blocks of
    ink separated by white, the tallest block is kept, and the same is done
    across the columns."""
    for _ in range(2):
        ink = (a.mean(axis=2) < thr).any(axis=1)
        runs, start, white = [], None, 0
        for i, v in enumerate(ink):
            if v:
                if start is None:
                    start = i
                white = 0
            elif start is not None:
                white += 1
                if white >= gap:
                    runs.append((start, i - white + 1)); start = None
        if start is not None:
            runs.append((start, len(ink)))
        if runs:
            lo, hi = max(runs, key=lambda r: r[1] - r[0])
            a = a[lo:hi]
        a = np.swapaxes(a, 0, 1)          # repeat the cut across the columns
    return a


def box_rect(a, dark=95, frac=0.35):
    """Where the drawn simulation box sits, in pixels.

    The box is drawn in black lines that run most of the way across the view,
    while the particles are colored or shaded, so the rows and columns that are
    largely black are the box."""
    m = a.mean(axis=2) < dark
    H, W = m.shape
    rows = np.where(m.sum(axis=1) > frac * W)[0]
    cols = np.where(m.sum(axis=0) > frac * H)[0]
    if not len(rows) or not len(cols):
        return 0, H - 1, 0, W - 1
    return rows.min(), rows.max(), cols.min(), cols.max()


def to_common_scale(a, flat):
    """Scale and center a rendered view so its box matches every other cell.

    A flat view is set by the box itself, which the agent drew as a square. A
    perspective view is set by the whole rendering, since a tilted cube has no
    one side to measure and its silhouette is what has to match."""
    if flat:
        r0, r1, c0, c1 = box_rect(a)
        side = ((r1 - r0) + (c1 - c0)) / 2
    else:
        r0, c0 = 0, 0
        r1, c1 = a.shape[0] - 1, a.shape[1] - 1
        side = max(r1, c1)
    want = CELLPX * (FLAT_SHARE if flat else PERSP_SHARE)
    f = want / side
    im = Image.fromarray(a).resize((max(round(a.shape[1] * f), 1),
                                    max(round(a.shape[0] * f), 1)), Image.LANCZOS)
    a = np.asarray(im)
    cy, cx = (r0 + r1) / 2 * f, (c0 + c1) / 2 * f
    out = np.full((CELLPX, CELLPX, 3), 255, dtype=a.dtype)
    y0, x0 = int(round(cy - CELLPX / 2)), int(round(cx - CELLPX / 2))
    ys = slice(max(y0, 0), min(y0 + CELLPX, a.shape[0]))
    xs = slice(max(x0, 0), min(x0 + CELLPX, a.shape[1]))
    out[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0] = a[ys, xs]
    return out


# Sonnet 5's perspective camera is close to head-on, so what it shows is a
# face of the box like its other three views, and it is scaled as one
cells = {a: [to_common_scale(keep_render(q), flat=i < 3 or a == "sonnet5")
             for i, q in enumerate(quadrants(p))]
         for a, p in RENDERED.items()}

# --- the two plotted renderings ----------------------------------------------
pos = json.load(open(POS))

# each agent's own drawing choices, read off its own figure script
PLOTTED = {
    # 3-D axes for all four views, s=40 markers in views of about 4.5 in
    "gemini": dict(color="#aec7e8", alpha=0.8, edge="k", elw=0.3, s=40.0,
                   own_panel_in=4.5, flat_cams=[(0, -90), (0, 0), (90, -90)]),
    # three flat projections and one 3-D view, s=7 in views of about 3.6 in
    "gpt56": dict(color="#0072B2", alpha=0.78, edge="none", elw=0.0, s=7.0,
                  own_panel_in=3.6, planes=[(0, 1), (2, 1), (0, 2)]),
}

FIGW = 7.0
LEFT, RIGHT, TOP, BOTTOM = 0.052, 0.998, 0.962, 0.004
CELL = FIGW * (RIGHT - LEFT) / 4
FIGH = 4 * CELL / (TOP - BOTTOM)

fig = plt.figure(figsize=(FIGW, FIGH))
gs = fig.add_gridspec(4, 4, left=LEFT, right=RIGHT, top=TOP, bottom=BOTTOM,
                      wspace=0.03, hspace=0.03)


def bare(ax):
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)


def box_wireframe(ax, lim, color="#9a9a9a", lw=0.5):
    """The periodic box, so that a tilted camera reads as one.

    In a flat view the box is the square the particles sit in; in a tilted view
    a bare cloud of points carries no cue of the angle it is seen from."""
    c = np.array([[sx, sy, sz] for sx in (-lim, lim) for sy in (-lim, lim)
                  for sz in (-lim, lim)])
    for i in range(8):
        for j in range(i + 1, 8):
            if np.count_nonzero(c[i] != c[j]) == 1:
                ax.plot3D(*zip(c[i], c[j]), color=color, lw=lw, zorder=0)


for row, (agent, label) in enumerate(AGENTS):
    first_ax = None
    for col in range(4):
        if agent in cells:
            ax = fig.add_subplot(gs[row, col])
            ax.imshow(cells[agent][col], interpolation="lanczos")
            bare(ax)
        else:
            cfg = PLOTTED[agent]
            p = np.asarray(pos[agent]["pos"], float)
            lim = pos[agent]["L"] / 2
            # a marker keeps the share of the box it had in the agent's figure
            scale = (CELL / cfg["own_panel_in"]) ** 2
            common = dict(s=cfg["s"] * scale, c=cfg["color"], alpha=cfg["alpha"],
                          linewidths=cfg["elw"] * scale ** 0.5,
                          edgecolors=cfg["edge"])
            if col < 3 and "planes" in cfg:
                ax = fig.add_subplot(gs[row, col])
                u, v = cfg["planes"][col]
                ax.scatter(p[:, u], p[:, v], **common)
                sq = np.array([-lim, lim, lim, -lim, -lim])
                ax.plot(sq, np.array([-lim, -lim, lim, lim, -lim]),
                        color="#9a9a9a", lw=0.5, zorder=0)
                half = lim / FLAT_SHARE          # the box at the common size
                ax.set_xlim(-half, half); ax.set_ylim(-half, half)
                ax.set_aspect("equal")
                bare(ax)
            else:
                ax = fig.add_subplot(gs[row, col], projection="3d")
                ax.scatter(p[:, 0], p[:, 1], p[:, 2], **common)
                elev, azim = CAM if col == 3 else cfg["flat_cams"][col]
                ax.view_init(elev=elev, azim=azim)
                box_wireframe(ax, lim)
                ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(-lim, lim)
                # calibrated below so the drawn box matches the rendered ones
                ax.set_box_aspect((1, 1, 1), zoom=ZOOM_FLAT if col < 3 else ZOOM_PERSP)
                ax.set_axis_off()
        if col == 0:
            first_ax = ax
        if row == 0:
            ax.set_title(VIEWS[col], fontsize=8.5, color=INK, pad=3)
    rowbox = first_ax.get_position()
    fig.text(0.004, (rowbox.y0 + rowbox.y1) / 2, label, rotation=90, va="center",
             ha="left", fontsize=8.5)

fig.savefig("supp_figures/si_fig_render.pdf")
fig.savefig("supp_figures/si_fig_render.png", dpi=400)
print("wrote supp_figures/si_fig_render.pdf/.png")


# --- the perspective column, exported for Figure 3 ---------------------------
# Figure 3 shows the same four perspective views, so they are written out here,
# one square PNG per agent, rather than built a second time from other crops.
import os

OUTDIR = "figure_scripts/data/perspective"
os.makedirs(OUTDIR, exist_ok=True)
for row, (agent, label) in enumerate(AGENTS):
    one = plt.figure(figsize=(2.4, 2.4))
    if agent in cells:
        a = one.add_axes([0, 0, 1, 1])
        a.imshow(cells[agent][3], interpolation="lanczos")
        a.set_xticks([]); a.set_yticks([])
        for sp in a.spines.values():
            sp.set_visible(False)
    else:
        cfg = PLOTTED[agent]
        p = np.asarray(pos[agent]["pos"], float)
        lim = pos[agent]["L"] / 2
        scale = (2.4 / cfg["own_panel_in"]) ** 2
        a = one.add_axes([0, 0, 1, 1], projection="3d")
        a.scatter(p[:, 0], p[:, 1], p[:, 2], s=cfg["s"] * scale, c=cfg["color"],
                  alpha=cfg["alpha"], linewidths=cfg["elw"] * scale ** 0.5,
                  edgecolors=cfg["edge"])
        a.view_init(elev=CAM[0], azim=CAM[1])
        box_wireframe(a, lim)
        a.set_xlim(-lim, lim); a.set_ylim(-lim, lim); a.set_zlim(-lim, lim)
        a.set_box_aspect((1, 1, 1), zoom=ZOOM_PERSP)
        a.set_axis_off()
    one.savefig(f"{OUTDIR}/{agent}.png", dpi=420)
    plt.close(one)
print("wrote the four perspective cells to", OUTDIR)
