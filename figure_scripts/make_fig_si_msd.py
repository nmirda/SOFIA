"""Supplementary Figure S1: the four agents' mean squared displacement, one format.

Each panel holds one agent's own curves, unchanged: the gel run and the
attraction-off equilibrium run, as that agent computed them. Only the drawing
is common to all four, so the panels can be compared directly: same size, same
axes, same limits, same colors, same Arial type as the other figures.

The curves come from figure_scripts/data/si_msd_curves.json; the header of that
file says where each one was taken from. Nothing is rescaled or refitted here.

Run from the repository root:  python figure_scripts/make_fig_si_msd.py
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

INK, INK2, GRID = "#000000", "#52514e", "#e4e3df"
GEL, EQ = "#2a78d6", "#eb6834"
DATA = "figure_scripts/data/si_msd_curves.json"
ORDER = ["opus5", "sonnet5", "gemini", "gpt56"]
TAGS = ["(a)", "(b)", "(c)", "(d)"]

plt.rcParams.update({"font.size": 8, "axes.edgecolor": INK, "axes.labelcolor": INK,
                     "xtick.color": INK, "ytick.color": INK, "axes.linewidth": 0.8,
                     "xtick.labelcolor": INK, "ytick.labelcolor": INK, "text.color": INK,
                     "font.family": "sans-serif",
                     "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
                     "mathtext.fontset": "custom", "mathtext.rm": "Arial",
                     "mathtext.it": "Arial:italic", "mathtext.bf": "Arial:bold",
                     "pdf.fonttype": 42})

d = json.load(open(DATA))


def curve(agent, run):
    c = d[agent][run]
    x = np.asarray(c["lag_time"], float)
    y = np.asarray(c["msd"], float)
    keep = (x > 0) & (y > 0)          # log axes: the lag-0 point and the few
    return x[keep], y[keep]           # sub-noise negatives cannot be drawn


# one pair of limits for all four panels, from the data itself
xs = np.concatenate([curve(a, r)[0] for a in ORDER for r in ("gel", "equilibrium")])
ys = np.concatenate([curve(a, r)[1] for a in ORDER for r in ("gel", "equilibrium")])
XL = (xs.min() / 2.0, xs.max() * 2.0)
YL = (ys.min() / 2.5, ys.max() * 2.5)

fig, axes = plt.subplots(2, 2, figsize=(7.0, 4.9), sharex=True, sharey=True)
fig.subplots_adjust(left=0.082, right=0.985, top=0.945, bottom=0.145,
                    wspace=0.08, hspace=0.19)

for ax, agent, tag in zip(axes.ravel(), ORDER, TAGS):
    ax.grid(True, which="major", color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    x, y = curve(agent, "equilibrium")
    ax.loglog(x, y, ls="--", color=EQ, lw=1.4, zorder=3)
    x, y = curve(agent, "gel")
    ax.loglog(x, y, ls="-", color=GEL, lw=1.6, zorder=4)
    ax.set_xlim(*XL); ax.set_ylim(*YL)
    ax.tick_params(length=2.5, pad=2)
    ax.set_title(f"{tag} {d[agent]['label']}", loc="left", fontsize=8.5, pad=3,
                 color=INK)

for ax in axes[1, :]:
    ax.set_xlabel(r"lag time ($\tau$)")
for ax in axes[:, 0]:
    ax.set_ylabel(r"MSD ($\sigma^{2}$)")

fig.legend(handles=[Line2D([], [], color=GEL, lw=1.6, label="gel run"),
                    Line2D([], [], color=EQ, lw=1.4, ls="--",
                           label="equilibrium run, attraction off")],
           loc="lower center", bbox_to_anchor=(0.54, 0.005), ncol=2, frameon=False,
           fontsize=8, handlelength=2.4, columnspacing=2.0)

fig.savefig("supp_figures/si_fig_msd.pdf")
fig.savefig("supp_figures/si_fig_msd.png", dpi=400)
print("wrote supp_figures/si_fig_msd.pdf/.png   x", XL, " y", YL)
