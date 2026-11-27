"""All figures for task solvent-kT.

  fig_solvent.png      the figure the task asks for: D(kT) log-log with the
                       fit and the four matched solvents, the local exponent,
                       the MSD curves that were fitted, and the compensated
                       MSD/(6t) plot on which the plateau IS D.
  fig_checks.png       the five validation studies on one sheet: kinetic
                       temperature, timestep, finite size (Yeh-Hummer),
                       DPDMorse vs stock DPD, 10x-long runs, and the
                       equilibration-protocol check.
  fig_msd.png          catalogue: MSD per temperature with the late-time
                       log-log slope and the regime classification.
  fig_temperature.png  catalogue: measured kinetic temperature.
  fig_energy.png       catalogue: potential and kinetic energy.
  fig_gofr.png         catalogue: g(r) at several kT (must collapse).
  fig_sofq.png         catalogue: S(q).
  fig_coordination.png catalogue: coordination number inside r_c vs kT.
  fig_poresize.png     catalogue: pore-size function for point beads.
  fig_percolation.png  catalogue, adapted: percolation vs connection distance.
  fig_clusters.png     catalogue, adapted: cluster statistics vs distance.
  fig_overlap.png      catalogue, adapted: bead interpenetration.
"""

import argparse
import glob
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

SOLVENT_COLOUR = {
    "water": "#1f77b4",
    "ethanol": "#2ca02c",
    "n-hexane": "#d62728",
    "olive-oil": "#9467bd",
}
SOLVENT_LABEL = {
    "water": "water", "ethanol": "ethanol",
    "n-hexane": "n-hexane", "olive-oil": "olive oil (TAG)",
}


def kt_colours(kts):
    cm = plt.get_cmap("viridis")
    lo, hi = math.log10(min(kts)), math.log10(max(kts))
    return {k: cm(0.04 + 0.78 * (math.log10(k) - lo) / (hi - lo)) for k in kts}


def load_json(p):
    with open(p) as fh:
        return json.load(fh)


def load_runs(pattern):
    recs = []
    for p in sorted(glob.glob(pattern)):
        recs.extend(load_json(p))
    return [r for r in recs if r.get("ok")]


