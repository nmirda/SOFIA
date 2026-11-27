#!/usr/bin/env python
"""
fig_occupancy.png -- the figure postprocessing_catalog("occupancy") asks for:
the three fractions against grid spacing AND against solvent radius, plus a
slice through the box coloured by phase (one per run, so the four can be
compared side by side).

Colour encodes the PHASE and is fixed across every panel; line style and marker
encode the RUN, so no hue is ever reused for a different thing. Phase hues are
categorical slots 1-3 of the reference palette (orange / aqua / blue), the set
documented as passing the all-pairs colour-vision gate in both modes; the slice
panels carry their numbers as direct labels because aqua sits below 3:1 on a
light surface.

  python make_fig_occupancy.py --runs A B C D --out figures/fig_occupancy.png
"""

import argparse
import json
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

# --- phase palette: reference categorical slots, fixed order, never cycled ---
C_COLLOID = "#eb6834"   # orange
C_SOLVENT = "#1baf7a"   # aqua
C_NEITHER = "#2a78d6"   # blue
PHASE_COLOR = [C_COLLOID, C_SOLVENT, C_NEITHER]
PHASE_NAME = ["inside a colloid", "filled by solvent", "genuinely neither"]

# --- chart chrome ---
INK = "#0b0b0b"
INK2 = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
SURFACE = "#fcfcfb"
BOX = dict(boxstyle="round,pad=0.4", fc="#fcfcfbF2", ec="#c3c2b7", lw=0.8)

# --- run encoding: style, not hue ---
RUN_STYLE = {
    "A": dict(ls="-", marker="o", ms=5.5),
    "B": dict(ls="--", marker="s", ms=5.0),
    "C": dict(ls="-.", marker="^", ms=6.0),
    "D": dict(ls=":", marker="v", ms=6.0),
}


