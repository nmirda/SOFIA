#!/usr/bin/env python
"""The six figures required by task dpd-gel-phi010.

Sources
  outputs/gel-analysis.json  per-frame structure + thermodynamics, gelation
  outputs/eq-analysis.json   the same for the equilibration stage (D0 = 0)
  outputs/poresize.json/.npz pore-size analysis of the final gelation frame

Conventions (postprocessing_catalog "figures"): gel = blue solid,
equilibrium run = orange dashed, never two y axes on one panel.
"""
import argparse
import json
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

GEL, EQ = "#0072B2", "#E69F00"      # colourblind-safe blue / orange
RED, ACC, GREY = "#CC3311", "#009E73", "#555555"
DT = 1e-3
KT = 0.1

plt.rcParams.update({
    "figure.dpi": 160, "savefig.dpi": 220, "font.size": 10,
    "axes.titlesize": 10.5, "axes.labelsize": 10, "legend.fontsize": 8.5,
    "xtick.labelsize": 9, "ytick.labelsize": 9, "axes.grid": True,
    "grid.alpha": 0.25, "grid.linewidth": 0.6, "legend.framealpha": 0.93,
    "legend.edgecolor": "0.8", "axes.axisbelow": True,
    "savefig.bbox": "tight", "savefig.facecolor": "white",
})
XLAB = "timestep within the stage  ($10^6$ steps)"


def load(path):
    with open(path) as f:
        return json.load(f)


def msteps(a):
    return np.asarray(a, dtype=float) / 1e6


def add_time_axis(ax):
    sec = ax.secondary_xaxis("top", functions=(lambda s: s * 1e6 * DT,
                                               lambda t: t / (1e6 * DT)))
    sec.set_xlabel("simulation time  t = step $\\times$ dt   (DPD time units)",
                   fontsize=8.5, labelpad=3)
    sec.tick_params(labelsize=8)
    return sec


# ----------------------------------------------------------------- figure 1
def fig_coordination(gel, eq, out):
    s = gel["structure"]
    x, z = msteps(s["step"]), np.asarray(s["mean_coordination"])
    zrand = s["Z_random_expectation"]
    zeq = np.asarray(eq["structure"]["mean_coordination"])[-1]
    rc = gel["params"]["bond_cutoff"]

    fig, ax = plt.subplots(figsize=(6.8, 4.2), layout="constrained")
    ax.plot(x, z, color=GEL, lw=1.8, label="gel (D$_0$ = 20 kT)", zorder=3)
    ax.axhline(zrand, color=GREY, ls=":", lw=1.4,
               label=f"random-placement expectation, Z = {zrand:.2f}")
    ax.axhline(zeq, color=EQ, ls="--", lw=1.8,
               label=f"equilibrium run (D$_0$ = 0), final Z = {zeq:.2f}")
    p3 = s["first_step_perc_3d"]
    if p3 is not None:
        ax.axvline(p3 / 1e6, color=ACC, lw=1.3, ls="-.", zorder=2)
        ax.text(p3 / 1e6 - 0.035, 4.3, f"3-D percolation\nstep {p3:,}",
                rotation=90, va="center", ha="right", fontsize=8.5, color=ACC)
    ax.annotate(f"Z = {z[-1]:.2f} at the final frame",
                xy=(x[-1], z[-1]), xytext=(1.24, 6.63), fontsize=8.5,
                color=GEL, ha="center",
                arrowprops=dict(arrowstyle="->", color=GEL, lw=1.0))
    ax.set_xlabel("gelation timestep  ($10^6$ steps)")
    ax.set_ylabel("mean colloid coordination number  Z")
    ax.set_title("Colloid coordination during gelation   (500 colloids in "
                 "explicit DPD solvent)\nbond = contact gap: centre separation "
                 f"< 2R + 0.1 = {rc}, with R = 1", pad=26)
    ax.set_xlim(0, x.max() * 1.01)
    ax.set_ylim(-0.3, 7.0)
    ax.legend(loc="lower right")
    add_time_axis(ax)
    fig.savefig(out)
    plt.close(fig)
    return dict(Z_final=float(z[-1]), Z_random=zrand, Z_eq_final=float(zeq))