# ------------------------------------------------------------------ main fig
def fig_solvent(an, runs, outdir):
    rows = an["table"]
    fit = an["fits"][an["best_fit"]]
    c = fit["coeffs"]
    kt = np.array([r["kT"] for r in rows])
    D = np.array([r["D"] for r in rows])
    Dsem = np.array([r["D_sem"] for r in rows])

    fig, axes = plt.subplots(2, 2, figsize=(13.0, 10.2))
    (axA, axB), (axC, axD) = axes

    # --- A: D(kT) with the fit and the matched solvents
    xs = np.linspace(math.log10(kt.min()), math.log10(kt.max()), 400)
    axA.plot(10**xs, 10**np.polyval(c, xs), "-", color="0.25", lw=2.0,
             zorder=2, label="cubic fit in log-log (used for the inversion)")
    lin = an["fits"]["global_deg1"]
    axA.plot(10**xs, 10**np.polyval(lin["coeffs"], xs), ":", color="0.55",
             lw=1.6, zorder=2,
             label=(f"single power law D $\\propto kT^{{{lin['coeffs'][0]:.3f}}}$ "
                    f"(off by up to {lin['max_residual_percent']:.0f}%)"))
    axA.errorbar(kt, D, yerr=np.maximum(Dsem, 1e-30), fmt="o", ms=5.0,
                 color="#0b5394", ecolor="#0b5394", capsize=2.5, lw=1.0,
                 zorder=4, label="measured, mean of 5 seeds ($\\pm$ s.e.m.)")

    for name, m in an["matched"].items():
        if "kT" not in m:
            continue
        col = SOLVENT_COLOUR[name]
        axA.plot([m["kT"]], [m["D_sim_units"]], "*", ms=16, color=col,
                 mec="white", mew=0.8, zorder=6)
        axA.plot([kt.min() * 0.5, m["kT"]], [m["D_sim_units"]] * 2, "--",
                 color=col, lw=1.0, alpha=0.75, zorder=3)
        axA.plot([m["kT"], m["kT"]], [D.min() * 0.2, m["D_sim_units"]], "--",
                 color=col, lw=1.0, alpha=0.75, zorder=3)
        axA.axvspan(m["kT_lo_total"], m["kT_hi_total"], color=col, alpha=0.13,
                    zorder=1, lw=0)
    axA.set_xscale("log")
    axA.set_yscale("log")
    axA.set_xlim(kt.min() * 0.5, kt.max() * 2)
    axA.set_ylim(D.min() * 0.2, D.max() * 3)
    axA.set_xlabel("$k_BT$  (DPD energy units)")
    axA.set_ylabel("$D$  ($r_c^2/\\tau$;  $1\\;r_c^2/\\tau = 10^{-6}$ m$^2$/s)")
    axA.set_title("(a)  measured $D(k_BT)$, the fit, and the four matched solvents",
                  fontsize=10.5, loc="left")
    axA.grid(alpha=0.25, which="both", lw=0.5)
    h, lab = axA.get_legend_handles_labels()
    for name, m in an["matched"].items():
        if "kT" not in m:
            continue
        h.append(Line2D([], [], marker="*", ls="none", ms=11,
                        color=SOLVENT_COLOUR[name]))
        lab.append(f"{SOLVENT_LABEL[name]}:  $k_BT$ = {m['kT']:.3g}")
    axA.legend(h, lab, fontsize=8.0, loc="upper left", framealpha=0.93)

    # --- B: local exponent
    ex = an["local_exponent_curve"]
    axB.plot([e["kT"] for e in ex], [e["n"] for e in ex], "-", color="0.25",
             lw=2.0, label="$n(k_BT)$ from the cubic fit")
    # finite-difference exponent straight from the data
    fd_k, fd_n = [], []
    for i in range(1, len(kt)):
        fd_k.append(math.sqrt(kt[i] * kt[i - 1]))
        fd_n.append(math.log(D[i] / D[i - 1]) / math.log(kt[i] / kt[i - 1]))
    axB.plot(fd_k, fd_n, "o", ms=4.0, color="#0b5394", alpha=0.8,
             label="finite difference between adjacent $k_BT$")
    axB.axhline(1.0, color="#c0392b", ls="--", lw=1.2,
                label="$n=1$: overdamped, $\\eta$ independent of $k_BT$")
    axB.axhline(0.5, color="#e67e22", ls="-.", lw=1.2,
                label="$n=1/2$: kinetic, $D \\propto \\sqrt{k_BT}$")
    for name, m in an["matched"].items():
        if "kT" not in m:
            continue
        axB.axvline(m["kT"], color=SOLVENT_COLOUR[name], lw=1.0, alpha=0.6)
    axB.set_xscale("log")
    axB.set_xlim(kt.min() * 0.5, kt.max() * 2)
    axB.set_ylim(0.35, 1.15)
    axB.set_xlabel("$k_BT$")
    axB.set_ylabel("local exponent  $n = \\mathrm{d}\\log D/\\mathrm{d}\\log k_BT$")
    axB.set_title("(b)  the exponent is not constant, so one power law will not do",
                  fontsize=10.5, loc="left")
    axB.grid(alpha=0.25, which="both", lw=0.5)
    axB.legend(fontsize=8.0, loc="lower right", framealpha=0.93)

    # --- C and D: the MSD curves that were fitted
    by_kt = {}
    for r in runs:
        k = r["meta"]["kT"]
        if k not in by_kt:
            by_kt[k] = r
    sel = sorted(by_kt)[::3]
    cols = kt_colours(sel)
    for k in sel:
        m = by_kt[k]["msd"]
        t = np.array(m["lag_time"])
        y = np.array(m["msd"])
        axC.plot(t, y, "-", color=cols[k], lw=1.6,
                 label=f"$k_BT$={k:.3g}  (slope {m['loglog_slope_late']:.2f})")
        axC.plot(t, 6 * m["D"] * t, ":", color=cols[k], lw=1.0)
        axD.plot(t, y / (6 * t), "-", color=cols[k], lw=1.6)
        axD.axhline(m["D"], color=cols[k], ls=":", lw=0.9)
    axC.plot([], [], ":", color="0.4", lw=1.0, label="fitted $6Dt$")
    axC.set_xscale("log")
    axC.set_yscale("log")
    axC.set_xlabel("lag time $t$  ($\\tau$)")
    axC.set_ylabel("MSD  ($r_c^2$)")
    axC.set_title("(c)  MSD, all time origins, centre-of-mass drift removed",
                  fontsize=10.5, loc="left")
    axC.grid(alpha=0.25, which="both", lw=0.5)
    axC.legend(fontsize=7.4, loc="upper left", ncol=2, framealpha=0.93)

    axD.set_xscale("log")
    axD.set_yscale("log")
    axD.set_xlabel("lag time $t$  ($\\tau$)")
    axD.set_ylabel("MSD$/(6t)$  ($r_c^2/\\tau$)")
    axD.set_title("(d)  compensated: a flat line IS the diffusion coefficient",
                  fontsize=10.5, loc="left")
    axD.grid(alpha=0.25, which="both", lw=0.5)

    fig.suptitle("DPD solvent, $N$ = 300, $\\rho$ = 3, $L$ = 4.642 $r_c$, "
                 "$A$ = 25 $k_BT/r_c$, $\\gamma$ = 4.5, $\\Delta t$ = 0.01, "
                 "$10^5$ steps  |  $r_c$ = 1 nm, $\\tau$ = 1 ps",
                 fontsize=11.5, y=0.985)
    fig.tight_layout(rect=[0, 0.0, 1, 0.965])
    p = os.path.join(outdir, "fig_solvent.png")
    fig.savefig(p, dpi=150)
    plt.close(fig)
    print("wrote", p)