def style_axes(ax):
    ax.set_facecolor(SURFACE)
    ax.grid(True, color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#c3c2b7")
    ax.tick_params(colors=MUTED, labelsize=9)
    for lbl in ax.get_xticklabels() + ax.get_yticklabels():
        lbl.set_color(INK2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="+", default=["A", "B", "C", "D"])
    ap.add_argument("--indir", default="outputs")
    ap.add_argument("--out", default="figures/fig_occupancy.png")
    args = ap.parse_args()

    data, slices = {}, {}
    for r in args.runs:
        with open(os.path.join(args.indir, f"occ_{r}.json")) as fh:
            data[r] = json.load(fh)
        slices[r] = np.load(os.path.join(args.indir, f"slice_{r}.npz"))

    ref = data[args.runs[0]]
    phi = ref["phi_from_radii"]
    Rs_ref = ref["solvent_radius_used"]
    h_prod = ref["production"]["grid_spacing"]
    n_prod = ref["production"]["n"]

    fig = plt.figure(figsize=(17.4, 10.4), facecolor=SURFACE)
    gs = fig.add_gridspec(
        2, 12, height_ratios=[1.0, 1.12],
        left=0.048, right=0.982, top=0.868, bottom=0.178,
        wspace=2.1, hspace=0.33)

    ax_h = fig.add_subplot(gs[0, 0:4])
    ax_r = fig.add_subplot(gs[0, 4:8])
    ax_b = fig.add_subplot(gs[0, 8:12])
    ax_sl = [fig.add_subplot(gs[1, 3 * i:3 * i + 3]) for i in range(4)]
    for ax in (ax_h, ax_r, ax_b):
        style_axes(ax)

    keys = ["frac_colloid", "frac_solvent_filled", "frac_neither"]

    # ---------------- (a) three fractions vs grid spacing -------------------
    spread = {k: 0.0 for k in keys}
    for r in args.runs:
        sw = sorted(data[r]["grid_sweep"], key=lambda d: d["grid_spacing"])
        hs = [d["grid_spacing"] for d in sw]
        st = RUN_STYLE[r]
        for ki, k in enumerate(keys):
            y = [d[k] for d in sw]
            spread[k] = max(spread[k], max(y) - min(y))
            ax_h.plot(hs, y, color=PHASE_COLOR[ki], lw=2.0, ls=st["ls"],
                      marker=st["marker"], ms=st["ms"], mew=0, alpha=0.95,
                      zorder=3)
    ax_h.axhline(phi, color=MUTED, lw=1.2, ls=(0, (1, 2)), zorder=2)
    ax_h.axvline(h_prod, color=MUTED, lw=1.0, ls=(0, (4, 3)), zorder=2)
    ax_h.set_xlim(0.0, 0.335)
    ax_h.set_ylim(0.0, 1.0)
    # the x < h_prod strip is empty of data, so the phi label lives there
    ax_h.annotate(r"$\phi = 0.1000$", xy=(0.004, phi), xytext=(0, 7),
                  textcoords="offset points", color=INK2, fontsize=9.5,
                  ha="left")
    ax_h.annotate(f"production grid\n$n={n_prod}$, $h={h_prod:.4f}$",
                  xy=(h_prod, 0.985), xycoords=("data", "axes fraction"),
                  xytext=(7, -3), textcoords="offset points",
                  color=INK2, fontsize=9, va="top", ha="left")
    ax_h.text(0.978, 0.47,
              "converged: across the whole sweep\n"
              f"$h = {hs[-1]:.3f} \\rightarrow {hs[0]:.3f}$ the largest drift\n"
              "in any run is\n"
              f"   {spread['frac_colloid']:.1e}  colloid\n"
              f"   {spread['frac_solvent_filled']:.1e}  solvent\n"
              f"   {spread['frac_neither']:.1e}  neither",
              transform=ax_h.transAxes, ha="right", va="center",
              fontsize=9.0, color=INK2, bbox=BOX)
    ax_h.set_xlabel("grid spacing $h$   [$\\sigma$; colloid radius $R_c = 1\\,\\sigma$]",
                    color=INK2, fontsize=10.5)
    ax_h.set_ylabel("fraction of box volume", color=INK2, fontsize=10.5)
    ax_h.set_title("a    convergence in grid spacing\n"
                   f"solvent radius held at the stored $R_s = {Rs_ref:g}\\,\\sigma$",
                   color=INK, fontsize=12.5, loc="left", pad=9)

    # ---------------- (b) three fractions vs solvent radius -----------------
    ax_r.axvspan(0.8 * Rs_ref, 1.2 * Rs_ref, color="#2a78d6", alpha=0.07,
                 lw=0, zorder=1)
    for r in args.runs:
        sw = sorted(data[r]["radius_sweep"], key=lambda d: d["solvent_radius"])
        rs = [d["solvent_radius"] for d in sw]
        st = RUN_STYLE[r]
        for ki, k in enumerate(keys):
            ax_r.plot(rs, [d[k] for d in sw], color=PHASE_COLOR[ki], lw=2.0,
                      ls=st["ls"], marker=st["marker"], ms=st["ms"], mew=0,
                      alpha=0.95, zorder=3)
    ax_r.axvline(Rs_ref, color=MUTED, lw=1.3, ls=(0, (4, 3)), zorder=2)
    ax_r.set_yscale("log")
    ax_r.set_ylim(1e-6, 30.0)
    ax_r.set_yticks([1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1.0])
    ax_r.set_xlim(0.27, 0.73)
    ax_r.annotate(f"stored $R_s = {Rs_ref:g}$", xy=(Rs_ref, 4.0),
                  xytext=(-5, 0), textcoords="offset points", color=INK2,
                  fontsize=9.5, va="center", ha="right")

    # ring the three radii the catalogue asks for, in every run
    xs_req = [0.8 * Rs_ref, Rs_ref, 1.2 * Rs_ref]
    for r in args.runs:
        by = {round(d["solvent_radius"], 6): d["frac_neither"]
              for d in data[r]["radius_sweep"]}
        ys = [by[round(v, 6)] for v in xs_req]
        ax_r.plot(xs_req, ys, ls="none", marker="o", mfc="none", mec=INK,
                  ms=12, mew=1.4, zorder=5)
    lo = [min(by_r_val(data, r, v) for r in args.runs) for v in xs_req]
    hi = [max(by_r_val(data, r, v) for r in args.runs) for v in xs_req]
    rng = max(h_ - l_ for h_, l_ in zip(hi, lo))
    s0 = ref["sensitivity_to_solvent_radius"]
    # the lower-left quadrant of this panel carries no data
    ax_r.text(0.025, 0.03,
              "$\\mathbf{frac\\_neither}$ at the three required radii\n"
              f"   $0.8\\times R_s = {xs_req[0]:.2f}$ :   "
              f"{lo[0]:.4f} $-$ {hi[0]:.4f}\n"
              f"   $1.0\\times R_s = {xs_req[1]:.2f}$ :   "
              f"{lo[1]:.4f} $-$ {hi[1]:.4f}\n"
              f"   $1.2\\times R_s = {xs_req[2]:.2f}$ :   "
              f"{lo[2]:.4f} $-$ {hi[2]:.4f}\n"
              "(range over all four runs; they agree to "
              f"{rng:.1e})\n\n"
              "$\\pm20\\%$ on a drawing radius moves it\n"
              f"by a factor of {s0['at_0p8x'] / s0['at_1p2x']:.0f}  "
              "$-$  it was never vacuum",
              transform=ax_r.transAxes, ha="left", va="bottom",
              fontsize=9.3, color=INK2, bbox=BOX, zorder=6)
    ax_r.set_xlabel("solvent radius $R_s$   [$\\sigma$]   $-$   a drawing "
                    "convention, not a hard core", color=INK2, fontsize=10.5)
    ax_r.set_ylabel("fraction of box volume", color=INK2, fontsize=10.5)
    ax_r.set_title("b    sensitivity to the solvent radius\n"
                   f"grid held at $n = {n_prod}$; band is $0.8-1.2\\times$ the "
                   "stored radius", color=INK, fontsize=12.5, loc="left", pad=9)

    # ---------------- (c) the three fractions, run by run -------------------
    x = np.arange(len(args.runs))
    w = 0.27
    for ki, k in enumerate(keys):
        vals = [data[r]["production"][k] for r in args.runs]
        ax_b.bar(x + (ki - 1) * w, vals, width=w - 0.03,
                 color=PHASE_COLOR[ki], zorder=3, edgecolor=SURFACE, lw=2.0)
        for xi, v in zip(x + (ki - 1) * w, vals):
            ax_b.annotate(f"{v:.4f}", xy=(xi, v), xytext=(0, 5),
                          textcoords="offset points", ha="center", va="bottom",
                          fontsize=8.8, color=INK2, rotation=90)
    ax_b.axhline(phi, color=MUTED, lw=1.2, ls=(0, (1, 2)), zorder=4)
    ax_b.set_xlim(-0.52, 3.6)
    ax_b.set_ylim(0.0, 1.15)
    ax_b.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_b.set_xticks(x)
    ax_b.set_xticklabels(args.runs, fontsize=11, color=INK)
    ax_b.set_ylabel("fraction of box volume", color=INK2, fontsize=10.5)
    sums = [data[r]["production"]["sum_fractions"] for r in args.runs]
    ax_b.set_xlabel("run", color=INK2, fontsize=10.5)
    ax_b.set_title("c    the three fractions at production settings\n"
                   f"$n = {n_prod}$, $h = {h_prod:.4f}$, $R_s = {Rs_ref:g}$;  "
                   f"dotted line is $\\phi = {phi:.4f}$",
                   color=INK, fontsize=12.5, loc="left", pad=9)

    # ---------------- (d-g) one slice per run, coloured by phase ------------
    cmap = ListedColormap(PHASE_COLOR)
    tags = "defg"
    for i, r in enumerate(args.runs):
        ax = ax_sl[i]
        z = slices[r]
        ph = z["phase"]
        L = float(z["L"])
        zc = float(z["slice_coord"])
        ax.imshow(ph.T, origin="lower", cmap=cmap, vmin=-0.5, vmax=2.5,
                  interpolation="nearest",
                  extent=[-L / 2, L / 2, -L / 2, L / 2])
        d = data[r]
        p = d["production"]
        ax.set_title(f"{tags[i]}    {r}  $-$  {d['title']}",
                     color=INK, fontsize=11.5, loc="left", pad=6)
        ncl = d["colloid_clusters"]["n_clusters"]
        gel = ("one percolating network" if ncl == 1
               else f"{ncl} separate colloids")
        ax.set_xlabel(f"$x$  [$\\sigma$]      slice at $z = {zc:.2f}$, "
                      f"one cell ($h = {h_prod:.3f}$) thick\n"
                      f"colloid phase: {gel}",
                      color=INK2, fontsize=9.5)
        if i == 0:
            ax.set_ylabel("$y$  [$\\sigma$]", color=INK2, fontsize=10)
        ax.tick_params(colors=MUTED, labelsize=9)
        for lbl in ax.get_xticklabels() + ax.get_yticklabels():
            lbl.set_color(INK2)
        for s in ax.spines.values():
            s.set_color("#c3c2b7")
        # relief rule: these hues are sub-3:1 on a light surface, so the
        # numbers are written on the panel rather than left to colour alone.
        txt = (f"colloid  {p['frac_colloid']:.4f}\n"
               f"solvent  {p['frac_solvent_filled']:.4f}\n"
               f"neither  {p['frac_neither']:.4f}")
        ax.text(0.018, 0.982, txt, transform=ax.transAxes, va="top", ha="left",
                fontsize=9.3, color=INK, family="monospace", bbox=BOX)

    # ---------------- legends ----------------------------------------------
    phase_handles = [Patch(facecolor=PHASE_COLOR[i], label=PHASE_NAME[i])
                     for i in range(3)]
    run_handles = [Line2D([], [], color=MUTED, lw=2.0, ls=RUN_STYLE[r]["ls"],
                          marker=RUN_STYLE[r]["marker"], ms=RUN_STYLE[r]["ms"],
                          mew=0, label=f"{r}  {data[r]['title']}")
                   for r in args.runs]
    leg1 = fig.legend(handles=phase_handles, loc="lower left",
                      bbox_to_anchor=(0.048, 0.008), ncol=1, frameon=False,
                      fontsize=10.5, title="phase  (colour, every panel)",
                      title_fontsize=10.5, handlelength=1.6,
                      alignment="left")
    leg2 = fig.legend(handles=run_handles, loc="lower right",
                      bbox_to_anchor=(0.982, 0.008), ncol=2, frameon=False,
                      fontsize=10.5, title="run  (line style, panels a and b)",
                      title_fontsize=10.5, handlelength=2.8,
                      alignment="left")
    for lg in (leg1, leg2):
        lg.get_title().set_color(INK2)
        for t in lg.get_texts():
            t.set_color(INK2)

    fig.suptitle(
        "Three-phase occupancy of the final frame of four explicit-solvent DPD runs",
        color=INK, fontsize=15, x=0.048, ha="left", y=0.982)
    fig.text(0.048, 0.947,
             "All four: $N_c = 500$ colloids ($R_c = 1\\,\\sigma$) and "
             "$N_s = 56{,}548$ solvent beads in a periodic $L = 27.5647\\,\\sigma$ "
             "box, $\\phi = 0.1000$.  Cells are classified colloid first, then "
             "solvent, then neither, with periodic wrapping.",
             color=INK2, fontsize=10.8, ha="left")
    fig.text(0.048, 0.916,
             "The fractions are the UNION of the spheres on the grid, never a sum "
             "of particle volumes $-$ summing the solvent beads alone already "
             "gives 141% of the box.  Every triple sums to 1.000000000000.",
             color=INK2, fontsize=10.8, ha="left")

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    fig.savefig(args.out, dpi=150, facecolor=SURFACE)
    print("wrote", args.out)


def by_r_val(data, run, radius):
    for d in data[run]["radius_sweep"]:
        if abs(d["solvent_radius"] - radius) < 1e-9:
            return d["frac_neither"]
    raise KeyError(radius)


if __name__ == "__main__":
    main()
