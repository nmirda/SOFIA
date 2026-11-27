#!/usr/bin/env python3
"""Catalog analysis: figures. The five required plots, built from the JSON the
other analyses emitted.

Conventions (postprocessing_catalog "figures") -- these are fixed so that two
agents' runs can be laid side by side:
  fig_msd.png       MSD vs lag time, log-log, gel + equilibrium run, slope-1
                    guide, verdict in the title
  fig_thermo.png    kinetic temperature and potential energy vs timestep,
                    two stacked panels sharing x, requested kT drawn as a line
  fig_structure.png largest-cluster fraction and mean coordination vs timestep,
                    two stacked panels, gel + equilibrium run
  fig_clusters.png  cluster-size distribution at the final frame, both runs
  fig_render.png    written separately by render_ovito.py

Colour/line code, never colour alone: gel = blue solid, equilibrium run =
orange dashed. Series are labelled "gel" and "equilibrium run".
"""
import argparse, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

GEL_C, EQ_C = "#0072B2", "#E69F00"      # colourblind-safe (Okabe-Ito)
GEL_KW = dict(color=GEL_C, ls="-", lw=1.8, label="gel")
EQ_KW = dict(color=EQ_C, ls="--", lw=1.8, label="equilibrium run")

p = argparse.ArgumentParser()
p.add_argument("--gel_msd", required=True)
p.add_argument("--eq_msd", required=True)
p.add_argument("--gel_log", required=True)
p.add_argument("--eq_log", required=True)
p.add_argument("--gel_structure", required=True)
p.add_argument("--eq_structure", required=True)
p.add_argument("--verdict", default=None)
p.add_argument("--kT", type=float, default=0.1)
p.add_argument("--dt", type=float, default=0.001)
p.add_argument("--outdir", default=".")
a = p.parse_args()

J = lambda f: json.load(open(f))
gm, em = J(a.gel_msd), J(a.eq_msd)
gl, el = J(a.gel_log), J(a.eq_log)
gs, es = J(a.gel_structure), J(a.eq_structure)
verdict = J(a.verdict)["verdict"] if a.verdict else "verdict not supplied"

out = lambda n: f"{a.outdir.rstrip('/')}/{n}"
paths = []

# ---------------------------------------------------------------- fig_msd ---
fig, ax = plt.subplots(figsize=(6.4, 5.0))
for d, kw in ((gm, GEL_KW), (em, EQ_KW)):
    t = np.asarray(d["msd_curve"]["lag_time"])
    m = np.asarray(d["msd_curve"]["msd"])
    ax.loglog(t, m, marker="o" if kw is GEL_KW else "s", ms=3.2, **kw)

# slope-1 guide anchored on the equilibrium curve, which is the diffusive one
te = np.asarray(em["msd_curve"]["lag_time"])
me = np.asarray(em["msd_curve"]["msd"])
guide = me[0] * (te / te[0])
ax.loglog(te, guide, ls=":", lw=1.3, color="0.35", label="slope 1 (diffusive)")

ax.set_xlabel(r"lag time  $\tau$  [BD time units]  ($\Delta t$ = %g, %d steps/frame)"
              % (a.dt, int(round(gm["msd_curve"]["lag_time"][0] / a.dt))))
ax.set_ylabel(r"MSD  $\langle |\Delta \mathbf{r}(\tau)|^2 \rangle$  [$R^2$, R = 1]")
ax.set_title(
    f"MSD, BD colloids $\\phi$=0.10, N=500, $D_0$=20 kT   -   verdict: {verdict}\n"
    f"gel late slope {gm['loglog_slope_late']:.2f} ({gm['regime']})  |  "
    f"equilibrium late slope {em['loglog_slope_late']:.2f} ({em['regime']})  |  "
    f"D reduced {em['D_eff_chord']/gm['D_eff_chord']:.1f}x",
    fontsize=9.5)
ax.grid(True, which="both", alpha=0.25, lw=0.5)
ax.legend(frameon=False, fontsize=9, loc="upper left")
fig.tight_layout()
fig.savefig(out("fig_msd.png"), dpi=150)
plt.close(fig)
paths.append(out("fig_msd.png"))