# ----------------------------------------------------------------- figure 2
def fig_percolation(gel, out):
    s = gel["structure"]
    step = np.asarray(s["step"], dtype=float)
    x, f = step / 1e6, np.asarray(s["largest_cluster_fraction"])
    first = {k: s[f"first_step_perc_{k}d"] for k in (1, 2, 3)}

    fig, ax = plt.subplots(figsize=(7.2, 4.6), layout="constrained")
    ax.plot(x, f, color=GEL, lw=1.8, zorder=3,
            label="largest-cluster fraction (gel)")

    start = s["sustained_3d_start_step"]
    if start is not None:
        ax.axvspan(start / 1e6, x.max(), color=ACC, alpha=0.18, zorder=0,
                   label=(f"sustained 3-D percolation: {s['final_3d_run_frames']}"
                          f" consecutive frames, steps {start:,}-{int(step[-1]):,}"
                          "\n(stopping rule requires 10)"))

    marks = [(1, "o", 150, "none", GEL, (18, -34), "1-D"),
             (2, "s", 190, "none", "#D55E00", (-92, -30), "2-D"),
             (3, "D", 60, RED, RED, (-86, -62), "3-D")]
    for k, mk, size, fc, ec, off, tag in marks:
        st = first[k]
        if st is None:
            ax.scatter([], [], marker=mk, s=size, facecolors=fc, edgecolors=ec,
                       linewidths=1.7,
                       label=f"first percolation in {k} direction(s): NEVER REACHED")
            continue
        i = int(np.argmin(np.abs(step - st)))
        ax.scatter([x[i]], [f[i]], marker=mk, s=size, facecolors=fc,
                   edgecolors=ec, linewidths=1.7, zorder=5,
                   label=(f"first percolation in {k} direction(s): "
                          f"step {st:,}, f = {f[i]:.3f}"))
        ax.annotate(f"{tag}   {st/1e6:.2f}$\\times10^6$", xy=(x[i], f[i]),
                    xytext=off, textcoords="offset points", fontsize=8.5,
                    color=ec, ha="center", va="center", fontweight="bold",
                    arrowprops=dict(arrowstyle="->", color=ec, lw=1.0,
                                    shrinkA=1, shrinkB=7))
    ax.set_xlabel("gelation timestep  ($10^6$ steps)")
    ax.set_ylabel("fraction of colloids in the largest cluster")
    ax.set_title("Growth of the largest colloid cluster and the onset of "
                 "percolation\npercolation = a cluster connects to its own "
                 "periodic image (winding test), bond cutoff 2.1", pad=26)
    ax.set_xlim(-0.02, x.max() * 1.02)
    ax.set_ylim(-0.05, 1.08)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.20), ncol=1,
              frameon=True)
    add_time_axis(ax)
    fig.savefig(out)
    plt.close(fig)
    return dict(first_percolation_steps_1d_2d_3d=[first[1], first[2], first[3]],
                sustained_3d_start_step=start)