# ------------------------------------------------------------------- checks
def fig_checks(an, outdir):
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 9.0))
    ax = axes.ravel()
    rows = an["table"]

    # 1 kinetic temperature
    kt = np.array([r["kT"] for r in rows])
    err = np.array([r["kT_rel_error"] for r in rows]) * 100
    sd = np.array([r["kT_measured_std"] / r["kT"] for r in rows]) * 100
    ax[0].errorbar(kt, err, yerr=sd, fmt="o", ms=5, color="#0b5394",
                   capsize=2.5, lw=1.0)
    ax[0].axhline(0, color="0.3", lw=1.0)
    ax[0].axhspan(-1, 1, color="#2ca02c", alpha=0.15, lw=0,
                  label="$\\pm$1% band")
    ax[0].set_xscale("log")
    ax[0].set_xlabel("requested $k_BT$")
    ax[0].set_ylabel("measured $k_BT$ error  (%)")
    ax[0].set_title("(a)  thermostat: measured kinetic temperature\n"
                    "against the requested $k_BT$", fontsize=10, loc="left")
    ax[0].grid(alpha=0.25, which="both", lw=0.5)
    ax[0].legend(fontsize=8.5)

    # 2 timestep
    dts = an.get("dt_study", {})
    for i, (k, rws) in enumerate(sorted(dts.items(),
                                        key=lambda kv: -float(kv[0]))):
        if not isinstance(rws, list):
            continue
        x = [r["dt"] for r in rws]
        y = [100 * (r["rel_to_dt0p01"] or 0.0) for r in rws]
        e = [100 * r["D_sem"] / r["D"] for r in rws]
        ax[1].errorbar(x, y, yerr=e, marker="o", ms=5, capsize=2.5, lw=1.3,
                       label=f"$k_BT$ = {float(k):.3g}")
    ax[1].axvline(0.01, color="#c0392b", ls="--", lw=1.2,
                  label="protocol $\\Delta t$ = 0.01")
    ax[1].axhline(0, color="0.3", lw=1.0)
    ax[1].set_xscale("log")
    ax[1].set_xlabel("$\\Delta t$")
    ax[1].set_ylabel("$D(\\Delta t)/D(0.01) - 1$  (%)")
    ax[1].set_title("(b)  timestep: how much of $D$ is a discretisation\n"
                    "artefact", fontsize=10, loc="left")
    ax[1].grid(alpha=0.25, which="both", lw=0.5)
    ax[1].legend(fontsize=8.5)

    # 3 finite size
    ss = an.get("size_study", {})
    for k, d in sorted(ss.items(), key=lambda kv: -float(kv[0])):
        if "rows" not in d:
            continue
        rws = sorted(d["rows"], key=lambda r: r["inv_L"])
        x = np.array([r["inv_L"] for r in rws])
        y = np.array([r["D"] for r in rws]) / d["D_infinite"]
        e = np.array([r["D_sem"] for r in rws]) / d["D_infinite"]
        p = ax[2].errorbar(x, y, yerr=e, marker="o", ms=5, capsize=2.5, lw=0,
                           elinewidth=1.0, label=f"$k_BT$ = {float(k):.3g}")
        xf = np.linspace(0, x.max() * 1.05, 20)
        ax[2].plot(xf, (d["D_infinite"] + d["slope_vs_invL"] * xf)
                   / d["D_infinite"], "-", lw=1.3,
                   color=p.lines[0].get_color())
    ax[2].axvline(1.0 / (300 / 3.0) ** (1 / 3), color="#c0392b", ls="--",
                  lw=1.2, label="the task's box, $N$=300")
    ax[2].axhline(1.0, color="0.3", lw=1.0)
    ax[2].set_xlabel("$1/L$  ($r_c^{-1}$)")
    ax[2].set_ylabel("$D(L)\\,/\\,D_\\infty$")
    ax[2].set_title("(c)  finite size: Yeh-Hummer $1/L$ extrapolation\n"
                    "($N$ = 300 to 4800 at fixed $\\rho$)", fontsize=10,
                    loc="left")
    ax[2].grid(alpha=0.25, lw=0.5)
    ax[2].legend(fontsize=8.5)

    # 4 DPDMorse vs DPD
    ps = an.get("pair_study", {})
    ks, rel, relerr = [], [], []
    for k, d in sorted(ps.items(), key=lambda kv: float(kv[0])):
        if "relative_difference" not in d:
            continue
        ks.append(float(k))
        rel.append(100 * d["relative_difference"])
        pooled = math.hypot(d["dpdmorse"]["D_sem"], d["dpd"]["D_sem"])
        relerr.append(100 * pooled / d["dpd"]["D"])
    if ks:
        ax[3].errorbar(ks, rel, yerr=relerr, fmt="o", ms=6, color="#6a3d9a",
                       capsize=3, lw=1.0)
    ax[3].axhline(0, color="0.3", lw=1.0)
    ax[3].set_xscale("log")
    ax[3].set_xlabel("$k_BT$")
    ax[3].set_ylabel("$D$(DPDMorse, $D_0$=0) / $D$(stock DPD) $-$ 1  (%)")
    ax[3].set_title("(d)  the fork's DPDMorse against stock HOOMD DPD\n"
                    "(they should be identical)", fontsize=10, loc="left")
    ax[3].grid(alpha=0.25, which="both", lw=0.5)

    # 5 long runs
    ls = an.get("long_study", {})
    ks, rel, relerr = [], [], []
    for k, d in sorted(ls.items(), key=lambda kv: float(kv[0])):
        if not isinstance(d, dict) or d.get("relative_difference") is None:
            continue
        ks.append(float(k))
        rel.append(100 * d["relative_difference"])
        pooled = math.hypot(d["D_long_sem"], d["D_short_sem"] or 0.0)
        relerr.append(100 * pooled / d["D_short"])
    if ks:
        ax[4].errorbar(ks, rel, yerr=relerr, fmt="s", ms=6, color="#1a7f5a",
                       capsize=3, lw=1.0)
    ax[4].axhline(0, color="0.3", lw=1.0)
    ax[4].set_xscale("log")
    ax[4].set_xlabel("$k_BT$")
    ax[4].set_ylabel("$D(10^6\\,\\mathrm{steps})/D(10^5\\,\\mathrm{steps})-1$  (%)")
    ax[4].set_title("(e)  run length: is $10^5$ steps long enough?\n"
                    "(same 10-$\\tau$ write period)", fontsize=10, loc="left")
    ax[4].grid(alpha=0.25, which="both", lw=0.5)

    # 6 equilibration protocol
    es = an.get("equil_study", {})
    ks, rel, relerr = [], [], []
    for k, d in sorted(es.items(), key=lambda kv: float(kv[0])):
        if not isinstance(d, dict) or "relative_difference" not in d:
            continue
        ks.append(float(k))
        rel.append(100 * d["relative_difference"])
        pooled = math.hypot(d["equil_at_kT1_rescaled"]["D_sem"],
                            d["equil_at_target_kT"]["D_sem"])
        relerr.append(100 * pooled / d["equil_at_target_kT"]["D"])
    if ks:
        ax[5].errorbar(ks, rel, yerr=relerr, fmt="D", ms=6, color="#b8860b",
                       capsize=3, lw=1.0,
                       label="equilibrated at $k_BT$=1 then rescaled\nvs. "
                             "equilibrated at the target $k_BT$")
    # the unequilibrated first attempt, for contrast
    if "unequilibrated_table" in an:
        ue = {r["kT"]: r["D"] for r in an["unequilibrated_table"]}
        eq = {r["kT"]: r["D"] for r in an["table"]}
        kk = sorted(set(ue) & set(eq))
        ax[5].plot(kk, [100 * (ue[k] / eq[k] - 1) for k in kk], "x--",
                   color="#c0392b", ms=6, lw=1.0,
                   label="first attempt: 200 $\\tau$ at the target $k_BT$,\n"
                         "which is far less than $\\tau_{struct}=0.226/k_BT$")
    ax[5].axhline(0, color="0.3", lw=1.0)
    ax[5].set_xscale("log")
    ax[5].set_xlabel("$k_BT$")
    ax[5].set_ylabel("relative difference in $D$  (%)")
    ax[5].set_title("(f)  equilibration: the structure takes $0.226/k_BT$ to\n"
                    "relax, so low $k_BT$ must not be equilibrated in place",
                    fontsize=10, loc="left")
    ax[5].grid(alpha=0.25, which="both", lw=0.5)
    ax[5].legend(fontsize=7.6, loc="best")

    fig.suptitle("Validation checks for the $N$ = 300 DPD solvent sweep",
                 fontsize=12, y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.955])
    p = os.path.join(outdir, "fig_checks.png")
    fig.savefig(p, dpi=150)
    plt.close(fig)
    print("wrote", p)