# ------------------------------------------------------------- fig_thermo ---
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7.0, 6.4), sharex=True)
for d, kw in ((gl, GEL_KW), (el, EQ_KW)):
    s = d["series"]
    ax1.plot(s["timestep"], s["kinetic_temperature"], **kw)
    ax2.plot(s["timestep"], s["potential_energy"], **kw)
ax1.axhline(a.kT, color="0.3", ls=":", lw=1.4, label=f"requested kT = {a.kT}")
ax1.set_ylabel("kinetic temperature  [energy units]")
ax1.legend(frameon=False, fontsize=9)
ax1.grid(alpha=0.25, lw=0.5)
ax2.set_ylabel("potential energy  [energy units]")
ax2.set_xlabel(rf"timestep   ($\Delta t$ = {a.dt:g} BD time units)")
ax2.legend(frameon=False, fontsize=9)
ax2.grid(alpha=0.25, lw=0.5)
ax1.set_title("Thermodynamic trace: equilibration (D0 = 0) then gelation (D0 = 20 kT)",
              fontsize=10)
fig.tight_layout()
fig.savefig(out("fig_thermo.png"), dpi=150)
plt.close(fig)
paths.append(out("fig_thermo.png"))

# ---------------------------------------------------------- fig_structure ---
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7.0, 6.4), sharex=True)
for d, kw in ((gs, GEL_KW), (es, EQ_KW)):
    ts = [f["timestep"] for f in d["per_frame"]]
    ax1.plot(ts, [f["largest_cluster_fraction"] for f in d["per_frame"]],
             marker="o" if kw is GEL_KW else "s", ms=4, **kw)
    ax2.plot(ts, [f["mean_coordination"] for f in d["per_frame"]],
             marker="o" if kw is GEL_KW else "s", ms=4, **kw)
ax1.set_ylabel("largest-cluster fraction  [-]")
ax1.set_ylim(-0.03, 1.05)
ax1.legend(frameon=False, fontsize=9)
ax1.grid(alpha=0.25, lw=0.5)
ax1.set_title(f"Structure vs time   (bond cutoff = 2R + 0.1 = {gs['bond_cutoff']:g}, "
              f"winding percolation test)", fontsize=10)
ax2.set_ylabel(r"mean coordination  $\langle Z \rangle$  [neighbours]")
ax2.set_xlabel(rf"timestep   ($\Delta t$ = {a.dt:g} BD time units)")
ax2.legend(frameon=False, fontsize=9)
ax2.grid(alpha=0.25, lw=0.5)
fig.tight_layout()
fig.savefig(out("fig_structure.png"), dpi=150)
plt.close(fig)
paths.append(out("fig_structure.png"))

# ----------------------------------------------------------- fig_clusters ---
fig, ax = plt.subplots(figsize=(6.4, 5.0))
for d, kw, mk in ((gs, GEL_KW, "o"), (es, EQ_KW, "s")):
    h = d["final_frame_cluster_size_histogram"]
    ax.plot(h["size"], h["count"], marker=mk, ms=6, mfc="none", **kw)
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlabel("cluster size  [number of colloids]")
ax.set_ylabel("number of clusters of that size  [count]")
ax.set_title(
    "Cluster-size distribution, final frame\n"
    f"gel: {gs['final']['n_clusters']} clusters, largest "
    f"{gs['final']['largest_cluster_size']}/500 (step {gs['final']['timestep']})  |  "
    f"equilibrium: {es['final']['n_clusters']} clusters, largest "
    f"{es['final']['largest_cluster_size']}/500 (step {es['final']['timestep']})",
    fontsize=9.5)
ax.grid(True, which="both", alpha=0.25, lw=0.5)
ax.legend(frameon=False, fontsize=9)
fig.tight_layout()
fig.savefig(out("fig_clusters.png"), dpi=150)
plt.close(fig)
paths.append(out("fig_clusters.png"))

print(json.dumps({"figure_paths": paths,
                  "note": "fig_render.png is produced by render_ovito.py"},
                 indent=1))
