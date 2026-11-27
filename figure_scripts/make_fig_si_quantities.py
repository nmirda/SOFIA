"""Supplementary Figures S2-S5: the four agents' quantities, one format each.

S2 thermo       kinetic temperature and potential energy against timestep
S3 structure    largest-cluster fraction and mean coordination number
S4 clusters     final-frame cluster-size distribution
S5 percolation  largest-cluster fraction with each agent's percolation onsets

Every series is the agent's own and is unchanged; see the header of
figure_scripts/data/si_agent_series.json for where each one came from. Only the
drawing is common: same panel size, same axes, same limits, same colors, the
same solid black frame and Arial type. Timesteps are shown in
units of 10^6 steps, which rescales the axis, not the data.

Run from the repository root:  python figure_scripts/make_fig_si_quantities.py
"""
import json
from collections import Counter

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

INK, GRID = "#000000", "#e4e3df"
GEL, EQ = "#2a78d6", "#eb6834"
MARK, BAND = "#1a1a1a", "#2a78d6"
DATA = "figure_scripts/data/si_agent_series.json"
ORDER = ["opus5", "sonnet5", "gemini", "gpt56"]
LETTERS = "abcdefgh"
MEGA = 1e6

plt.rcParams.update({"font.size": 8, "axes.edgecolor": INK, "axes.labelcolor": INK,
                     "xtick.color": INK, "ytick.color": INK, "axes.linewidth": 0.8,
                     "xtick.labelcolor": INK, "ytick.labelcolor": INK, "text.color": INK,
                     "font.family": "sans-serif",
                     "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
                     "mathtext.fontset": "custom", "mathtext.rm": "Arial",
                     "mathtext.it": "Arial:italic", "mathtext.bf": "Arial:bold",
                     "pdf.fonttype": 42})

d = json.load(open(DATA))


def xy(agent, quantity, run, xscale=1.0):
    c = d[agent][quantity][run]
    x = np.array([np.nan if v is None else v for v in c["x"]], float) / xscale
    y = np.array([np.nan if v is None else v for v in c["y"]], float)
    return x, y


