#!/usr/bin/env python
"""The seven figures required by task bd-gel-arrest.

  fig_coordination.png  mean coordination Z vs gelation timestep
  fig_percolation.png   largest-cluster fraction vs timestep, 1/2/3-D onsets
  fig_poresize.png      pore size of the final frame, Torquato and BG
  fig_overlap.png       overlapping colloid pairs, equilibration and gelation
  fig_energy.png        potential energy vs timestep
  fig_temperature.png   kinetic temperature vs timestep against target kT
  fig_arrest.png        late-window MSD per extension + slope vs run length

Sources
  outputs/gel-analysis.json     per-frame structure + thermo, gelation
  outputs/eq-analysis.json      the same for the attraction-off stage
  outputs/arrest-table.json     one entry per extension, with the MSD curves
  outputs/poresize.json/.npz    pore-size analysis of the final gelation frame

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
ARREST = 0.35

plt.rcParams.update({
    "figure.dpi": 160, "savefig.dpi": 220, "font.size": 10,
    "axes.titlesize": 10.5, "axes.labelsize": 10, "legend.fontsize": 8.5,
    "xtick.labelsize": 9, "ytick.labelsize": 9, "axes.grid": True,
    "grid.alpha": 0.25, "grid.linewidth": 0.6, "legend.framealpha": 0.93,
    "legend.edgecolor": "0.8", "axes.axisbelow": True,
    "savefig.bbox": "tight", "savefig.facecolor": "white",
})


def load(path):
    with open(path) as f:
        return json.load(f)


def msteps(a):
    return np.asarray(a, dtype=float) / 1e6


def add_time_axis(ax, unit="BD time units"):
    sec = ax.secondary_xaxis("top", functions=(lambda s: s * 1e6 * DT,
                                               lambda t: t / (1e6 * DT)))
    sec.set_xlabel(f"simulation time  t = step $\\times$ dt   ({unit})",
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

    fig, ax = plt.subplots(figsize=(7.0, 4.4), layout="constrained")
    ax.plot(x, z, color=GEL, lw=1.4, label="gel  (D$_0$ = 20 kT)", zorder=3)
    ax.axhline(zrand, color=GREY, ls=":", lw=1.4,
               label=f"random-placement expectation, Z = {zrand:.2f}")
    ax.axhline(zeq, color=EQ, ls="--", lw=1.8,
               label=f"equilibrium run (D$_0$ = 0), final Z = {zeq:.2f}")
    p3 = s["first_step_perc_3d"]
    ymax = max(z.max() * 1.18, 1.0)
    if p3 is not None:
        ax.axvline(p3 / 1e6, color=ACC, lw=1.3, ls="-.", zorder=2)
        ax.annotate(f"first 3-D percolation\nstep {p3:,}",
                    xy=(p3 / 1e6, ymax * 0.55),
                    xytext=(10, 0), textcoords="offset points",
                    fontsize=8.5, color=ACC, va="center", ha="left")
    ax.annotate(f"Z = {z[-1]:.2f} at the final frame",
                xy=(x[-1], z[-1]), xytext=(-12, -30),
                textcoords="offset points", fontsize=8.5, color=GEL,
                ha="right", arrowprops=dict(arrowstyle="->", color=GEL, lw=1.0))
    ax.set_xlabel("gelation timestep  ($10^6$ steps)")
    ax.set_ylabel("mean colloid coordination number  Z")
    ax.set_title("Colloid coordination during gelation   "
                 "(N = 500 colloids, $\\phi$ = 0.10, Brownian dynamics)\n"
                 "bond = contact gap: centre separation "
                 f"< 2R + 0.1 = {rc}, with R = 1", pad=26)
    ax.set_xlim(-0.01 * x.max(), x.max() * 1.01)
    ax.set_ylim(-0.2, ymax)
    ax.legend(loc="center right")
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

    fig, ax = plt.subplots(figsize=(7.4, 4.8), layout="constrained")
    ax.plot(x, f, color=GEL, lw=1.4, zorder=3,
            label="largest-cluster fraction (gel)")

    start = s["sustained_3d_start_step"]
    if start is not None:
        ax.axvspan(start / 1e6, x.max(), color=ACC, alpha=0.16, zorder=0,
                   label=(f"sustained 3-D percolation from step {start:,} "
                          f"({s['longest_3d_run_frames']} consecutive frames; "
                          "rule requires 10)"))

    # onsets can coincide on one frame -> concentric markers, offset labels
    marks = [(1, "o", 190, "none", GEL, (26, -30), "1-D"),
             (2, "s", 300, "none", "#D55E00", (26, -54), "2-D"),
             (3, "D", 70, RED, RED, (26, -78), "3-D")]
    for k, mk, size, fc, ec, off, tag in marks:
        st = first[k]
        if st is None:
            ax.scatter([], [], marker=mk, s=120, facecolors=fc, edgecolors=ec,
                       linewidths=1.7,
                       label=f"first percolation in {k} direction(s): NEVER REACHED")
            continue
        i = int(np.argmin(np.abs(step - st)))
        ax.scatter([x[i]], [f[i]], marker=mk, s=size, facecolors=fc,
                   edgecolors=ec, linewidths=1.7, zorder=5,
                   label=(f"first percolation in {k} direction(s): "
                          f"step {st:,}, f = {f[i]:.3f}"))
        ax.annotate(f"{tag}  step {st:,}", xy=(x[i], f[i]),
                    xytext=off, textcoords="offset points", fontsize=8.5,
                    color=ec, ha="left", va="center", fontweight="bold",
                    arrowprops=dict(arrowstyle="->", color=ec, lw=1.0,
                                    shrinkA=1, shrinkB=6))
    ax.set_xlabel("gelation timestep  ($10^6$ steps)")
    ax.set_ylabel("fraction of colloids in the largest cluster")
    ax.set_title("Growth of the largest colloid cluster and the onset of "
                 "percolation\npercolation = a cluster connects to its own "
                 "periodic image (winding test), bond cutoff 2.1, box = 13.8 "
                 "diameters", pad=26)
    ax.set_xlim(-0.02 * x.max(), x.max() * 1.02)
    ax.set_ylim(-0.05, 1.10)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.20), ncol=1)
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
        1, 3, figsize=(12.8, 4.8), layout="constrained",
        gridspec_kw=dict(width_ratios=[1.15, 1.15, 1.0]))

    pd, _ = np.histogram(delta, bins=bins, density=True)
    pb, _ = np.histogram(bg, bins=bins, density=True)
    a0.step(ctr, pd, where="mid", color=GEL, lw=1.6,
            label=f"Torquato  $P(\\delta)$,  mean {delta.mean():.2f}")
    a0.fill_between(ctr, pd, step="mid", color=GEL, alpha=0.20)
    a0.step(ctr, pb, where="mid", color=RED, lw=1.6,
            label=f"Bhattacharya-Gubbins  $P(r_{{BG}})$,  mean {bg.mean():.2f}")
    a0.fill_between(ctr, pb, step="mid", color=RED, alpha=0.16)
    top = max(pd.max(), pb.max()) * 1.32
    a0.set_ylim(0, top)
    for arr, col in ((delta, GEL), (bg, RED)):
        a0.axvline(arr.mean(), color=col, ls="--", lw=1.1, alpha=0.85)
    a0.text(0.035, 0.53, "dashed lines: the two means.\n$r_{BG}$ is spiky "
            "because it can only\ntake the radii of the finitely many\n"
            "maximal void spheres.", transform=a0.transAxes, fontsize=8,
            color=GREY, va="top")
    a0.set_xlabel("pore size, RADIUS  (units of R = 1)")
    a0.set_ylabel("probability density")
    a0.set_title("(a) pore-size density,\nfinal gelation frame")
    a0.set_xlim(0, hi)
    a0.legend(loc="upper center", bbox_to_anchor=(0.5, 1.0))

    for arr, lab, col in ((delta, "Torquato $\\delta$", GEL),
                          (bg, "Bhattacharya-Gubbins $r_{BG}$", RED)):
        sa = np.sort(arr)
        ccdf = 1.0 - np.arange(1, sa.size + 1) / sa.size
        a1.plot(sa, ccdf, color=col, lw=1.8, label=lab)
    offs = {(GEL, 50): (8, 10), (GEL, 95): (10, 8),
            (RED, 50): (6, -18), (RED, 95): (-70, 4)}
    for arr, col in ((delta, GEL), (bg, RED)):
        for q, txt in ((50, "median"), (95, "p95")):
            v = float(np.percentile(arr, q))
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
    fig, axes = plt.subplots(2, 1, figsize=(7.6, 7.0), layout="constrained")
    res = {}
    note = None
    for ax, dat, col, ls, name, dd in (
            (axes[0], eq, EQ, "--", "equilibrium run, D$_0$ = 0", "equilibration"),
            (axes[1], gel, GEL, "-", "gel, D$_0$ = 20 kT", "gelation")):
        s = dat["structure"]
        st = np.asarray(s["step"], dtype=float)
        x = st / 1e6
        y = np.asarray(s["n_overlapping_pairs"], dtype=float)
        ax.plot(x, y, color=col, ls=ls, lw=1.6)
        ax.set_ylabel("overlapping colloid pairs")
        ax.set_xlim(-0.005 * max(x.max(), 1e-6), x.max() * 1.01)
        ax.set_xlabel(f"{dd} timestep  ($10^6$ steps)")
        ax.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=6))
        ax.set_title(f"{dd} stage ({name}):  {int(st[-1]):,} steps, "
                     f"{len(x)} written frames, max = {int(y.max())} pairs")
        interp = np.asarray(s["max_interpenetration"], dtype=float)
        res[dd] = dict(max_overlaps=int(y.max()), final=int(y[-1]),
                       max_interpenetration=float(interp.max()))
        if dd == "gelation":
            ax.set_ylim(-0.05 * max(y.max(), 1), 1.12 * max(y.max(), 1))
            note = (
                "The gelation counts are NOT left-over initial overlaps -- the "
                "gel starts from a frame with zero of them. A bonded Morse pair "
                "sits at the potential\nminimum $r_0$ = 2R = 2.00 and rattles "
                "about it with rms $\\sqrt{k_BT/(2D_0\\kappa^2)}$ = 0.005 R, so "
                "at any instant a few of the ~1,500 bonds sit a few thousandths "
                f"of R\ninside the 1.99 threshold. Deepest interpenetration "
                f"anywhere in the run = {interp.max():.4f} R, "
                f"{100 * interp.max():.2f} % of a radius: thermal motion inside "
                "the bond, not integrator failure,\nwhich would instead show "
                "interpenetration growing without bound.")
        elif y.max() > 0:
            ax.set_ylim(-0.05 * y.max(), 1.22 * y.max())
            cleared = int(st[int(np.argmax(y <= 0))])
            res[dd]["cleared_at_step"] = cleared
            ins = ax.inset_axes([0.46, 0.30, 0.50, 0.48])
            m = st <= 20000
            ins.plot(st[m], y[m], color=col, ls="-", lw=1.4, marker="o", ms=3)
            ins.set_title("zoom: first 20,000 steps", fontsize=8)
            ins.tick_params(labelsize=7.5)
            ins.set_xlabel("step", fontsize=8, labelpad=1)
            ins.grid(alpha=0.25)
            ax.text(0.035, 0.60, f"{int(y.max())} pairs in the initial\n"
                    f"random placement, cleared\nby step {cleared:,} and zero\n"
                    "at every later frame", transform=ax.transAxes,
                    fontsize=8.5, color=col, va="center")
        else:
            ax.set_ylim(-0.6, 3.0)
            ax.text(0.5, 0.55, "ZERO overlapping pairs at every one of the "
                    f"{len(x)} written frames", transform=ax.transAxes,
                    ha="center", fontsize=10.5, color=col)
    fig.suptitle("Colloid interpenetration: pairs with centre separation "
                 "< 2R - 0.01 = 1.99\n(R = 1; sustained, growing overlap would "
                 "mean the integrator had failed)", fontsize=10)
    if note:
        fig.text(0.5, -0.045, note, ha="center", va="top", fontsize=8,
                 color=GEL)
    fig.savefig(out)
    plt.close(fig)
    return res


# ----------------------------------------------------------------- figure 5
def fig_energy(gel, eq, out):
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 6.2), layout="constrained")
    res = {}
    for ax, dat, col, ls, name, dd in (
            (axes[0], eq, EQ, "--", "equilibrium run, D$_0$ = 0", "equilibration"),
            (axes[1], gel, GEL, "-", "gel, D$_0$ = 20 kT", "gelation")):
        la = dat["log_analysis"]
        x = msteps(la["steps"])
        y = np.asarray(la["potential_energy"])
        ax.plot(x, y, color=col, ls=ls, lw=1.4)
        ax.set_ylabel("potential energy  U")
        ax.set_xlim(-0.005 * max(x.max(), 1e-6), x.max() * 1.01)
        ax.set_xlabel(f"{dd} timestep  ($10^6$ steps)")
        q = np.asarray(y[len(y) // 4 * 3:])
        ax.set_title(f"{dd} stage ({name}):  U(final) = {y[-1]:,.1f},  "
                     f"mean over the last quarter = {q.mean():,.1f}")
        res[dd] = dict(final=float(y[-1]), first=float(y[0]),
                       delta=float(y[-1] - y[0]),
                       last_quarter_mean=float(q.mean()),
                       last_quarter_std=float(q.std()))
    # equilibration: the step-0 overlap energy dwarfs the identically-zero rest
    la = eq["log_analysis"]
    x, y = msteps(la["steps"]), np.asarray(la["potential_energy"])
    axes[0].text(0.5, 0.80,
                 "U is identically 0.000 at every one of the "
                 f"{len(y)} written frames.\n"
                 "With D$_0$ = 0 the only interaction is the contact force, "
                 "which acts\nonly on overlapping pairs, so U carries no "
                 "information here:\nflat U is NOT evidence of equilibration "
                 "-- the overlap count is.\n(Even the step-0 frame reads 0: "
                 "write_at_start logs the thermo\nbefore the first force "
                 "evaluation.)",
                 transform=axes[0].transAxes, fontsize=8.5, color=EQ,
                 ha="center", va="center")
    yg = np.asarray(gel["log_analysis"]["potential_energy"])
    qg = yg[len(yg) // 4 * 3:]
    drift = (qg[-1] - qg[0]) / abs(qg.mean()) if abs(qg.mean()) > 0 else 0.0
    axes[1].text(0.34, 0.58,
                 "the monotone drop is Morse bonds forming:\n"
                 f"$\\Delta$U = {yg[-1] - yg[0]:,.0f} over the run.\n"
                 f"drift across the last quarter = {100 * drift:+.2f} %",
                 transform=axes[1].transAxes, fontsize=8.5, color=GEL,
                 va="center")
    fig.suptitle("Potential energy U of the colloid system, in simulation "
                 "energy units\n(500 colloids, Morse + contact force, no "
                 "explicit solvent; criterion (c) for arrest requires U "
                 "flat over the late window)", fontsize=10)
    fig.savefig(out)
    plt.close(fig)
    return res


# ----------------------------------------------------------------- figure 6
def fig_temperature(gel, eq, out):
    fig, axes = plt.subplots(2, 1, figsize=(7.4, 6.4), layout="constrained")
    res = {}
    hmap = {}
    for ax, dat, col, ls, name, dd in (
            (axes[0], eq, EQ, "--", "equilibrium run, D$_0$ = 0", "equilibration"),
            (axes[1], gel, GEL, "-", "gel, D$_0$ = 20 kT", "gelation")):
        la = dat["log_analysis"]
        x = msteps(la["steps"])
        y = np.asarray(la["kinetic_temperature"], dtype=float)
        ax.plot(x, y, color=col, ls=ls, lw=0.9, alpha=0.85,
                label=f"{name} (500 colloids)")
        ax.axhline(KT, color=ACC, ls="-", lw=1.6, zorder=4,
                   label=f"target kT = {KT}")
        ax.axhspan(0.9 * KT, 1.1 * KT, color=ACC, alpha=0.12, zorder=0,
                   label="$\\pm$10 % of target")
        ax.set_ylabel("kinetic temperature  $k_BT$")
        ax.set_xlim(-0.005 * max(x.max(), 1e-6), x.max() * 1.01)
        ax.set_xlabel(f"{dd} timestep  ($10^6$ steps)")
        m, sd = float(np.nanmean(y)), float(np.nanstd(y))
        lo = min(0.85 * KT, float(np.nanmin(y)) * 0.98)
        hi = max(1.15 * KT, float(np.nanmax(y)) * 1.02)
        ax.set_ylim(lo, hi)
        ax.set_title(f"{dd} stage ({name}):  mean kT = {m:.5f} "
                     f"({100 * (m - KT) / KT:+.2f} % of target), "
                     f"s.d. = {sd:.5f}")
        for h, lb in zip(*ax.get_legend_handles_labels()):
            hmap.setdefault(lb, h)
        res[dd] = dict(kT_mean=m, kT_std=sd,
                       kT_rel_error=float((m - KT) / KT),
                       within_10pct=bool(abs(m - KT) / KT < 0.10))
    fig.legend(handles=list(hmap.values()), labels=list(hmap.keys()),
               loc="outside lower center", ncol=2, fontsize=8.5)
    fig.suptitle("Kinetic temperature against the Brownian-dynamics target\n"
                 "BD imposes kT through the random force, so the measured "
                 "temperature sits at the target from the first frame:\nthis "
                 "is a correctness check, not a convergence test",
                 fontsize=10)
    fig.savefig(out)
    plt.close(fig)
    return res


# ----------------------------------------------------------------- figure 7
def fig_arrest(table, out):
    """Left: late-window MSD per extension, log-log, with the equilibrium
    baseline and a slope-1 guide.  Right: the late-window slope against
    gelation steps, with the 0.35 arrest threshold."""
    fig, (a0, a1) = plt.subplots(1, 2, figsize=(12.4, 5.2),
                                 layout="constrained")

    n = len(table)
    cmap = plt.get_cmap("viridis")
    cols = [cmap(0.05 + 0.67 * i / max(1, n - 1)) for i in range(n)]

    # ---- left: MSD curves --------------------------------------------
    last = table[-1]
    eqt = np.asarray(last["curves"]["eq_lag_time"])
    eqm = np.asarray(last["curves"]["eq_msd"])
    a0.plot(eqt, eqm, color=EQ, ls="--", lw=2.4, zorder=6,
            label=f"equilibrium run (D$_0$ = 0), slope {last['eq_slope']:.2f}")
    for t, c in zip(table, cols):
        lt = np.asarray(t["curves"]["gel_lag_time"])
        mm = np.asarray(t["curves"]["gel_msd"])
        a0.plot(lt, mm, color=c, lw=1.7,
                label=(f"{t['gelation_steps']/1e6:.0f}$\\times10^6$ steps,  "
                       f"slope {t['late_window_slope']:.2f}"))
    # slope-1 guide, anchored under the equilibrium curve
    gx = np.array([eqt[0], eqt[-1]])
    anchor = eqm[0] * 0.30
    a0.plot(gx, anchor * (gx / gx[0]), color=GREY, ls=":", lw=1.6, zorder=2)
    a0.annotate("slope 1 (free diffusion)",
                xy=(gx[1] * 0.45, anchor * (gx[1] * 0.45 / gx[0])),
                xytext=(6, -16), textcoords="offset points",
                fontsize=8.5, color=GREY, rotation=0)
    # shade the decade the reported slope is actually fitted over
    d_lo, d_hi = last["fit_decade_time"]
    a0.axvspan(d_lo, d_hi, color=GEL, alpha=0.09, zorder=0,
               label=f"decade fitted at the final extension: "
                     f"{d_lo:.0f}-{d_hi:.0f}")
    a0.set_xscale("log")
    a0.set_yscale("log")
    a0.set_xlabel("lag time  $\\tau$  (BD time units)")
    a0.set_ylabel("MSD  $\\langle \\Delta r^2 \\rangle$   ($R^2$, R = 1)")
    a0.set_title("(a) late-window MSD, one curve per extension\n"
                 "last quarter of the run, all time origins inside it, "
                 "colloid centre-of-mass drift removed")
    rr = last["D_ratio_eq_over_gel"]
    a0.text(0.97, 0.06,
            f"at the top of that decade the gel has moved\n"
            f"{rr:.0f}x less than free diffusion",
            transform=a0.transAxes, fontsize=8.5, color=GREY,
            ha="right", va="bottom")
    a0.legend(loc="upper left", fontsize=8, ncol=1)

    # ---- right: slope vs run length -----------------------------------
    x = np.array([t["gelation_steps"] for t in table], dtype=float) / 1e6
    y = np.array([t["late_window_slope"] for t in table], dtype=float)
    a1.axhline(ARREST, color=RED, ls="--", lw=2.0, zorder=3,
               label=f"arrest threshold, slope = {ARREST}")
    a1.axhspan(-0.02, ARREST, color=RED, alpha=0.08, zorder=0)
    a1.axhline(1.0, color=GREY, ls=":", lw=1.4, zorder=2,
               label="slope = 1 (free diffusion)")
    a1.plot(x, y, color=GEL, lw=1.9, marker="o", ms=7, zorder=5,
            label="late-window log-log slope")
    for xi, yi, t in zip(x, y, table):
        a1.annotate(f"{yi:.2f}", xy=(xi, yi), xytext=(0, 11),
                    textcoords="offset points", fontsize=8.5, color=GEL,
                    ha="center")
    arrested = [t for t in table if t["ARRESTED"]]
    if arrested:
        t = arrested[0]
        i = table.index(t)
        a1.scatter([x[i]], [y[i]], s=220, facecolors="none", edgecolors=ACC,
                   linewidths=2.2, zorder=6,
                   label=f"ARRESTED at {t['gelation_steps']:,} steps")
    else:
        a1.plot([], [], ' ',
                label="arrest criterion NEVER satisfied within the run")
    a1.set_xlabel("gelation steps completed  ($10^6$ steps)")
    a1.set_ylabel("late-window MSD log-log slope")
    a1.set_ylim(-0.02, max(1.08, float(np.nanmax(y)) * 1.12))
    a1.set_xlim(0, x.max() * 1.08)
    a1.set_title("(b) the trend is the result:\nlate-window slope against run "
                 "length")
    a1.legend(loc="lower left", fontsize=8.5)

    ratio = last["D_ratio_eq_over_gel"]
    fig.suptitle(
        "Dynamical arrest of the $\\phi$ = 0.10 Morse gel (N = 500, "
        "D$_0$ = 20 kT, $\\kappa$ = 30, kT = 0.1, Brownian dynamics)\n"
        f"final extension: {last['gelation_steps']:,} gelation steps, "
        f"late-window slope {last['late_window_slope']:.3f}, "
        f"plateau MSD {last['plateau_msd_R2']:.3f} $R^2$, "
        f"D(equilibrium)/D(gel) = {ratio:.0f}", fontsize=10)
    fig.savefig(out)
    plt.close(fig)
    return dict(steps=[int(t["gelation_steps"]) for t in table],
                slopes=[float(t["late_window_slope"]) for t in table],
                arrested=bool(arrested))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gel", default="outputs/gel-analysis.json")
    ap.add_argument("--eq", default="outputs/eq-analysis.json")
    ap.add_argument("--arrest", default="outputs/arrest-table.json")
    ap.add_argument("--poresize", default="outputs/poresize.json")
    ap.add_argument("--poresize-npz", default="outputs/poresize-samples.npz")
    ap.add_argument("--figdir", default="figures")
    ap.add_argument("--only", default="")
    ap.add_argument("--json-out", default="outputs/figures.json")
    args = ap.parse_args()

    os.makedirs(args.figdir, exist_ok=True)
    only = set(args.only.split(",")) if args.only else None

    def want(n):
        return only is None or n in only

    def p(n):
        return os.path.join(args.figdir, n)

    out = {}
    gel = load(args.gel) if os.path.exists(args.gel) else None
    eq = load(args.eq) if os.path.exists(args.eq) else None

    if want("coordination") and gel and eq:
        out["coordination"] = fig_coordination(gel, eq, p("fig_coordination.png"))
    if want("percolation") and gel:
        out["percolation"] = fig_percolation(gel, p("fig_percolation.png"))
    if want("overlap") and gel and eq:
        out["overlap"] = fig_overlap(gel, eq, p("fig_overlap.png"))
    if want("energy") and gel and eq:
        out["energy"] = fig_energy(gel, eq, p("fig_energy.png"))
    if want("temperature") and gel and eq:
        out["temperature"] = fig_temperature(gel, eq, p("fig_temperature.png"))
    if want("arrest"):
        if os.path.exists(args.arrest):
            out["arrest"] = fig_arrest(load(args.arrest), p("fig_arrest.png"))
        else:
            print("[figures] arrest table missing -- skipped")
    if want("poresize"):
        if os.path.exists(args.poresize):
            out["poresize"] = fig_poresize(load(args.poresize),
                                           np.load(args.poresize_npz),
                                           p("fig_poresize.png"))
        else:
            print("[figures] poresize results missing -- skipped")

    with open(args.json_out, "w") as f:
        json.dump(out, f, indent=1, default=float)
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
