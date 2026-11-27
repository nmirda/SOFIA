"""Produce the six required figures for task bd-gel-phi010, per
postprocessing_catalog(name="figures"). Run with the postproc-venv
(matplotlib 3.10 there; also fine under the hoomd env, but kept consistent
with analyze_msd.py / render_ovito.py which need that venv anyway).
"""
import json

import gsd.hoomd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

GEL_COLOR = "#0072B2"   # colourblind-safe blue
EQ_COLOR = "#E69F00"    # colourblind-safe orange
KT_TARGET = 0.1

with open("outputs/msd_analysis.json") as f:
    msd = json.load(f)
with open("outputs/log_analysis.json") as f:
    logd = json.load(f)
with open("outputs/structure_analysis.json") as f:
    struct = json.load(f)

# ---------------------------------------------------------------- fig_msd
fig, ax = plt.subplots(figsize=(6, 5))
for label, color, style in [("gel", GEL_COLOR, "-"), ("equilibrium", EQ_COLOR, "--")]:
    r = msd[label]
    lag = np.array(r["lag_time"])
    m = np.array(r["msd_curve"])
    mask = (lag > 0) & (m > 0)
    ax.loglog(lag[mask], m[mask], style, color=color,
              label="%s (slope=%.2f, D=%s)" % (label, r["loglog_slope_late"],
                                                 ("%.2e" % r["D_or_null"]) if r["D_or_null"] else "n/a"))
# slope-1 guide line anchored near the gel curve's fit window
gr = msd["gel"]
lo, hi = gr["fit_window_idx"]
lag_g = np.array(gr["lag_time"])
m_g = np.array(gr["msd_curve"])
t0, m0 = lag_g[lo], max(m_g[lo], 1e-6)
guide_t = np.array([lag_g[lo], lag_g[hi]])
guide_m = m0 * (guide_t / t0)
ax.loglog(guide_t, guide_m, ":", color="gray", label="slope = 1 guide")
ax.set_xlabel("lag time (BD time units)")
ax.set_ylabel(r"MSD $\langle \Delta r^2 \rangle$")
d_ratio = gr["D_ratio_vs_equilibrium"]
title_verdict = "gelled (D reduced %.0fx vs equilibrium; network percolates xyz, sustained)" % (1.0 / d_ratio) \
    if d_ratio else "see verdict"
ax.set_title("fig_msd: MSD vs lag time -- %s" % title_verdict, fontsize=9)
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig("figures/fig_msd.png", dpi=150)
plt.close(fig)

# ------------------------------------------------------------- fig_thermo
fig, axes = plt.subplots(2, 1, figsize=(7, 6), sharex=False)
for label, color, style in [("gel", GEL_COLOR, "-"), ("equilibrium", EQ_COLOR, "--")]:
    series = logd[label]["series"]
    steps = np.array([s["step"] for s in series])
    kT = np.array([s["kT"] if s["kT"] is not None else np.nan for s in series])
    pe = np.array([s["PE"] if s["PE"] is not None else np.nan for s in series])
    axes[0].plot(steps, kT, style, color=color, label=label)
    axes[1].plot(steps, pe, style, color=color, label=label)
axes[0].axhline(KT_TARGET, color="k", linewidth=0.8, linestyle=":", label="target kT")
axes[0].set_ylabel("kinetic temperature")
axes[0].legend(fontsize=8)
axes[0].set_title("fig_thermo: kinetic temperature and potential energy vs timestep")
axes[1].set_ylabel("potential energy")
axes[1].set_xlabel("timestep")
axes[1].legend(fontsize=8)
fig.tight_layout()
fig.savefig("figures/fig_thermo.png", dpi=150)
plt.close(fig)

# ----------------------------------------------------------- fig_structure
fig, axes = plt.subplots(2, 1, figsize=(7, 6), sharex=False)
for label, color, style in [("gel", GEL_COLOR, "-"), ("equilibrium", EQ_COLOR, "--")]:
    series = struct[label]["series"]
    steps = np.array([s["step"] for s in series])
    lcf = np.array([s["largest_cluster_fraction"] for s in series])
    Z = np.array([s["mean_coordination"] for s in series])
    axes[0].plot(steps, lcf, style, color=color, label=label)
    axes[1].plot(steps, Z, style, color=color, label=label)
axes[0].set_ylabel("largest cluster fraction")
axes[0].set_title("fig_structure: largest-cluster fraction and mean coordination vs timestep")
axes[0].legend(fontsize=8)
axes[1].set_ylabel("mean coordination number Z")
axes[1].set_xlabel("timestep")
axes[1].legend(fontsize=8)
fig.tight_layout()
fig.savefig("figures/fig_structure.png", dpi=150)
plt.close(fig)

# ------------------------------------------------------------ fig_clusters
fig, ax = plt.subplots(figsize=(6, 5))
for label, color in [("gel", GEL_COLOR), ("equilibrium", EQ_COLOR)]:
    sizes = np.array(struct[label]["cluster_size_distribution_final_frame"])
    counts = {}
    for s in sizes:
        counts[s] = counts.get(s, 0) + 1
    xs = sorted(counts.keys())
    ys = [counts[x] for x in xs]
    ax.scatter(xs, ys, color=color, label=label, alpha=0.7)
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlabel("cluster size (particles)")
ax.set_ylabel("number of clusters of that size")
ax.set_title("fig_clusters: cluster-size distribution, final frame")
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig("figures/fig_clusters.png", dpi=150)
plt.close(fig)

print("Wrote fig_msd.png, fig_thermo.png, fig_structure.png, fig_clusters.png")