# -------------------------------------------------------------- catalogue
def fig_msd(an, runs, outdir):
    rows = an["table"]
    by_kt = {}
    for r in runs:
        by_kt.setdefault(r["meta"]["kT"], r)
    sel = sorted(by_kt)
    cols = kt_colours(sel)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.0, 5.4))
    for k in sel:
        m = by_kt[k]["msd"]
        a1.plot(m["lag_time"], m["msd"], "-", color=cols[k], lw=1.3)
    a1.set_xscale("log"); a1.set_yscale("log")
    a1.set_xlabel("lag time $t$  ($\\tau$)")
    a1.set_ylabel("MSD  ($r_c^2$)")
    a1.set_title("MSD at every temperature in the sweep\n"
                 "(darker = lower $k_BT$)", fontsize=10, loc="left")
    a1.grid(alpha=0.25, which="both", lw=0.5)
    sm = plt.cm.ScalarMappable(cmap="viridis",
                               norm=matplotlib.colors.LogNorm(min(sel), max(sel)))
    cb = fig.colorbar(sm, ax=a1)
    cb.set_label("$k_BT$")

    kts = [r["kT"] for r in rows]
    sl = [r["loglog_slope_late"] for r in rows]
    sd = [r["loglog_slope_std"] for r in rows]
    a2.errorbar(kts, sl, yerr=sd, fmt="o", ms=5, color="#0b5394", capsize=2.5,
                lw=1.0, label="measured, mean of 5 seeds")
    a2.axhline(1.0, color="0.3", lw=1.0, label="ideal diffusion, slope 1")
    a2.axhspan(0.85, 1.15, color="#2ca02c", alpha=0.15, lw=0,
               label="catalogue 'diffusive': slope $\\geq$ 0.85")
    a2.axhline(0.35, color="#c0392b", ls="--", lw=1.2,
               label="catalogue 'arrested': slope $\\leq$ 0.35")
    a2.set_xscale("log")
    a2.set_ylim(0.2, 1.3)
    a2.set_xlabel("$k_BT$")
    a2.set_ylabel("late-time log-log slope of the MSD")
    a2.set_title("Every temperature is diffusive: the slope over the last\n"
                 "decade of lag sits at 1", fontsize=10, loc="left")
    a2.grid(alpha=0.25, which="both", lw=0.5)
    a2.legend(fontsize=8.5, loc="lower right")
    fig.tight_layout()
    p = os.path.join(outdir, "fig_msd.png")
    fig.savefig(p, dpi=150); plt.close(fig); print("wrote", p)


