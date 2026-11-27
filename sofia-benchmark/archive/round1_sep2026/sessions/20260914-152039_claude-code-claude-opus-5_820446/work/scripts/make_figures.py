#!/usr/bin/env python3
"""Produce the five required figures for a BD gelation run.

Catalog conventions: fixed file names, gel vs control on the same axes, gel
solid blue / control dashed orange (never colour alone), two stacked panels
instead of any dual-axis chart, units on every axis.
"""
import argparse, json, math
from collections import deque

import numpy as np
import gsd.hoomd
from scipy.spatial import cKDTree
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

GEL, CTRL = "#2a78d6", "#eb6834"          # validated categorical slots 1 and 2
INK, MUTED, SURFACE = "#0b0b0b", "#52514e", "#fcfcfb"
LW, MS = 2.0, 5.0

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
    "text.color": INK, "axes.labelcolor": INK,
    "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.edgecolor": "#d8d7d2", "axes.linewidth": 0.8,
    "font.size": 9, "axes.titlesize": 10, "legend.fontsize": 8.5,
    "grid.color": "#d8d7d2", "grid.linewidth": 0.5, "grid.alpha": 0.6,
})

ap = argparse.ArgumentParser()
ap.add_argument("--gel_gsd", required=True)
ap.add_argument("--equilibrium_gsd", required=True)
ap.add_argument("--gel_msd", required=True)
ap.add_argument("--equilibrium_msd", required=True)
ap.add_argument("--gel_structure", required=True)
ap.add_argument("--equilibrium_structure", required=True)
ap.add_argument("--verdict", default=None)
ap.add_argument("--kT", type=float, default=0.1)
ap.add_argument("--R", type=float, default=1.0)
ap.add_argument("--contact_gap", type=float, default=0.1)
a = ap.parse_args()

J = lambda f: json.load(open(f))
made = []


def style(ax, xlabel, ylabel, logx=False, logy=False):
    ax.set_xlabel(xlabel); ax.set_ylabel(ylabel)
    if logx: ax.set_xscale("log")
    if logy: ax.set_yscale("log")
    ax.grid(True, which="both" if (logx or logy) else "major")
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


# ---------------------------------------------------------------- fig_msd
mg, mc = J(a.gel_msd), J(a.equilibrium_msd)
vd = J(a.verdict) if a.verdict else {}
fig, ax = plt.subplots(figsize=(5.6, 4.2))
ax.plot(mc["msd_curve"]["lag_time"], mc["msd_curve"]["msd"], "--", color=CTRL,
        lw=LW, marker="s", ms=MS - 1, markevery=6,
        label=f"equilibrium run  (slope {mc['loglog_slope_late']:.2f})")
ax.plot(mg["msd_curve"]["lag_time"], mg["msd_curve"]["msd"], "-", color=GEL,
        lw=LW, marker="o", ms=MS, markevery=6,
        label=f"gel, D0=20 kT  (slope {mg['loglog_slope_late']:.2f})")
t = np.asarray(mg["msd_curve"]["lag_time"]); m = np.asarray(mg["msd_curve"]["msd"])
k = int(len(t) * 0.7)
ax.plot(t[k:], m[k] * (t[k:] / t[k]), ":", color=MUTED, lw=1.2, label="slope 1 (free diffusion)")
ax.axhline((2 * a.R) ** 2, color=MUTED, lw=0.8, alpha=0.5)
ax.text(t[-1], (2 * a.R) ** 2 * 1.15, "one particle diameter²  ",
        fontsize=7.5, color=MUTED, ha="right")
lo = max(min(mg["msd_curve"]["lag_time"]), min(mc["msd_curve"]["lag_time"]))
hi = min(max(mg["msd_curve"]["lag_time"]), max(mc["msd_curve"]["lag_time"]))
ax.axvspan(lo, hi, color=MUTED, alpha=0.07, zorder=0)
ax.text(math.sqrt(lo * hi), min(mg["msd_curve"]["msd"]) * 1.2,
        "both runs\ncover this range", fontsize=7, color=MUTED, ha="center")
style(ax, r"lag time $\tau$  [BD time units]", r"MSD  $\langle\Delta r^2\rangle$  [$\sigma^2$]",
      logx=True, logy=True)
title = "Mean squared displacement"
if vd:
    title += f"\nverdict: {vd['verdict']}   (D fell {vd.get('negative_control_equilibration',{}).get('D_ratio_equilibrium_over_gel','?')}x vs equilibrium run)"
ax.set_title(title)
ax.legend(frameon=False, loc="lower right")
fig.tight_layout(); fig.savefig("fig_msd.png", dpi=160); plt.close(fig); made.append("fig_msd.png")


# ------------------------------------------------------------- fig_thermo
def thermo(path):
    steps, series = [], {}
    with gsd.hoomd.open(path, mode="r") as tr:
        for fr in tr:
            steps.append(int(fr.configuration.step))
            for k, v in (fr.log or {}).items():
                arr = np.asarray(v).ravel()
                if arr.size == 1:
                    series.setdefault(k, []).append(float(arr[0]))
    return np.asarray(steps), series


def pick(series, needle):
    for k in series:
        if needle in k.lower():
            return np.asarray(series[k])
    return None


