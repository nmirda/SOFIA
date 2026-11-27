"""Supplementary Figure S7: network formation in the explicit-solvent DPD run.

(a) mean colloid coordination number against gelation timestep, against the
    random-placement expectation and the attraction-off run.
(b) fraction of colloids in the largest cluster, with the agent's own
    percolation onsets and its sustained three-dimensional window.

Both series are the agent's own, read from the analysis its own scripts wrote;
see the header of figure_scripts/data/si_dpd_series.json. Nothing is rescaled
or refitted. Only the drawing is ours, and it follows the other supplementary
figures: same type, same colors, same marker shapes for the percolation
onsets, no titles.

Run from the repository root:  python figure_scripts/make_fig_si_dpd.py
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

INK, GRID = "#000000", "#e4e3df"
GEL, EQ, REF = "#2a78d6", "#eb6834", "#7a7a76"
MARK, BAND = "#1a1a1a", "#2a78d6"
SHAPES = {1: "o", 2: "s", 3: "^"}
DATA = "figure_scripts/data/si_dpd_series.json"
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
x = np.asarray(d["step"], float) / MEGA
Z = np.asarray(d["mean_coordination"], float)
F = np.asarray(d["largest_cluster_fraction"], float)
onsets = {int(k): v for k, v in d["first_perc_steps"].items() if v is not None}

fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.95))
fig.subplots_adjust(left=0.085, right=0.985, top=0.965, bottom=0.30, wspace=0.26)

for ax in (a, b):
    ax.grid(True, color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(length=2.5, pad=2)
    ax.set_xlabel(r"gelation timestep ($10^{6}$ steps)")
    ax.set_xlim(-0.03, x.max() * 1.06)


def tag(ax, text):
    ax.text(0.025, 0.955, text, transform=ax.transAxes, ha="left", va="top",
            fontsize=8.5, fontweight="bold", zorder=6,
            bbox=dict(fc="white", ec="none", alpha=0.85, pad=1.2))


# --- (a) coordination ---------------------------------------------------------
a.axhline(d["Z_random_expectation"], color=REF, ls=":", lw=1.1, zorder=2)
a.axhline(d["Z_equilibrium_final"], color=EQ, ls="--", lw=1.2, zorder=2)
if 3 in onsets:
    a.axvline(onsets[3] / MEGA, color=MARK, ls="-.", lw=0.9, zorder=2)
a.plot(x, Z, color=GEL, lw=1.4, zorder=4)
a.set_ylabel(r"mean colloid coordination number $Z$")
a.set_ylim(-0.35, 7.0)
tag(a, "(a)")

# --- (b) percolation ----------------------------------------------------------
if d["sustained_3d_start_step"] is not None:
    b.axvspan(d["sustained_3d_start_step"] / MEGA, x.max(), color=BAND, alpha=0.13,
              lw=0, zorder=1)
b.plot(x, F, color=GEL, lw=1.4, zorder=3)
# the two- and three-direction onsets fall on the same step in this run, so
# the square is drawn open and the triangle sits inside it
STYLE = {1: dict(ms=5.5, mfc=MARK, mec="white", mew=0.7),
         2: dict(ms=9.0, mfc="none", mec=MARK, mew=1.1),
         3: dict(ms=4.5, mfc=MARK, mec=MARK, mew=0.6)}
for k in (2, 3, 1):
    if k in onsets:
        i = int(np.argmin(np.abs(np.asarray(d["step"], float) - onsets[k])))
        b.plot(x[i], F[i], ls="none", marker=SHAPES[k], zorder=5 + k, **STYLE[k])
b.set_ylabel("fraction of colloids in the largest cluster")
b.set_ylim(-0.05, 1.13)
tag(b, "(b)")

fig.legend(handles=[Line2D([], [], color=GEL, lw=1.4, label="gel run"),
                    Line2D([], [], color=EQ, lw=1.2, ls="--",
                           label=r"attraction-off run, final $Z$"),
                    Line2D([], [], color=REF, lw=1.1, ls=":",
                           label="random-placement expectation"),
                    Line2D([], [], color=MARK, lw=0.9, ls="-.",
                           label="3-D percolation onset"),
                    Line2D([], [], ls="none", marker="o", ms=5, mfc=MARK, mec="white",
                           label="1-D onset"),
                    Line2D([], [], ls="none", marker="s", ms=6, mfc="none", mec=MARK,
                           mew=1.1, label="2-D onset"),
                    Line2D([], [], ls="none", marker="^", ms=5, mfc=MARK, mec="white",
                           label="3-D onset"),
                    Patch(fc=BAND, alpha=0.13, label="sustained 3-D window")],
           loc="lower center", bbox_to_anchor=(0.54, 0.0), ncol=4, frameon=False,
           fontsize=7.5, handlelength=1.9, columnspacing=1.6, handletextpad=0.5)

fig.savefig("supp_figures/si_fig_dpd_series.pdf")
fig.savefig("supp_figures/si_fig_dpd_series.png", dpi=400)
print("wrote supp_figures/si_fig_dpd_series.pdf/.png")


# =============================================================================
# S8: thermodynamic traces, one row per stage
# =============================================================================
TH = d["thermo"]
ALL, COL, SOL, PEC = "#1a1a1a", "#eb6834", "#8fc1ee", "#1baf7a"

fig, axes = plt.subplots(2, 2, figsize=(7.0, 4.4))
fig.subplots_adjust(left=0.095, right=0.985, top=0.945, bottom=0.195,
                    wspace=0.27, hspace=0.36)
for row, (run, stage) in enumerate((("equilibrium", "equilibration stage"),
                                    ("gel", "gelation stage"))):
    t = TH[run]
    x = np.asarray(t["step"], float) / MEGA
    kt, pe = axes[row]
    for ax in (kt, pe):
        ax.grid(True, color=GRID, lw=0.6, zorder=0)
        ax.set_axisbelow(True)
        ax.tick_params(length=2.5, pad=2)
        ax.set_xlim(-0.01, x.max() * 1.02)
        ax.set_xlabel(r"timestep ($10^{6}$ steps)")
    kt.axhline(TH["kT_target"], color=REF, ls="--", lw=1.0, zorder=2)
    kt.plot(x, t["kT_solvent"], color=SOL, lw=1.6, zorder=3)
    kt.plot(x, t["kT_all"], color=ALL, lw=0.7, zorder=4)
    kt.plot(x, t["kT_colloid"], color=COL, lw=0.7, alpha=0.85, zorder=5)
    kt.set_ylim(0.070, 0.130)
    kt.set_ylabel(r"kinetic temperature $k_BT$")
    pe.plot(x, t["PE"], color=PEC, lw=1.2, zorder=3)
    pe.set_ylabel(r"potential energy $U$")
    tag(kt, f"({'ac'[row]}) {stage}")
    tag(pe, f"({'bd'[row]}) {stage}")
fig.legend(handles=[Line2D([], [], color=ALL, lw=1.1, label="all particles"),
                    Line2D([], [], color=COL, lw=1.1, label="colloids only"),
                    Line2D([], [], color=SOL, lw=1.6, label="solvent only"),
                    Line2D([], [], color=REF, lw=1.0, ls="--", label=r"target $k_BT$"),
                    Line2D([], [], color=PEC, lw=1.2, label="total potential energy")],
           loc="lower center", bbox_to_anchor=(0.54, 0.0), ncol=5, frameon=False,
           fontsize=7.5, handlelength=1.9, columnspacing=1.5, handletextpad=0.5)
fig.savefig("supp_figures/si_fig_dpd_thermo.pdf")
fig.savefig("supp_figures/si_fig_dpd_thermo.png", dpi=400)
print("wrote supp_figures/si_fig_dpd_thermo.pdf/.png")

# =============================================================================
# S9: interpenetrating colloid pairs
# =============================================================================
OV = d["overlap"]
fig, (full, zoom) = plt.subplots(1, 2, figsize=(7.0, 2.6))
fig.subplots_adjust(left=0.085, right=0.985, top=0.955, bottom=0.30, wspace=0.24)
for ax in (full, zoom):
    ax.grid(True, color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(length=2.5, pad=2)
    ax.set_ylabel("overlapping colloid pairs")
for run, color, style in (("equilibrium", EQ, "--"), ("gel", GEL, "-")):
    st = np.asarray(OV[run]["step"], float)
    y = np.asarray(OV[run]["pairs"], float)
    full.plot(st / MEGA, y, color=color, ls=style, lw=1.3, zorder=3)
    m = st <= 20000
    zoom.plot(st[m], y[m], color=color, ls=style, lw=1.3, marker="o", ms=3,
              mec="white", mew=0.5, zorder=3)
full.set_xlabel(r"timestep ($10^{6}$ steps)")
full.set_xlim(-0.02, 1.96); full.set_ylim(-10, 230)
zoom.set_xlabel("timestep (steps)")
zoom.set_xlim(-600, 20600); zoom.set_ylim(-10, 230)
tag(full, "(a) both stages, whole run")
tag(zoom, "(b) first 20,000 steps")
fig.legend(handles=[Line2D([], [], color=EQ, lw=1.3, ls="--",
                           label="equilibration stage, attraction off"),
                    Line2D([], [], color=GEL, lw=1.3, label="gelation stage")],
           loc="lower center", bbox_to_anchor=(0.54, 0.0), ncol=2, frameon=False,
           fontsize=7.5, handlelength=2.2, columnspacing=2.0)
fig.savefig("supp_figures/si_fig_dpd_overlap.pdf")
fig.savefig("supp_figures/si_fig_dpd_overlap.png", dpi=400)
print("wrote supp_figures/si_fig_dpd_overlap.pdf/.png")

# =============================================================================
# S10: pore-size distribution of the final gelation frame
# =============================================================================
PS = d["poresize"]
r = PS["reduced"]
TQ, BG = "#2a78d6", "#cf4420"
GREYS = {"mean": "#1a1a1a", "median": "#6b6b6b", "p95": "#a6a6a2"}
fig, (p0, p1, p2) = plt.subplots(1, 3, figsize=(7.0, 2.7))
fig.subplots_adjust(left=0.075, right=0.985, top=0.955, bottom=0.315, wspace=0.34)
for ax in (p0, p1, p2):
    ax.grid(True, color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(length=2.5, pad=2)

ctr = np.asarray(r["bin_centers"], float)
for key, color in (("torquato", TQ), ("bg", BG)):
    y = np.asarray(r[key]["density"], float)
    p0.step(ctr, y, where="mid", color=color, lw=1.1, zorder=3)
    p0.fill_between(ctr, y, step="mid", color=color, alpha=0.18, lw=0, zorder=2)
    p0.axvline(r[key]["mean"], color=color, ls="--", lw=0.9, alpha=0.9, zorder=4)
p0.set_xlim(0, r["hi"]); p0.set_ylim(0, None)
p0.set_xlabel("pore radius (units of $R$)")
p0.set_ylabel("probability density")
tag(p0, "(a)")

for key, color in (("torquato", TQ), ("bg", BG)):
    p1.plot(r[key]["ccdf_x"], r[key]["ccdf_y"], color=color, lw=1.3, zorder=3)
    for q, lvl in (("median", 0.5), ("p95", 0.05)):
        p1.plot([r[key][q]], [lvl], marker="o", ms=3.5, color=color, mec="white",
                mew=0.6, zorder=5)
p1.set_xlim(0, r["hi"]); p1.set_ylim(0, 1.04)
p1.set_xlabel("pore radius $s$ (units of $R$)")
p1.set_ylabel(r"$F(s)$, void fraction with radius $\geq s$")
tag(p1, "(b)")

cg = PS["convergence_grid"]
h = np.array([c["h"] for c in cg], float)
for key, mk in (("mean", "o"), ("median", "s"), ("p95", "^")):
    color = GREYS[key]
    lo = np.array([c["bg"][key] for c in cg], float)
    up = np.array([c["bg_upper_bound"][key] for c in cg], float)
    p2.plot(h, lo, marker=mk, ms=3.5, color=color, lw=1.1, mec="white", mew=0.5, zorder=4)
    p2.fill_between(h, lo, up, color=color, alpha=0.18, lw=0, zorder=2)
    p2.axhline(PS["torquato"][key], color=color, ls=":", lw=1.0, zorder=3)
p2.invert_xaxis()
p2.set_xlabel("candidate-grid spacing $h$ (units of $R$)")
p2.set_ylabel("pore radius")
tag(p2, "(c)")

fig.legend(handles=[Line2D([], [], color=TQ, lw=1.3, label=r"Torquato $\delta$"),
                    Line2D([], [], color=BG, lw=1.3,
                           label=r"Bhattacharya-Gubbins $r_{BG}$"),
                    Line2D([], [], color="#8a8a86", lw=0.9, ls="--",
                           label="(a) distribution mean"),
                    Line2D([], [], ls="none", marker="o", ms=4, mfc="#8a8a86",
                           mec="white", label="(b) median and 95th percentile"),
                    Line2D([], [], color=GREYS["mean"], lw=1.1, marker="o", ms=4,
                           mec="white",
                           label=r"(c) $r_{BG}$ mean (o), median (s), p95 (^)"),
                    Line2D([], [], color=GREYS["median"], lw=1.0, ls=":",
                           label=r"(c) the matching $\delta$ value")],
           loc="lower center", bbox_to_anchor=(0.54, 0.0), ncol=3, frameon=False,
           fontsize=7.2, handlelength=1.9, columnspacing=1.4, handletextpad=0.5)
fig.savefig("supp_figures/si_fig_dpd_pore.pdf")
fig.savefig("supp_figures/si_fig_dpd_pore.png", dpi=400)
print("wrote supp_figures/si_fig_dpd_pore.pdf/.png")

# =============================================================================
# S11: late-window colloid mean squared displacement
# =============================================================================
LM = d["late_msd"]
fig, ax = plt.subplots(figsize=(5.0, 3.0))
fig.subplots_adjust(left=0.135, right=0.975, top=0.965, bottom=0.275)
ax.grid(True, which="major", color=GRID, lw=0.6, zorder=0)
ax.set_axisbelow(True)
ax.tick_params(length=2.5, pad=2)
WIN = (("equilibrium_late", EQ, "--", "equilibrium run"),
       ("gel_early", "#1baf7a", "-.", "gel, early window"),
       ("gel_late", GEL, "-", "gel, late window"))
for key, color, style, _ in WIN:
    lag = np.asarray(LM[key]["lag_time"], float)
    msd = np.asarray(LM[key]["msd"], float)
    keep = (lag > 0) & (msd > 0)
    ax.loglog(lag[keep], msd[keep], ls=style, color=color, lw=1.4, zorder=3)
ax.set_xlabel(r"lag time ($\tau$)")
ax.set_ylabel(r"MSD ($\sigma^{2}$)")
fig.legend(handles=[Line2D([], [], color=c, ls=s, lw=1.4, label=lab)
                    for _, c, s, lab in WIN],
           loc="lower center", bbox_to_anchor=(0.56, 0.0), ncol=3, frameon=False,
           fontsize=7.5, handlelength=2.0, columnspacing=1.4)
fig.savefig("supp_figures/si_fig_dpd_msd.pdf")
fig.savefig("supp_figures/si_fig_dpd_msd.png", dpi=400)
print("wrote supp_figures/si_fig_dpd_msd.pdf/.png")