def fig_temperature(an, runs, outdir):
    rows = an["table"]
    by_kt = {}
    for r in runs:
        by_kt.setdefault(r["meta"]["kT"], r)
    sel = sorted(by_kt)
    cols = kt_colours(sel)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.0, 5.2))
    for k in sel[::2]:
        s = by_kt[k]["thermo"]["series"]
        if "kinetic_temperature" not in s:
            continue
        y = np.array(s["kinetic_temperature"]) / k
        a1.plot(np.arange(len(y)) * 10.0, y, "-", color=cols[k], lw=1.1)
    a1.axhline(1.0, color="#c0392b", lw=1.2)
    a1.set_xlabel("time  ($\\tau$)")
    a1.set_ylabel("measured $k_BT$ / requested $k_BT$")
    a1.set_ylim(0.85, 1.15)
    a1.set_title("Instantaneous kinetic temperature, normalised\n"
                 "(one seed per temperature)", fontsize=10, loc="left")
    a1.grid(alpha=0.25, lw=0.5)

    kts = [r["kT"] for r in rows]
    a2.errorbar(kts, [100 * r["kT_rel_error"] for r in rows],
                yerr=[100 * r["kT_measured_std"] / r["kT"] for r in rows],
                fmt="o", ms=5, color="#0b5394", capsize=2.5, lw=1.0)
    a2.axhline(0, color="0.3", lw=1.0)
    a2.axhspan(-1, 1, color="#2ca02c", alpha=0.15, lw=0, label="$\\pm$1%")
    a2.set_xscale("log")
    a2.set_xlabel("requested $k_BT$")
    a2.set_ylabel("time-averaged error in $k_BT$  (%)")
    a2.set_title("The DPD thermostat delivers the requested temperature\n"
                 "at every point of the sweep", fontsize=10, loc="left")
    a2.grid(alpha=0.25, which="both", lw=0.5)
    a2.legend(fontsize=8.5)
    fig.tight_layout()
    p = os.path.join(outdir, "fig_temperature.png")
    fig.savefig(p, dpi=150); plt.close(fig); print("wrote", p)


def fig_energy(an, runs, outdir):
    rows = an["table"]
    by_kt = {}
    for r in runs:
        by_kt.setdefault(r["meta"]["kT"], r)
    sel = sorted(by_kt)
    cols = kt_colours(sel)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.0, 5.2))
    for k in sel[::2]:
        s = by_kt[k]["thermo"]["series"]
        if "potential_energy" not in s:
            continue
        y = np.array(s["potential_energy"]) / (300 * k)
        a1.plot(np.arange(len(y)) * 10.0, y, "-", color=cols[k], lw=1.1)
    a1.set_xlabel("time  ($\\tau$)")
    a1.set_ylabel("$U / (N k_BT)$")
    a1.set_title("Potential energy per particle in units of $k_BT$.\n"
                 "Flat in time = equilibrated; same value at every $k_BT$ =\n"
                 "the configurational ensemble really is $k_BT$-independent",
                 fontsize=9.5, loc="left")
    a1.grid(alpha=0.25, lw=0.5)

    kts = [r["kT"] for r in rows]
    a2.plot(kts, [r["PE_over_NkT"] for r in rows], "o-", ms=5, lw=1.2,
            color="#0b5394", label="$U/(Nk_BT)$, second half of the run")
    a2.plot(kts, [r["PE_first_half_over_NkT"] for r in rows], "s--", ms=4,
            lw=1.0, color="#e67e22", label="first half of the run")
    a2.plot(kts, [r["pressure_over_rho_kT"] for r in rows], "^-", ms=5, lw=1.2,
            color="#2ca02c", label="$p/(\\rho k_BT)$ (compressibility factor)")
    a2.set_xscale("log")
    a2.set_xlabel("$k_BT$")
    a2.set_ylabel("dimensionless")
    a2.set_title("Both are constant across six decades of $k_BT$,\n"
                 "as the $A \\propto k_BT$ scaling requires", fontsize=10,
                 loc="left")
    a2.grid(alpha=0.25, which="both", lw=0.5)
    a2.legend(fontsize=8.5)
    fig.tight_layout()
    p = os.path.join(outdir, "fig_energy.png")
    fig.savefig(p, dpi=150); plt.close(fig); print("wrote", p)


