"""Supplementary Figures S18-S20: the arrest task at two system sizes.

S18 arrest       late-window MSD per extension, and the slope against run length
S19 percolation  largest-cluster fraction and the colloid density per axis
S20 render       the final configuration of each run

Every number is the agent's own, captured by running its own make_figures.py
unchanged and recording what it draws; see the header of
figure_scripts/data/si_bd_series.json. Nothing is rescaled or refitted. The two
renderings are its own images, cut from the sheets it delivered.

Run from the repository root:  python figure_scripts/make_fig_si_bd.py
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
from matplotlib.lines import Line2D
from PIL import Image

INK, INK2, GRID = "#000000", "#52514e", "#e4e3df"
A_COL, B_COL = "#2a78d6", "#cf4420"
MEGA = 1e6
DATA = "figure_scripts/data/si_bd_series.json"

plt.rcParams.update({"font.size": 8, "axes.edgecolor": INK, "axes.labelcolor": INK,
                     "xtick.color": INK, "ytick.color": INK, "axes.linewidth": 0.8,
                     "xtick.labelcolor": INK, "ytick.labelcolor": INK, "text.color": INK,
                     "font.family": "sans-serif",
                     "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
                     "mathtext.fontset": "custom", "mathtext.rm": "Arial",
                     "mathtext.it": "Arial:italic", "mathtext.bf": "Arial:bold",
                     "pdf.fonttype": 42})

d = json.load(open(DATA))


def dress(ax):
    ax.grid(True, color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(length=2.5, pad=2)


def tag(ax, text, corner="tl"):
    x, y, ha, va = {"tl": (0.025, 0.955, "left", "top"),
                    "bl": (0.025, 0.05, "left", "bottom"),
                    "br": (0.975, 0.05, "right", "bottom")}[corner]
    ax.text(x, y, text, transform=ax.transAxes, ha=ha, va=va, fontsize=8.5,
            fontweight="bold", zorder=6,
            bbox=dict(fc="white", ec="none", alpha=0.85, pad=1.2))


# --- S18: arrest -------------------------------------------------------------
AR = d["arrest"]
fig = plt.figure(figsize=(7.0, 3.0))
msd = fig.add_axes([0.082, 0.265, 0.345, 0.690])
cax = fig.add_axes([0.441, 0.265, 0.013, 0.690])
trend = fig.add_axes([0.620, 0.265, 0.365, 0.690])
dress(msd); dress(trend)

steps = [c["steps_e6"] for c in AR["curves"]]
norm = Normalize(min(steps), max(steps))
cmap = plt.get_cmap("viridis")
for c in AR["curves"]:
    msd.loglog(c["x"], c["y"], color=cmap(norm(c["steps_e6"])),
               ls="-" if c["run"] == "A" else "--", lw=0.9, zorder=3)
msd.loglog(AR["guide"]["x"], AR["guide"]["y"], color=INK2, ls=":", lw=1.0, zorder=4)
msd.set_xlabel(AR["xlabel"].replace("$t$  ", "$t$ "))
msd.set_ylabel(AR["ylabel"])
msd.set_xlim(*AR["xlim"]); msd.set_ylim(*AR["ylim"])
tag(msd, "(a)")
bar = fig.colorbar(ScalarMappable(norm=norm, cmap=cmap), cax=cax)
bar.set_label(r"gelation steps ($10^{6}$)", fontsize=7.5)
bar.ax.tick_params(labelsize=7, length=2)
bar.outline.set_linewidth(0.6)

for t in AR["trend"]:
    lab = t["label"]
    run = "A" if "run A" in lab else "B"
    color = A_COL if run == "A" else B_COL
    x = np.asarray(t["x"], float) / MEGA
    if "threshold" in lab:
        trend.axhline(t["y"][0], color=INK2, ls="--", lw=1.0, zorder=2)
    elif "upper bound" in lab:
        trend.axvline(x[0], color=color, ls=":", lw=0.9, zorder=2)
    elif "criteria met" in lab:             # the extensions that met every criterion
        trend.plot(x, t["y"], ls="none", marker="o" if run == "A" else "s", ms=4.2,
                   mfc=color, mec="white", mew=0.6, zorder=5)
    else:
        trend.plot(x, t["y"], color=color, lw=1.0, marker="o" if run == "A" else "s",
                   ms=3.2, mfc="white", mec=color, mew=0.9, zorder=3)
trend.set_xscale("log")
trend.set_xlabel(r"gelation steps ($10^{6}$)")
trend.set_ylabel(AR["trend_ylabel"])
trend.set_xlim(AR["trend_xlim"][0] / MEGA, AR["trend_xlim"][1] / MEGA)
trend.set_ylim(*AR["trend_ylim"])
tag(trend, "(b)")

fig.legend(handles=[Line2D([], [], color=A_COL, lw=1.1, marker="o", ms=3.4,
                           mfc="white", label="run A, $N = 500$"),
                    Line2D([], [], color=B_COL, lw=1.1, marker="s", ms=3.4,
                           mfc="white", label="run B, $N = 3000$"),
                    Line2D([], [], ls="none", marker="o", ms=3.6, mfc=INK,
                           mec="white", label="all three criteria met"),
                    Line2D([], [], color=INK2, ls="--", lw=1.0,
                           label="arrest threshold, slope 0.35"),
                    Line2D([], [], color=INK2, ls=":", lw=1.0,
                           label="(a) slope 1, free diffusion")],
           loc="lower center", bbox_to_anchor=(0.54, 0.0), ncol=3, frameon=False,
           fontsize=7.2, handlelength=2.0, columnspacing=1.4)
fig.savefig("supp_figures/si_fig_bd_arrest.pdf")
fig.savefig("supp_figures/si_fig_bd_arrest.png", dpi=400)
print("wrote si_fig_bd_arrest")

# --- S19: percolation and the density profiles -------------------------------
PC, DP = d["percolation"], d["density"]
fig = plt.figure(figsize=(7.0, 4.6))
gs = fig.add_gridspec(3, 3, left=0.085, right=0.985, top=0.965, bottom=0.085,
                      hspace=0.55, wspace=0.18, height_ratios=[1.25, 1.0, 1.0])
top = fig.add_subplot(gs[0, :])
dress(top)
for i, run in enumerate(PC["runs"]):
    color = A_COL if "run A" in run["label"] else B_COL
    top.plot(np.asarray(run["x"], float) / MEGA, run["y"], color=color,
             ls="-" if i == 0 else "--", lw=1.1, zorder=3)
for m in PC["marks"]:
    top.plot(m["x"] / MEGA, m["y"], marker="o", ms=4, mfc=INK, mec="white", mew=0.6,
             zorder=5)
top.set_xlabel(r"gelation timestep ($10^{6}$ steps)")
top.set_ylabel("largest-cluster fraction")
top.set_xlim(-5, 310); top.set_ylim(-0.05, 1.1)
tag(top, "(a)", corner="bl")
# every onset happens in the first few million steps, so they get an inset
ins = top.inset_axes([0.17, 0.16, 0.27, 0.56])
for i, run in enumerate(PC["runs"]):
    color = A_COL if "run A" in run["label"] else B_COL
    x = np.asarray(run["x"], float) / MEGA
    y = np.asarray(run["y"], float)
    m = x <= 12
    ins.plot(x[m], y[m], color=color, ls="-" if i == 0 else "--", lw=1.0, zorder=3)
for m in PC["marks"]:
    ins.plot(m["x"] / MEGA, m["y"], marker="o", ms=3.4, mfc=INK, mec="white", mew=0.5,
             zorder=5)
dress(ins)
ins.set_xlim(-0.3, 12); ins.set_ylim(-0.05, 1.1)
ins.tick_params(labelsize=6, length=2, pad=1.5)
ins.set_title(r"first $1.2\times10^{7}$ steps", fontsize=6.5, pad=2)

top.legend(handles=[Line2D([], [], color=A_COL, lw=1.1, label="run A, $N = 500$"),
                    Line2D([], [], color=B_COL, lw=1.1, ls="--",
                           label="run B, $N = 3000$"),
                    Line2D([], [], ls="none", marker="o", ms=4, mfc=INK, mec="white",
                           label="first 1-D, 2-D and 3-D percolation")],
           loc="lower right", bbox_to_anchor=(1.0, 0.04), frameon=False, fontsize=7,
           handlelength=1.8, ncol=1, labelspacing=0.3)

for k, panel in enumerate(DP):
    ax = fig.add_subplot(gs[1 + k // 3, k % 3])
    dress(ax)
    color = A_COL if k < 3 else B_COL
    xs = [b["x"] for b in panel["bars"]]
    hs = [b["h"] for b in panel["bars"]]
    w = panel["bars"][0]["w"]
    ax.bar(xs, hs, width=w, color=color, edgecolor="white", lw=0.3, zorder=3)
    if panel["mean"] is not None:
        ax.axhline(panel["mean"], color=INK2, ls="--", lw=0.9, zorder=4)
    ax.set_xlim(*panel["xlim"]); ax.set_ylim(*panel["ylim"])
    ax.set_xlabel(panel["xlabel"].split("  ")[0] + r" ($\sigma$)", fontsize=7.5)
    if k % 3 == 0:
        ax.set_ylabel("colloids in slab", fontsize=7.5)
    tag(ax, f"({'bcdefg'[k]})")
fig.savefig("supp_figures/si_fig_bd_percolation.pdf")
fig.savefig("supp_figures/si_fig_bd_percolation.png", dpi=400)
print("wrote si_fig_bd_percolation")

# --- S20: the two renderings -------------------------------------------------
# The sheets the agent delivered hold four views each. They are cut apart, the
# box it drew is measured, and every cell is scaled and centered on that box, so
# the two runs are shown at one scale. The view names inside the panels are its
# own. No pixel is redrawn.
FLAT_SHARE, PERSP_SHARE, CELLPX = 0.80, 0.92, 1000
RUNS = [("A", r"run A, $N = 500$"), ("B", r"run B, $N = 3000$")]
VIEWS = ["front", "right", "top", "perspective"]


def quadrants(path):
    a = np.asarray(Image.open(path).convert("RGB"))
    h, w = a.shape[:2]
    my, mx = h // 2, w // 2
    return [a[:my, :mx], a[:my, mx:], a[my:, :mx], a[my:, mx:]]


def keep_render(a, thr=250, gap=3):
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
        a = np.swapaxes(a, 0, 1)
    return a


def box_rect(a, dark=95, frac=0.35):
    m = a.mean(axis=2) < dark
    H, W = m.shape
    rows = np.where(m.sum(axis=1) > frac * W)[0]
    cols = np.where(m.sum(axis=0) > frac * H)[0]
    if not len(rows) or not len(cols):
        return 0, H - 1, 0, W - 1
    return rows.min(), rows.max(), cols.min(), cols.max()


def to_common_scale(a, flat):
    """Scale and center a view so the box the agent drew is one size.

    The box is square, so its side is the longer of the two spans found: in a
    view where the particles cover one of its edges only the other span is
    right. The short direction is then centered on the view itself."""
    H, W = a.shape[:2]
    if flat:
        r0, r1, c0, c1 = box_rect(a)
        rows, cols = r1 - r0, c1 - c0
        side = max(rows, cols)
        cy = (r0 + r1) / 2 if rows > 0.95 * side else H / 2
        cx = (c0 + c1) / 2 if cols > 0.95 * side else W / 2
    else:
        side = max(H, W) - 1
        cy, cx = H / 2, W / 2
    f = CELLPX * (FLAT_SHARE if flat else PERSP_SHARE) / side
    im = Image.fromarray(a).resize((max(round(W * f), 1), max(round(H * f), 1)),
                                   Image.LANCZOS)
    a = np.asarray(im)
    cy, cx = cy * f, cx * f
    out = np.full((CELLPX, CELLPX, 3), 255, dtype=a.dtype)
    y0, x0 = int(round(cy - CELLPX / 2)), int(round(cx - CELLPX / 2))
    ys = slice(max(y0, 0), min(y0 + CELLPX, a.shape[0]))
    xs = slice(max(x0, 0), min(x0 + CELLPX, a.shape[1]))
    out[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0] = a[ys, xs]
    return out


cells = {run: [to_common_scale(keep_render(q), flat=i < 3)
               for i, q in enumerate(quadrants(f"supp_figures/bd_fig_render_{run}.png"))]
         for run, _ in RUNS}

LEFT, RIGHT, TOP, BOTTOM = 0.052, 0.998, 0.945, 0.006
CELLW = 7.0 * (RIGHT - LEFT) / 4
FIGH = 2 * CELLW / (TOP - BOTTOM)
fig = plt.figure(figsize=(7.0, FIGH))
gs = fig.add_gridspec(2, 4, left=LEFT, right=RIGHT, top=TOP, bottom=BOTTOM,
                      wspace=0.03, hspace=0.03)
for row, (run, label) in enumerate(RUNS):
    first = None
    for col in range(4):
        ax = fig.add_subplot(gs[row, col])
        ax.imshow(cells[run][col], interpolation="lanczos")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        if row == 0:
            ax.set_title(VIEWS[col], fontsize=8.5, color=INK, pad=3)
        if col == 0:
            first = ax
    box = first.get_position()
    fig.text(0.004, (box.y0 + box.y1) / 2, label, rotation=90, va="center",
             ha="left", fontsize=8.5)
fig.savefig("supp_figures/si_fig_bd_render.pdf")
fig.savefig("supp_figures/si_fig_bd_render.png", dpi=300)
print("wrote si_fig_bd_render")
