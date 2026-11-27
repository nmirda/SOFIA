"""Supplementary Figures S12-S17: the eleven diagnosis cases.

S12 cohort       the eight measurements that separate the cases
S13 temperature  kinetic temperature of each species against timestep
S14 energy       total potential energy against timestep
S15 msd          colloid mean squared displacement, late window
S16 gofr         radial distribution functions of the final frame
S17 poresize     pore size of the colloid phase, and its consistency check

Every number is the agent's own, captured by running its own figure scripts
unchanged and recording what they draw; see the header of
figure_scripts/data/si_gsd_series.json. Nothing is rescaled or refitted. Only
the drawing is common to the supplement: same type, same frames, the verdict
colors of the main text, no titles over the panels and no notes inside them.

Run from the repository root:  python figure_scripts/make_fig_si_gsd.py
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

INK, INK2, GRID = "#000000", "#52514e", "#e4e3df"
SOUND, ANOM, UNVER = "#1b9e6a", "#cf4420", "#d99000"
VC = {"SOUND": SOUND, "ANOMALOUS": ANOM, "UNVERIFIABLE": UNVER}
SECOND = "#6f6e6a"
DATA = "figure_scripts/data/si_gsd_series.json"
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
CASES = d["cases"]
VERDICT = d["verdict"]


def dress(ax):
    ax.grid(True, color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(length=2.5, pad=2, labelsize=7)


BOX = dict(fc="white", ec="none", alpha=0.82, pad=1.2)


def case_tag(ax, i):
    """Case number and verdict in the upper right, where the curves of these
    figures leave room; the box behind them covers the few panels whose data
    reaches that corner."""
    ax.text(0.965, 0.95, f"case {CASES[i]}", transform=ax.transAxes, ha="right",
            va="top", fontsize=7.5, fontweight="bold", zorder=6, bbox=BOX)
    ax.text(0.965, 0.80, VERDICT[i].lower(), transform=ax.transAxes, ha="right",
            va="top", fontsize=6.5, color=VC[VERDICT[i]], zorder=6, bbox=BOX)


def small_multiples(key, outname, xlabel, ylabel, second_label=None,
                    ref_label=None, share_y=True, xdiv=1.0, swap=False):
    """One panel per case. `swap` draws the agent's second series in the
    verdict color and its first in grey, which is what the temperature figure
    needs: it plots the solvent first, and the colloid is the discriminator."""
    rec = d[key]
    fig, axes = plt.subplots(3, 4, figsize=(7.0, 4.9), sharex=True,
                             sharey=share_y)
    fig.subplots_adjust(left=0.085, right=0.988, top=0.985, bottom=0.095,
                        wspace=0.12 if share_y else 0.38, hspace=0.14)
    for i in range(11):
        ax = axes.flat[i]
        dress(ax)
        c = rec["cases"][i]
        first, second = ("secondary", "primary") if swap else ("primary", "secondary")
        if c["ref_y"] is not None:
            ax.axhline(c["ref_y"], color=INK2, ls=":", lw=0.8, zorder=2)
        if c["ref_x"] is not None:
            ax.axvline(c["ref_x"], color=INK2, ls=":", lw=0.8, zorder=2)
        if c[second]:
            ax.plot(np.asarray(c[second]["x"], float) / xdiv,
                    c[second]["y"], color=SECOND, ls="--", lw=0.9, zorder=3)
        if c[first]:
            ax.plot(np.asarray(c[first]["x"], float) / xdiv,
                    c[first]["y"], color=VC[VERDICT[i]], lw=1.1, zorder=4)
        ax.set_xscale(rec["xscale"]); ax.set_yscale(rec["yscale"])
        if share_y:
            ax.set_ylim(*rec["ylim"])
        ax.set_xlim(rec["xlim"][0] / xdiv, rec["xlim"][1] / xdiv)
        case_tag(ax, i)
        if not share_y:
            ax.ticklabel_format(axis="y", style="sci", scilimits=(-2, 3))
            ax.yaxis.get_offset_text().set_fontsize(6)
    legend = axes.flat[11]
    legend.axis("off")
    handles = [Line2D([], [], color=VC[v], lw=1.4, label=v.lower())
               for v in ("SOUND", "ANOMALOUS", "UNVERIFIABLE")]
    if second_label:
        handles.append(Line2D([], [], color=SECOND, ls="--", lw=1.0, label=second_label))
    if ref_label:
        handles.append(Line2D([], [], color=INK2, ls=":", lw=0.8, label=ref_label))
    legend.legend(handles=handles, loc="center", frameon=False, fontsize=7,
                  handlelength=1.9, labelspacing=0.9)
    fig.supxlabel(xlabel, fontsize=8, y=0.012)
    fig.supylabel(ylabel, fontsize=8, x=0.012)
    fig.savefig(f"supp_figures/{outname}.pdf")
    fig.savefig(f"supp_figures/{outname}.png", dpi=400)
    print("wrote", outname)


small_multiples("temperature", "si_fig_gsd_temperature",
                r"timestep ($10^{6}$ steps)", r"kinetic temperature $k_BT$",
                second_label="solvent", ref_label=r"target $k_BT$ = 0.1",
                xdiv=MEGA, swap=True)
small_multiples("energy", "si_fig_gsd_energy",
                r"timestep ($10^{6}$ steps)", "total potential energy",
                share_y=False, xdiv=MEGA)
small_multiples("msd", "si_fig_gsd_msd", r"lag time (steps)",
                r"MSD ($\sigma^{2}$)", second_label="fitted slope")
small_multiples("gofr", "si_fig_gsd_gofr", r"$r$ (units of $R$)", r"$g(r)$",
                second_label="colloid-solvent", ref_label=r"$g(r) = 1$")

# --- S12 the cohort ----------------------------------------------------------
# short headings; what each panel measures is spelled out in the caption
HEADS = ["A. Force-field fingerprint", "B. Equipartition", "C. Integrator check",
         "D. Colloid dynamics", "E. Network at contact", "F. Solvent integrity",
         "G. Pressure", "H. Where the colloids bond"]
YLAB = {"closest solvent-solvent approach, final frame":
        "closest solvent-solvent approach",
        "overlapping colloid pairs, summed over frames":
        "overlapping colloid pairs",
        "largest-cluster fraction (final frame)": "largest-cluster fraction",
        "late-window MSD log-log slope": "late-window MSD slope",
        "frame-0 PE / cohort reference": "frame-0 PE / reference"}
P = d["cohort"]
fig, axes = plt.subplots(2, 4, figsize=(7.0, 4.4))
fig.subplots_adjust(left=0.075, right=0.988, top=0.915, bottom=0.135,
                    wspace=0.40, hspace=0.46)
for k, (ax, panel) in enumerate(zip(axes.flat, P)):
    dress(ax)
    ax.set_title(HEADS[k], fontsize=7.5, color=INK, pad=3, loc="left")
    for band in panel["bands"]:
        ax.axhspan(band["y0"], band["y1"],
                   color=SOUND if band["kind"] == "ok" else ANOM,
                   alpha=0.10, lw=0, zorder=1)
    for y in panel["hlines"]:
        if k < 7:
            ax.axhline(y, color=INK2, ls="--", lw=0.8, zorder=2)
    if panel["bars"]:
        for i, b in enumerate(panel["bars"]):
            ax.bar(b["x"], b["h"], width=0.72, color=VC[VERDICT[i]],
                   edgecolor="white", lw=0.4, zorder=3)
        ax.set_xticks(range(11))
        ax.set_xticklabels(CASES, fontsize=5.5)
        ax.set_xlim(-0.8, 10.8)
    else:                                   # panel H: one point per case
        for i, pt in enumerate(panel["points"]):
            ax.plot([0, pt["x"]], [pt["y"], pt["y"]], color=GRID, lw=0.8, zorder=1)
            ax.plot(pt["x"], pt["y"], marker="o", ms=4, color=VC[VERDICT[i]],
                    mec="white", mew=0.5, zorder=4)
        ax.set_yticks(range(11))
        ax.set_yticklabels(CASES[::-1], fontsize=5.5)
        ax.set_xlim(*panel["xlim"]); ax.set_ylim(*panel["ylim"])
        ax.set_xlabel("position of the first $g(r)$ peak ($R$)", fontsize=7)
    ax.set_yscale(panel["yscale"]) if panel["yscale"] != "linear" else None
    if panel["yscale"] == "linear" and panel["bars"]:
        ax.set_ylim(*panel["ylim"])
    ax.set_ylabel(YLAB.get(panel["ylabel"], panel["ylabel"]), fontsize=6.5)
    if k in (4, 5, 6):
        ax.set_xlabel("case", fontsize=7)
fig.legend(handles=[Patch(fc=VC[v], label=v.lower())
                    for v in ("SOUND", "ANOMALOUS", "UNVERIFIABLE")],
           loc="lower center", bbox_to_anchor=(0.54, 0.0), ncol=3, frameon=False,
           fontsize=7.5, handlelength=1.4, columnspacing=2.0)
fig.savefig("supp_figures/si_fig_gsd_cohort.pdf")
fig.savefig("supp_figures/si_fig_gsd_cohort.png", dpi=400)
print("wrote si_fig_gsd_cohort")

# --- S17 pore size -----------------------------------------------------------
PS = d["poresize"]
fig, (left, right) = plt.subplots(1, 2, figsize=(7.0, 2.7),
                                  gridspec_kw=dict(width_ratios=[1.6, 1.0]))
fig.subplots_adjust(left=0.085, right=0.985, top=0.955, bottom=0.265, wspace=0.26)
for ax in (left, right):
    dress(ax)
bars = PS["bars"]
per_case = max(1, len(bars) // 11)
for j, b in enumerate(bars):
    i = min(int(round(b["x"])), 10)
    left.bar(b["x"], b["h"], width=b["w"], color=VC[VERDICT[i]],
             alpha=1.0 if j % per_case == 0 else 0.45, edgecolor="white", lw=0.4,
             zorder=3)
left.set_xticks(range(11)); left.set_xticklabels(CASES, fontsize=7)
left.set_xlabel("case")
left.set_ylabel(PS["ylabel"], fontsize=7.5)
left.text(0.025, 0.95, "(a)", transform=left.transAxes, va="top", fontsize=8.5,
          fontweight="bold")
ck = PS["check"]
right.plot(ck["line"]["x"], ck["line"]["y"], color=INK2, ls="--", lw=0.9, zorder=2)
for i, (x, y) in enumerate(zip(ck["x"], ck["y"])):
    right.plot(x, y, marker="o", ms=4.5, color=VC[VERDICT[i]], mec="white", mew=0.5,
               zorder=4)
right.set_xlabel(ck["xlabel"], fontsize=7.5)
right.set_ylabel(ck["ylabel"], fontsize=7.5)
right.text(0.975, 0.06, "(b)", transform=right.transAxes, ha="right", va="bottom",
           fontsize=8.5, fontweight="bold")
fig.legend(handles=[Patch(fc=VC[v], label=v.lower())
                    for v in ("SOUND", "ANOMALOUS", "UNVERIFIABLE")]
                   + [Patch(fc="#8a8a86", label="(a) mean pore radius"),
                      Patch(fc="#8a8a86", alpha=0.45, label="(a) 95th percentile")],
           loc="lower center", bbox_to_anchor=(0.54, 0.0), ncol=5, frameon=False,
           fontsize=7.2, handlelength=1.4, columnspacing=1.6)
fig.savefig("supp_figures/si_fig_gsd_pore.pdf")
fig.savefig("supp_figures/si_fig_gsd_pore.png", dpi=400)
print("wrote si_fig_gsd_pore")