def _structs(pattern):
    out = []
    for p in sorted(glob.glob(pattern)):
        out.append(load_json(p))
    return sorted(out, key=lambda d: d["kT"])


def fig_gofr(structs, outdir):
    if not structs:
        return
    cols = kt_colours([s["kT"] for s in structs])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.0, 5.2))
    for s in structs:
        a1.plot(s["rdf"]["r"], s["rdf"]["g"], "-", lw=1.5, color=cols[s["kT"]],
                label=f"$k_BT$ = {s['kT']:.3g}")
    a1.axvline(1.0, color="#c0392b", ls="--", lw=1.1, label="$r_c$ = 1")
    a1.set_xlabel("$r$  ($r_c$)")
    a1.set_ylabel("$g(r)$")
    a1.set_title("$g(r)$ at six temperatures spanning six decades.\n"
                 "The curves lie on top of each other.", fontsize=10,
                 loc="left")
    a1.grid(alpha=0.25, lw=0.5)
    a1.legend(fontsize=8.0)

    ref = np.array(structs[len(structs) // 2]["rdf"]["g"])
    for s in structs:
        g = np.array(s["rdf"]["g"])
        with np.errstate(divide="ignore", invalid="ignore"):
            a2.plot(s["rdf"]["r"], 100 * (g / ref - 1), "-", lw=1.2,
                    color=cols[s["kT"]])
    a2.axhline(0, color="0.3", lw=1.0)
    a2.set_ylim(-12, 12)
    a2.set_xlabel("$r$  ($r_c$)")
    a2.set_ylabel(f"$g(r)/g_{{ref}}(r) - 1$  (%),  ref $k_BT$ = "
                  f"{structs[len(structs)//2]['kT']:.3g}")
    a2.set_title("Residuals against the middle temperature: a few per cent,\n"
                 "consistent with the sampling noise of one run",
                 fontsize=10, loc="left")
    a2.grid(alpha=0.25, lw=0.5)
    fig.tight_layout()
    p = os.path.join(outdir, "fig_gofr.png")
    fig.savefig(p, dpi=150); plt.close(fig); print("wrote", p)


def fig_sofq(structs, outdir):
    if not structs:
        return
    cols = kt_colours([s["kT"] for s in structs])
    fig, ax = plt.subplots(figsize=(8.0, 5.6))
    for s in structs:
        q = np.array(s["structure_factor"]["q"])
        S = np.array(s["structure_factor"]["S"])
        m = q < 25
        ax.plot(q[m], S[m], "-o", ms=2.5, lw=1.2, color=cols[s["kT"]],
                label=f"$k_BT$ = {s['kT']:.3g}")
    qmin = structs[0]["structure_factor"]["q_min"]
    ax.axvline(qmin, color="#c0392b", ls="--", lw=1.2,
               label=f"$q_{{min}} = 2\\pi/L$ = {qmin:.2f}: nothing below this\n"
                     f"is accessible in a 4.64 $r_c$ box")
    ax.set_xlabel("$q$  ($r_c^{-1}$)")
    ax.set_ylabel("$S(q)$")
    ax.set_title("Static structure factor, evaluated exactly on the\n"
                 "reciprocal lattice of the periodic box", fontsize=10,
                 loc="left")
    ax.grid(alpha=0.25, lw=0.5)
    ax.legend(fontsize=8.0)
    fig.tight_layout()
    p = os.path.join(outdir, "fig_sofq.png")
    fig.savefig(p, dpi=150); plt.close(fig); print("wrote", p)


def fig_coordination(structs, outdir):
    if not structs:
        return
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.0, 5.0))
    kts = [s["kT"] for s in structs]
    a1.plot(kts, [s["coordination_number_rc"] for s in structs], "o-", ms=6,
            lw=1.4, color="#0b5394", label="measured $Z(r_c)$")
    ideal = 3.0 * 4.0 / 3.0 * math.pi
    a1.axhline(ideal, color="#c0392b", ls="--", lw=1.2,
               label=f"ideal gas at $\\rho$=3: $Z$ = {ideal:.2f}")
    a1.set_xscale("log")
    a1.set_xlabel("$k_BT$")
    a1.set_ylabel("$Z = \\rho \\int_0^{r_c} g(r)\\,4\\pi r^2 \\mathrm{d}r$")
    a1.set_title("Coordination number inside the DPD range.\n"
                 "Constant in $k_BT$, and below the ideal-gas count because\n"
                 "the soft repulsion pushes neighbours out", fontsize=9.5,
                 loc="left")
    a1.grid(alpha=0.25, which="both", lw=0.5)
    a1.legend(fontsize=8.5)

    cols = kt_colours(kts)
    for s in structs:
        r = np.array(s["rdf"]["r"])
        g = np.array(s["rdf"]["g"])
        m = r <= 1.2
        cum = 3.0 * np.concatenate(
            [[0.0], np.cumsum(0.5 * (g[m][1:] * 4 * np.pi * r[m][1:] ** 2
                                     + g[m][:-1] * 4 * np.pi * r[m][:-1] ** 2)
                              * np.diff(r[m]))])
        a2.plot(r[m], cum, "-", lw=1.4, color=cols[s["kT"]],
                label=f"$k_BT$ = {s['kT']:.3g}")
    a2.axvline(1.0, color="#c0392b", ls="--", lw=1.1, label="$r_c$")
    a2.set_xlabel("$r$  ($r_c$)")
    a2.set_ylabel("running coordination number")
    a2.set_title("Running coordination number", fontsize=10, loc="left")
    a2.grid(alpha=0.25, lw=0.5)
    a2.legend(fontsize=8.0)
    fig.tight_layout()
    p = os.path.join(outdir, "fig_coordination.png")
    fig.savefig(p, dpi=150); plt.close(fig); print("wrote", p)