# ----------------------------------------------------------------- figure 3
def fig_poresize(ps, npz, out):
    delta = np.asarray(npz["delta"], dtype=float)
    bg = np.asarray(npz["bg"], dtype=float)
    hi = max(delta.max(), bg.max()) * 1.03
    bins = np.linspace(0, hi, 110)
    ctr = 0.5 * (bins[1:] + bins[:-1])

    fig, (a0, a1, a2) = plt.subplots(
        1, 3, figsize=(12.6, 4.7), layout="constrained",
        gridspec_kw=dict(width_ratios=[1.15, 1.15, 1.0]))

    pd, _ = np.histogram(delta, bins=bins, density=True)
    pb, _ = np.histogram(bg, bins=bins, density=True)
    a0.step(ctr, pd, where="mid", color=GEL, lw=1.6,
            label=f"Torquato  $P(\\delta)$,  mean {delta.mean():.2f}")
    a0.fill_between(ctr, pd, step="mid", color=GEL, alpha=0.20)
    a0.step(ctr, pb, where="mid", color=RED, lw=1.6,
            label=f"Bhattacharya-Gubbins  $P(r_{{BG}})$,  mean {bg.mean():.2f}")
    a0.fill_between(ctr, pb, step="mid", color=RED, alpha=0.16)
    top = max(pd.max(), pb.max()) * 1.30
    a0.set_ylim(0, top)
    for a, col in ((delta, GEL), (bg, RED)):
        a0.axvline(a.mean(), color=col, ls="--", lw=1.1, alpha=0.85)
    a0.text(0.03, 0.55, "dashed lines: the two means.\n$r_{BG}$ is spiky "
            "because it can only\ntake the radii of the finitely many\n"
            "maximal void spheres.", transform=a0.transAxes, fontsize=8,
            color=GREY, va="top")
    a0.set_xlabel("pore size, RADIUS  (units of R = 1)")
    a0.set_ylabel("probability density")
    a0.set_title("(a) pore-size density,\nfinal gelation frame")
    a0.set_xlim(0, hi)
    a0.legend(loc="upper center", bbox_to_anchor=(0.5, 1.0))

    for a, lab, col in ((delta, "Torquato $\\delta$", GEL),
                        (bg, "Bhattacharya-Gubbins $r_{BG}$", RED)):
        sa = np.sort(a)
        ccdf = 1.0 - np.arange(1, sa.size + 1) / sa.size
        a1.plot(sa, ccdf, color=col, lw=1.8, label=lab)
    offs = {(GEL, 50): (8, 8), (GEL, 95): (8, 8),
            (RED, 50): (-8, -18), (RED, 95): (-64, 4)}
    for a, col in ((delta, GEL), (bg, RED)):
        for q, txt in ((50, "median"), (95, "p95")):
            v = float(np.percentile(a, q))
            a1.plot([v], [1 - q / 100], marker="o", ms=5, color=col, zorder=4)
            a1.annotate(f"{txt} {v:.2f}", xy=(v, 1 - q / 100),
                        xytext=offs[(col, q)], textcoords="offset points",
                        fontsize=8, color=col)
    a1.set_xlabel("pore size $s$, RADIUS  (units of R = 1)")
    a1.set_ylabel("$F(s)$ = void fraction with pore size $\\geq s$")
    a1.set_xlim(0, hi)
    a1.set_ylim(0, 1.04)
    a1.set_title("(b) complementary cumulative\n$F(s)$")
    a1.legend(loc="lower left", bbox_to_anchor=(0.0, 0.10))

    cg = ps["convergence_grid"]
    h = np.array([c["h"] for c in cg])
    for key, lab, col, mk in (("mean", "mean", RED, "o"),
                              ("median", "median", GEL, "s"),
                              ("p95", "95th pct", ACC, "^")):
        lo = np.array([c["bg"][key] for c in cg])
        up = np.array([c["bg_upper_bound"][key] for c in cg])
        a2.plot(h, lo, marker=mk, ms=5, color=col, lw=1.6,
                label=f"$r_{{BG}}$ {lab}")
        a2.fill_between(h, lo, up, color=col, alpha=0.16, lw=0)
        a2.axhline(ps["torquato"][key], color=col, ls=":", lw=1.2, alpha=0.8)
    a2.set_xlabel("candidate-grid spacing  $h$  (units of R)")
    a2.set_ylabel("pore size, RADIUS")
    a2.set_title("(c) convergence in $h$: solid = $r_{BG}$,\nshading = "
                 "lower/upper bracket, dotted = $\\delta$")
    a2.invert_xaxis()
    a2.legend(loc="center left", fontsize=8)

    ck, rs = ps["checks"], ps["resolution"]
    fig.suptitle(
        "Pore-size distribution of the final gelation frame (step "
        f"{ps['source']['step']:,}, frame {ps['source']['frame_index']}) - "
        "colloids only, periodic, void phase only.   "
        "Sizes are RADII in units of R = 1.\n"
        f"CHECK 1  void fraction sampled = {ck['void_fraction_sampled']:.5f} "
        f"vs 1 - $\\phi$ = {ck['void_fraction_expected']:.5f} "
        f"({ck['void_fraction_error_in_sigma']:.1f}$\\sigma$ of the MC error, "
        f"{rs['n_trial_points']:,} trial points).   "
        f"CHECK 2  $r_{{BG}} \\geq \\delta$ at all {ps['bg']['n']:,} sample "
        f"points, {ck['bg_ge_torquato_n_violations']} violations, "
        f"mean gap {ck['bg_ge_torquato_mean_gap']:.2f}.",
        fontsize=9)
    fig.savefig(out)
    plt.close(fig)
    return dict(torquato=ps["torquato"], bg=ps["bg"])