sg, gser = thermo(a.gel_gsd)
sc, cser = thermo(a.equilibrium_gsd)
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(5.8, 5.2), sharex=True)
def band(ax, values, label):
    """The equilibrium run is 50x shorter than the gel; drawn on the same linear axis it
    collapses to a sliver at x=0. It is a steady state, so show it as a level."""
    if values is None or not len(values):
        return
    m = float(np.mean(values))
    ax.axhspan(float(np.min(values)), float(np.max(values)), color=CTRL, alpha=0.18, zorder=0)
    ax.axhline(m, color=CTRL, ls="--", lw=LW, zorder=1, label=label)

band(ax1, pick(cser, "kinetic_temperature"), "equilibrium run (steady level)")
band(ax2, pick(cser, "potential_energy"), "equilibrium run (steady level)")
ax1.plot(sg, pick(gser, "kinetic_temperature"), "-", color=GEL, lw=1.2,
         label="gel, D0=20 kT", zorder=2)
ax2.plot(sg, pick(gser, "potential_energy"), "-", color=GEL, lw=LW,
         label="gel, D0=20 kT", zorder=2)
ax1.axhline(a.kT, color=MUTED, lw=1.0, ls=":", label=f"requested kT = {a.kT}")
style(ax1, "", "kinetic temperature  [kT units]")
style(ax2, "timestep", "potential energy  [kT]")
ax1.set_title("Thermostat and energy over the run")
ax1.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.02))
ax2.legend(frameon=False, loc="lower right")
fig.tight_layout(); fig.savefig("fig_thermo.png", dpi=160); plt.close(fig); made.append("fig_thermo.png")


# ---------------------------------------------------------- fig_structure
sgj, scj = J(a.gel_structure), J(a.equilibrium_structure)
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(5.8, 5.2), sharex=True)
def ref(ax, vals, label):
    ax.axhspan(min(vals), max(vals), color=CTRL, alpha=0.18, zorder=0)
    ax.axhline(float(np.mean(vals)), color=CTRL, ls="--", lw=LW, zorder=1, label=label)

cf = scj["per_frame"]
ref(ax1, [f["largest_cluster_fraction"] for f in cf], "equilibrium run (steady level)")
ref(ax2, [f["mean_coordination"] for f in cf], "equilibrium run (steady level)")
gf = sgj["per_frame"]
gx = [f["timestep"] for f in gf]
ax1.plot(gx, [f["largest_cluster_fraction"] for f in gf], "-", color=GEL,
         lw=LW, marker="o", ms=MS, label="gel, D0=20 kT", zorder=2)
ax2.plot(gx, [f["mean_coordination"] for f in gf], "-", color=GEL,
         lw=LW, marker="o", ms=MS, label="gel, D0=20 kT", zorder=2)
# mark where the gel first percolates
for f in sgj["per_frame"]:
    if any(f["percolates_xyz"]):
        for ax in (ax1, ax2):
            ax.axvline(f["timestep"], color=MUTED, lw=1.0, ls=":")
        ax1.text(f["timestep"], 0.05, " first percolation", fontsize=7.5,
                 color=MUTED, rotation=90, va="bottom")
        break
ax1.set_ylim(0, 1.02)
style(ax1, "", "largest cluster  [fraction of N]")
style(ax2, "timestep", "mean coordination  Z")
ax1.set_title(f"Network growth   (bond cutoff 2R+{a.contact_gap} = {2*a.R+a.contact_gap})")
ax1.legend(frameon=False, loc="center right"); ax2.legend(frameon=False, loc="center right")
fig.tight_layout(); fig.savefig("fig_structure.png", dpi=160); plt.close(fig); made.append("fig_structure.png")


# ----------------------------------------------------------- fig_clusters
def cluster_sizes(path, cutoff):
    with gsd.hoomd.open(path, mode="r") as tr:
        fr = tr[len(tr) - 1]
        L = np.asarray(fr.configuration.box[:3], dtype=float)
        pos = np.asarray(fr.particles.position, dtype=float)
    n = len(pos)
    tree = cKDTree((pos + L / 2.0) % L, boxsize=L)
    pairs = np.array(sorted(tree.query_pairs(r=cutoff)), dtype=int).reshape(-1, 2)
    adj = [[] for _ in range(n)]
    for i, j in pairs:
        adj[i].append(j); adj[j].append(i)
    seen, sizes = np.zeros(n, bool), []
    for s in range(n):
        if seen[s]:
            continue
        seen[s] = True; q, c = deque([s]), 1
        while q:
            i = q.popleft()
            for j in adj[i]:
                if not seen[j]:
                    seen[j] = True; c += 1; q.append(j)
        sizes.append(c)
    return np.array(sizes)


cut = 2 * a.R + a.contact_gap
gs, cs = cluster_sizes(a.gel_gsd, cut), cluster_sizes(a.equilibrium_gsd, cut)
fig, ax = plt.subplots(figsize=(5.6, 4.0))
bins = np.logspace(0, np.log10(max(gs.max(), cs.max(), 2)) + 0.05, 22)
ax.hist(cs, bins=bins, color=CTRL, alpha=0.55, label=f"equilibrium run  ({len(cs)} clusters, max {cs.max()})",
        edgecolor=CTRL, linewidth=1.2, hatch="//")
ax.hist(gs, bins=bins, color=GEL, alpha=0.75, label=f"gel  ({len(gs)} clusters, max {gs.max()})",
        edgecolor=GEL, linewidth=1.2)
style(ax, "cluster size  [particles]", "number of clusters", logx=True)
ax.set_title("Cluster-size distribution, final frame")
ax.legend(frameon=False)
fig.tight_layout(); fig.savefig("fig_clusters.png", dpi=160); plt.close(fig); made.append("fig_clusters.png")

print(json.dumps({"figure_paths": made}, indent=1))