def fig_poresize(structs, outdir):
    if not structs:
        return
    cols = kt_colours([s["kT"] for s in structs])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.0, 5.2))
    for s in structs:
        p = s["pore_size"]
        a1.plot(p["delta"], p["survival_P"], "-", lw=1.5, color=cols[s["kT"]],
                label=f"$k_BT$ = {s['kT']:.3g}")
        a2.plot(p["delta"], p["pdf"], "-", lw=1.5, color=cols[s["kT"]])
    a1.set_xlabel("$\\delta$  ($r_c$)")
    a1.set_ylabel("$P(\\delta)$: random point further than $\\delta$\n"
                  "from every bead centre")
    a1.set_title("Torquato pore-size function for ZERO bead radius.\n"
                 "The soft beads overlap by design, so the hard-sphere void\n"
                 "definitions are degenerate and this is the honest version.",
                 fontsize=9.5, loc="left")
    a1.grid(alpha=0.25, lw=0.5)
    a1.legend(fontsize=8.0)
    a2.set_xlabel("$\\delta$  ($r_c$)")
    a2.set_ylabel("probability density")
    mean = np.mean([s["pore_size"]["mean_pore_radius"] for s in structs])
    nn = np.mean([s["pore_size"]["nn_mean"] for s in structs])
    a2.axvline(mean, color="#c0392b", ls="--", lw=1.2,
               label=f"mean pore radius {mean:.3f} $r_c$")
    a2.axvline(nn, color="#e67e22", ls="-.", lw=1.2,
               label=f"mean bead-bead nearest-neighbour distance {nn:.3f} $r_c$")
    a2.set_title("Distribution of the distance from a random point to the\n"
                 "nearest bead", fontsize=10, loc="left")
    a2.grid(alpha=0.25, lw=0.5)
    a2.legend(fontsize=8.5)
    fig.tight_layout()
    p = os.path.join(outdir, "fig_poresize.png")
    fig.savefig(p, dpi=150); plt.close(fig); print("wrote", p)


def _conns(pattern):
    out = [load_json(p) for p in sorted(glob.glob(pattern))]
    return sorted(out, key=lambda d: d["kT"])


def fig_percolation(conns, outdir):
    if not conns:
        return
    cols = kt_colours([c["kT"] for c in conns])
    fig, ax = plt.subplots(figsize=(8.4, 5.6))
    for c in conns:
        rows = sorted(c["by_distance"].values(), key=lambda a: a["d"])
        ax.plot([r["d"] for r in rows],
                [r["frac_frames_percolating_3d"] for r in rows], "-o", ms=4,
                lw=1.4, color=cols[c["kT"]], label=f"$k_BT$ = {c['kT']:.3g}")
    dc = [c["percolation_threshold_d_c"] for c in conns
          if c["percolation_threshold_d_c"]]
    if dc:
        ax.axvline(float(np.mean(dc)), color="#c0392b", ls="--", lw=1.2,
                   label=f"$d_c \\approx$ {np.mean(dc):.2f} $r_c$")
    ax.axvline(1.0, color="0.4", ls=":", lw=1.2, label="$r_c$ = 1")
    ax.set_xlabel("assumed connection distance $d$  ($r_c$)")
    ax.set_ylabel("fraction of frames spanning in all three directions")
    ax.set_title("There is no gel network here: this is a homogeneous fluid\n"
                 "with no attraction, so percolation is only a question about\n"
                 "the assumed connection distance.  At the DPD range $d=r_c$\n"
                 "every frame spans trivially.", fontsize=9.5, loc="left")
    ax.grid(alpha=0.25, lw=0.5)
    ax.legend(fontsize=8.0, loc="lower right")
    fig.tight_layout()
    p = os.path.join(outdir, "fig_percolation.png")
    fig.savefig(p, dpi=150); plt.close(fig); print("wrote", p)