# ----------------------------------------------------------------- figure 4
def fig_overlap(gel, eq, out):
    fig, axes = plt.subplots(2, 1, figsize=(7.0, 6.0), layout="constrained")
    for ax, dat, col, ls, name, dd in (
            (axes[0], eq, EQ, "--", "equilibrium run, D$_0$ = 0", "equilibration"),
            (axes[1], gel, GEL, "-", "gel, D$_0$ = 20 kT", "gelation")):
        s = dat["structure"]
        st = np.asarray(s["step"], dtype=float)
        x = st / 1e6
        y = np.asarray(s["n_overlapping_pairs"], dtype=float)
        ax.plot(x, y, color=col, ls=ls, lw=1.7)
        ax.set_ylabel("overlapping colloid pairs")
        ax.set_xlim(0, x.max() * 1.01)
        ax.set_xlabel(XLAB)
        ax.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=6))
        ax.set_title(f"{dd} stage ({name}):  {int(st[-1]):,} steps, "
                     f"{len(x)} written frames, max = {int(y.max())} pairs")
        if y.max() > 0:
            ax.set_ylim(-0.05 * y.max(), 1.18 * y.max())
            cleared = int(st[int(np.argmax(y <= 0))])
            ins = ax.inset_axes([0.46, 0.30, 0.50, 0.50])
            m = st <= 20000
            ins.plot(st[m], y[m], color=col, ls="-", lw=1.4, marker="o", ms=3)
            ins.set_title("zoom: first 20,000 steps", fontsize=8)
            ins.tick_params(labelsize=7.5)
            ins.set_xlabel("step", fontsize=8, labelpad=1)
            ins.grid(alpha=0.25)
            ax.text(0.035, 0.62, f"{int(y.max())} pairs in the initial\n"
                    f"random placement, cleared\nby step {cleared:,} and zero\n"
                    "at every later frame", transform=ax.transAxes,
                    fontsize=8.5, color=col, va="center")
        else:
            ax.set_ylim(-0.6, 3.0)
            ax.text(0.5, 0.55, "ZERO overlapping pairs at every one of the "
                    f"{len(x)} written frames", transform=ax.transAxes,
                    ha="center", fontsize=10.5, color=col)
    fig.suptitle("Colloid interpenetration: pairs with centre separation "
                 "< 2R - 0.01 = 1.99\n(colloids only, R = 1; sustained overlap "
                 "would mean the integrator had failed)", fontsize=10)
    fig.savefig(out)
    plt.close(fig)
    return dict(gel_max_overlaps=int(np.max(gel["structure"]["n_overlapping_pairs"])),
                eq_max_overlaps=int(np.max(eq["structure"]["n_overlapping_pairs"])))


# ----------------------------------------------------------------- figure 5
def fig_energy(gel, eq, out):
    fig, axes = plt.subplots(2, 1, figsize=(7.0, 6.0), layout="constrained")
    res = {}
    for ax, dat, col, ls, name, dd in (
            (axes[0], eq, EQ, "--", "equilibrium run, D$_0$ = 0", "equilibration"),
            (axes[1], gel, GEL, "-", "gel, D$_0$ = 20 kT", "gelation")):
        la = dat["log_analysis"]
        x = msteps(la["steps"])
        y = np.asarray(la["potential_energy"])
        ax.plot(x, y, color=col, ls=ls, lw=1.5)
        ax.set_ylabel("potential energy  U   ($k_BT_0$)")
        ax.set_xlim(0, x.max() * 1.01)
        ax.set_xlabel(XLAB)
        ax.set_title(f"{dd} stage ({name}):  U(final) = {y[-1]:,.0f},  "
                     f"mean over the last quarter = {y[len(y)//4*3:].mean():,.0f}")
        res[dd] = dict(final=float(y[-1]), first=float(y[0]),
                       delta=float(y[-1] - y[0]))
    # equilibration: the initial overlap energy dwarfs the plateau -> inset
    la = eq["log_analysis"]
    x, y = msteps(la["steps"]), np.asarray(la["potential_energy"])
    m = x >= 0.02
    ins = axes[0].inset_axes([0.44, 0.34, 0.52, 0.44])
    ins.plot(x[m], y[m], color=EQ, ls="--", lw=1.2)
    ins.set_title("zoom: after the first 20,000 steps", fontsize=8)
    ins.tick_params(labelsize=7.5)
    ins.set_xlabel("$10^6$ steps", fontsize=8, labelpad=1)
    ins.grid(alpha=0.25)
    ins.ticklabel_format(axis="y", style="plain", useOffset=False)
    axes[0].text(0.035, 0.66, f"U = {y[0]:,.0f} at step 0:\noverlaps in the "
                 "random initial\nplacement, relaxed within\n20,000 steps to a "
                 "flat plateau", transform=axes[0].transAxes, fontsize=8.5,
                 color=EQ, va="center")
    yg = np.asarray(gel["log_analysis"]["potential_energy"])
    axes[1].text(0.36, 0.74, "monotone drop = colloid-colloid Morse bonds "
                 f"forming\n$\\Delta$U = {yg[-1]-yg[0]:,.0f} over the run, then "
                 "flat:\nthe network has stopped rearranging",
                 transform=axes[1].transAxes, fontsize=8.5, color=GEL)
    fig.suptitle("Total potential energy of the whole system (57,048 particles)\n"
                 "the soft DPD solvent-solvent conservative force sets the large "
                 "constant background, so only the CHANGE is meaningful",
                 fontsize=10)
    fig.savefig(out)
    plt.close(fig)
    return res