def dress(ax):
    ax.grid(True, color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(length=2.5, pad=2)


CORNERS = {"tl": (0.025, 0.955, "left", "top"),
           "tr": (0.975, 0.955, "right", "top"),
           "br": (0.975, 0.045, "right", "bottom")}


def tag(ax, i, text=None, corner="tl"):
    x, y, ha, va = CORNERS[corner]
    ax.text(x, y, f"({LETTERS[i]})" + (f" {text}" if text else ""),
            transform=ax.transAxes, ha=ha, va=va, fontsize=8.5,
            fontweight="bold", zorder=6,
            bbox=dict(fc="white", ec="none", alpha=0.85, pad=1.2))


def limits(quantity, run_pair=("gel", "equilibrium"), pad=0.06, xscale=1.0):
    """One pair of y limits for a whole column, from the pooled data.

    The outer half-percent is left out, so that a single start-up frame (the
    first equilibrium frame of GPT-5.6-terra's run is written before the
    thermostat has acted, at k_BT = 0) cannot flatten the band every other
    frame sits in. Such a point is drawn, it simply runs off the panel."""
    lo = min(np.nanpercentile(xy(a, quantity, r, xscale)[1], 0.5)
             for a in ORDER for r in run_pair)
    hi = max(np.nanpercentile(xy(a, quantity, r, xscale)[1], 99.5)
             for a in ORDER for r in run_pair)
    m = (hi - lo) * pad
    return lo - m, hi + m


def two_column(quantity_left, quantity_right, ylabels, outname, legend_labels):
    """Four agent rows, two quantity columns, one common pair of y limits each."""
    fig, axes = plt.subplots(4, 2, figsize=(7.0, 7.6))
    fig.subplots_adjust(left=0.135, right=0.985, top=0.945, bottom=0.075,
                        wspace=0.23, hspace=0.26)
    yl = [limits(quantity_left), limits(quantity_right)]
    for row, agent in enumerate(ORDER):
        for col, quantity in enumerate((quantity_left, quantity_right)):
            ax = axes[row, col]
            dress(ax)
            x, y = xy(agent, quantity, "equilibrium", MEGA)
            ax.plot(x, y, ls="--", color=EQ, lw=1.1, zorder=3)
            x, y = xy(agent, quantity, "gel", MEGA)
            ax.plot(x, y, ls="-", color=GEL, lw=1.1, zorder=4)
            ax.set_ylim(*yl[col])
            tag(ax, row * 2 + col)
            if row == 3:
                ax.set_xlabel(r"timestep ($10^{6}$ steps)")
        # the agent's name once, at the left edge of its row
        box = axes[row, 0].get_position()
        fig.text(0.012, (box.y0 + box.y1) / 2, d[agent]["label"], rotation=90,
                 va="center", ha="left", fontsize=9)
    for col in (0, 1):
        box0, box1 = axes[0, col].get_position(), axes[3, col].get_position()
        fig.text(box0.x0 - 0.072, (box0.y1 + box1.y0) / 2, ylabels[col], rotation=90,
                 va="center", ha="center", fontsize=8.5)
    fig.legend(handles=[Line2D([], [], color=GEL, lw=1.4, label=legend_labels[0]),
                        Line2D([], [], color=EQ, lw=1.2, ls="--", label=legend_labels[1])],
               loc="upper center", bbox_to_anchor=(0.56, 1.0), ncol=2, frameon=False,
               fontsize=8, handlelength=2.4, columnspacing=2.0)
    fig.savefig(f"supp_figures/{outname}.pdf")
    fig.savefig(f"supp_figures/{outname}.png", dpi=400)
    print("wrote", outname)


# --- S2 and S3 ---------------------------------------------------------------
two_column("kT", "PE",
           [r"kinetic temperature $k_BT$", r"potential energy $U$"],
           "si_fig_thermo", ["gel run", "equilibrium run, attraction off"])
two_column("lcc", "Z",
           ["largest-cluster fraction", r"mean coordination number $Z$"],
           "si_fig_structure", ["gel run", "equilibrium run, attraction off"])

# --- S4 cluster-size distribution --------------------------------------------
fig, axes = plt.subplots(2, 2, figsize=(7.0, 4.9), sharex=True, sharey=True)
fig.subplots_adjust(left=0.085, right=0.985, top=0.945, bottom=0.165,
                    wspace=0.08, hspace=0.20)
for i, (ax, agent) in enumerate(zip(axes.ravel(), ORDER)):
    dress(ax)
    for run, color, marker in (("equilibrium", EQ, "s"), ("gel", GEL, "o")):
        c = Counter(d[agent]["clusters"][run])
        s = np.array(sorted(c), float)
        n = np.array([c[int(v)] for v in s], float)
        ax.plot(s, n, ls="none", marker=marker, ms=4.5, mfc=color, mec="white",
                mew=0.6, zorder=3 if run == "equilibrium" else 4)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(0.6, 1300); ax.set_ylim(0.5, 1800)
    tag(ax, i, d[agent]["label"], corner="tr")
for ax in axes[1, :]:
    ax.set_xlabel("cluster size (particles)")
for ax in axes[:, 0]:
    ax.set_ylabel("number of clusters")
fig.legend(handles=[Line2D([], [], ls="none", marker="o", ms=5, mfc=GEL, mec="white",
                           label="gel run, final frame"),
                    Line2D([], [], ls="none", marker="s", ms=5, mfc=EQ, mec="white",
                           label="equilibrium run, final frame")],
           loc="lower center", bbox_to_anchor=(0.54, 0.005), ncol=2, frameon=False,
           fontsize=8, handlelength=1.6, columnspacing=2.0)
fig.savefig("supp_figures/si_fig_clusters.pdf")
fig.savefig("supp_figures/si_fig_clusters.png", dpi=400)
print("wrote si_fig_clusters")

# --- S5 percolation ----------------------------------------------------------
SHAPES = {1: "o", 2: "s", 3: "^"}
fig, axes = plt.subplots(2, 2, figsize=(7.0, 4.9))
fig.subplots_adjust(left=0.085, right=0.985, top=0.945, bottom=0.175,
                    wspace=0.14, hspace=0.26)
for i, (ax, agent) in enumerate(zip(axes.ravel(), ORDER)):
    dress(ax)
    p = d[agent]["percolation"]
    x = np.array(p["curve"]["x"], float) / MEGA
    y = np.array(p["curve"]["y"], float)
    if p["sustained"]:
        ax.axvspan(p["sustained"][0] / MEGA, p["sustained"][1] / MEGA, color=BAND,
                   alpha=0.13, lw=0, zorder=1)
    ax.plot(x, y, color=GEL, lw=1.2, zorder=3)
    for k in (1, 2, 3):
        o = p["onsets"].get(str(k))
        if o:
            ax.plot(o["x"][0] / MEGA, o["y"][0], ls="none", marker=SHAPES[k], ms=5.5,
                    mfc=MARK, mec="white", mew=0.7, zorder=5)
    ax.set_xlim(x.min(), x.max()); ax.set_ylim(-0.04, 1.1)
    ax.set_xlabel(r"timestep ($10^{6}$ steps)")
    ax.set_ylabel("largest-cluster fraction")
    tag(ax, i, d[agent]["label"], corner="br")
fig.legend(handles=[Line2D([], [], color=GEL, lw=1.4, label="largest cluster"),
                    Line2D([], [], ls="none", marker="o", ms=5, mfc=MARK, mec="white",
                           label="1D onset"),
                    Line2D([], [], ls="none", marker="s", ms=5, mfc=MARK, mec="white",
                           label="2D onset"),
                    Line2D([], [], ls="none", marker="^", ms=5, mfc=MARK, mec="white",
                           label="3D onset"),
                    Patch(fc=BAND, alpha=0.13, label="sustained 3D window")],
           loc="lower center", bbox_to_anchor=(0.54, 0.005), ncol=5, frameon=False,
           fontsize=8, handlelength=1.6, columnspacing=1.4)
fig.savefig("supp_figures/si_fig_percolation.pdf")
fig.savefig("supp_figures/si_fig_percolation.png", dpi=400)
print("wrote si_fig_percolation")