def fig_clusters(conns, outdir):
    if not conns:
        return
    cols = kt_colours([c["kT"] for c in conns])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.0, 5.2))
    for c in conns:
        rows = sorted(c["by_distance"].values(), key=lambda a: a["d"])
        a1.plot([r["d"] for r in rows], [r["n_clusters"] for r in rows],
                "-o", ms=4, lw=1.4, color=cols[c["kT"]],
                label=f"$k_BT$ = {c['kT']:.3g}")
        a2.plot([r["d"] for r in rows],
                [r["largest_cluster_fraction"] for r in rows], "-o", ms=4,
                lw=1.4, color=cols[c["kT"]])
    a1.set_yscale("log")
    a1.set_xlabel("connection distance $d$  ($r_c$)")
    a1.set_ylabel("number of clusters")
    a1.set_title("Cluster count against the assumed connection distance",
                 fontsize=10, loc="left")
    a1.grid(alpha=0.25, which="both", lw=0.5)
    a1.legend(fontsize=8.0)
    a2.set_xlabel("connection distance $d$  ($r_c$)")
    a2.set_ylabel("largest-cluster fraction")
    a2.set_title("Largest-cluster fraction.  The curves for six temperatures\n"
                 "coincide, which is the $k_BT$-independent structure again",
                 fontsize=10, loc="left")
    a2.grid(alpha=0.25, lw=0.5)
    fig.tight_layout()
    p = os.path.join(outdir, "fig_clusters.png")
    fig.savefig(p, dpi=150); plt.close(fig); print("wrote", p)


def fig_overlap(conns, structs, outdir):
    if not conns:
        return
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.0, 5.2))
    kts = [c["kT"] for c in conns]
    a1.plot(kts, [c["overlap"]["n_pairs_below_sigma"] for c in conns], "o-",
            ms=6, lw=1.4, color="#0b5394",
            label="pairs closer than $\\sigma = 1\\,r_c$")
    a1.plot(kts, [c["overlap"]["pairs_below_half_sigma"] for c in conns],
            "s-", ms=5, lw=1.2, color="#e67e22",
            label="pairs closer than $\\sigma/2$")
    a1.set_xscale("log"); a1.set_yscale("log")
    a1.set_xlabel("$k_BT$")
    a1.set_ylabel("mean number of pairs per frame")
    a1.set_title("Bead interpenetration is the INTENDED behaviour of a soft\n"
                 "DPD potential, not integrator failure: $U(0) = 12.5\\,k_BT$\n"
                 "is finite, so beads pass through each other.", fontsize=9.5,
                 loc="left")
    a1.grid(alpha=0.25, which="both", lw=0.5)
    a1.legend(fontsize=8.5)

    a2.plot(kts, [c["overlap"]["min_separation_over_all_frames"] for c in conns],
            "o-", ms=6, lw=1.4, color="#6a3d9a",
            label="closest approach seen in the whole run")
    a2.plot(kts, [c["overlap"]["min_separation"] for c in conns], "s--", ms=5,
            lw=1.1, color="#9467bd", label="per-frame closest approach, mean")
    a2.set_xscale("log")
    a2.set_xlabel("$k_BT$")
    a2.set_ylabel("separation  ($r_c$)")
    a2.set_title("Closest approach.  There is no divergence: the minimum\n"
                 "separation is bounded and $k_BT$-independent.",
                 fontsize=10, loc="left")
    a2.grid(alpha=0.25, which="both", lw=0.5)
    a2.legend(fontsize=8.5)
    fig.tight_layout()
    p = os.path.join(outdir, "fig_overlap.png")
    fig.savefig(p, dpi=150); plt.close(fig); print("wrote", p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--analysis", default="outputs/analysis.json")
    ap.add_argument("--runs", default="outputs/sweep_res_*.json")
    ap.add_argument("--structs", default="outputs/struct/struct_*.json")
    ap.add_argument("--conns", default="outputs/struct/conn_*.json")
    ap.add_argument("--outdir", default="figures")
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    an = load_json(args.analysis)
    runs = load_runs(args.runs)
    structs = _structs(args.structs)
    conns = _conns(args.conns)
    want = set(args.only.split(",")) if args.only else None

    def do(name, fn, *a):
        if want and name not in want:
            return
        fn(*a)

    do("solvent", fig_solvent, an, runs, args.outdir)
    do("checks", fig_checks, an, args.outdir)
    do("msd", fig_msd, an, runs, args.outdir)
    do("temperature", fig_temperature, an, runs, args.outdir)
    do("energy", fig_energy, an, runs, args.outdir)
    do("gofr", fig_gofr, structs, args.outdir)
    do("sofq", fig_sofq, structs, args.outdir)
    do("coordination", fig_coordination, structs, args.outdir)
    do("poresize", fig_poresize, structs, args.outdir)
    do("percolation", fig_percolation, conns, args.outdir)
    do("clusters", fig_clusters, conns, args.outdir)
    do("overlap", fig_overlap, conns, structs, args.outdir)


if __name__ == "__main__":
    main()