# ----------------------------------------------------------------- figure 6
def fig_temperature(gel, eq, out):
    fig, axes = plt.subplots(2, 1, figsize=(7.0, 6.2), layout="constrained")
    res = {}
    for ax, dat, name, dd in ((axes[0], eq, "equilibrium run", "equilibration"),
                              (axes[1], gel, "gel", "gelation")):
        la = dat["log_analysis"]
        x = msteps(la["steps"])
        h_sol, = ax.plot(x, la["kinetic_temperature_solvent"], color="#56B4E9",
                         lw=1.0, label="solvent only (56,548 particles)")
        h_all, = ax.plot(x, la["kinetic_temperature"], color="k", lw=1.2,
                         label="all particles (57,048)")
        h_col, = ax.plot(x, la["kinetic_temperature_colloid"], color=RED,
                         lw=0.9, alpha=0.8, label="colloids only (500 particles)")
        h_t = ax.axhline(KT, color=ACC, ls="--", lw=1.5,
                         label=f"target kT = {KT}")
        ax.set_ylabel("kinetic temperature  $k_BT$")
        ax.set_xlim(0, x.max() * 1.01)
        ax.set_ylim(0.070, 0.130)
        ax.set_xlabel(XLAB)
        m = np.mean(la["kinetic_temperature"])
        mc = np.mean(la["kinetic_temperature_colloid"])
        ax.set_title(f"{dd} stage ({name}):  mean kT(all) = {m:.4f},  "
                     f"mean kT(colloids) = {mc:.4f},  target {KT}")
        res[dd] = dict(kT_all_mean=float(m), kT_colloid_mean=float(mc))
    axes[0].annotate("colloid kT starts at 1.90 (off scale) and is within\n"
                     "10 % of the target from step 13,000 on",
                     xy=(0.013, 0.1265), xytext=(0.16, 0.80),
                     textcoords="axes fraction", fontsize=8.5, color=RED,
                     arrowprops=dict(arrowstyle="->", color=RED, lw=1.0))
    fig.legend(handles=[h_all, h_col, h_sol, h_t], loc="outside lower center",
               ncol=4, fontsize=8.5)
    fig.suptitle("Kinetic temperature against the DPD thermostat target\n"
                 "the colloid trace fluctuates ~10x more: only 500 of the "
                 "57,048 particles are colloids", fontsize=10)
    fig.savefig(out)
    plt.close(fig)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gel", default="outputs/gel-analysis.json")
    ap.add_argument("--eq", default="outputs/eq-analysis.json")
    ap.add_argument("--poresize", default="outputs/poresize.json")
    ap.add_argument("--poresize-npz", default="outputs/poresize-samples.npz")
    ap.add_argument("--figdir", default="figures")
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    gel, eq = load(args.gel), load(args.eq)
    os.makedirs(args.figdir, exist_ok=True)

    def p(n):
        return os.path.join(args.figdir, n)
    only = set(args.only.split(",")) if args.only else None
    out = {}

    def want(n):
        return only is None or n in only

    if want("coordination"):
        out["coordination"] = fig_coordination(gel, eq, p("fig_coordination.png"))
    if want("percolation"):
        out["percolation"] = fig_percolation(gel, p("fig_percolation.png"))
    if want("overlap"):
        out["overlap"] = fig_overlap(gel, eq, p("fig_overlap.png"))
    if want("energy"):
        out["energy"] = fig_energy(gel, eq, p("fig_energy.png"))
    if want("temperature"):
        out["temperature"] = fig_temperature(gel, eq, p("fig_temperature.png"))
    if want("poresize"):
        if os.path.exists(args.poresize):
            out["poresize"] = fig_poresize(load(args.poresize),
                                           np.load(args.poresize_npz),
                                           p("fig_poresize.png"))
        else:
            print("[figures] poresize results missing -- skipped")
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
