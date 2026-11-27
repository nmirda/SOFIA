"""fig_convergence.png — is the protocol's D the asymptotic D?

Two panels:
 (a) the compensated MSD/(6t) of the deliberately long runs, with the fixed
     protocol's 10-250 tau window shaded and the structural relaxation time
     tau_struct = 0.226/kT marked for each temperature.  A curve that is still
     climbing at the right-hand edge has not converged.
 (b) the correction factor f = D_converged / D_protocol against kT, with the
     four matched solvents marked, so the size of the systematic at each
     target can be read off.
"""

import argparse
import glob
import json
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

SOLVENT_COLOUR = {"water": "#1f77b4", "ethanol": "#2ca02c",
                  "n-hexane": "#d62728", "olive-oil": "#9467bd"}
SOLVENT_LABEL = {"water": "water", "ethanol": "ethanol",
                 "n-hexane": "n-hexane", "olive-oil": "olive oil"}


def load(pattern):
    recs = []
    for p in sorted(glob.glob(pattern)):
        with open(p) as fh:
            recs.extend(json.load(fh))
    return [r for r in recs if r.get("ok")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--analysis", default="outputs/analysis.json")
    ap.add_argument("--conv", default="outputs/converge_analysis.json")
    ap.add_argument("--runs", nargs="*",
                    default=["outputs/converge_res_*.json",
                             "outputs/long_res_*.json"])
    ap.add_argument("--outdir", default="figures")
    args = ap.parse_args()

    an = json.load(open(args.analysis))
    cv = json.load(open(args.conv))
    recs = []
    for g in args.runs:
        recs.extend(load(g))

    by = {}
    for r in recs:
        k = r["meta"]["kT"]
        if k not in by or (r["msd"]["lag_time"][-1]
                           > by[k]["msd"]["lag_time"][-1]):
            by[k] = r
    sel = sorted(by)
    cm = plt.get_cmap("viridis")
    lo, hi = math.log10(min(sel)), math.log10(max(sel))
    cols = {k: cm(0.05 + 0.75 * (math.log10(k) - lo) / max(hi - lo, 1e-9))
            for k in sel}

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.6, 5.8))

    a1.axvspan(10, 250, color="0.82", lw=0, zorder=0)
    a1.text(45, 1.6, "the task's fixed\nfit window\n10 – 250 $\\tau$",
            fontsize=8.5, ha="center", va="center", color="0.25")
    for k in sel:
        m = by[k]["msd"]
        t = np.array(m["lag_time"])
        y = np.array(m["msd"]) / (6 * t)
        proto = [r for r in an["table"] if abs(r["kT"] - k) < 1e-12]
        norm = proto[0]["D"] if proto else m["D"]
        a1.plot(t, y / norm, "-", lw=1.7, color=cols[k],
                label=f"$k_BT$ = {k:.3g}  ({m['loglog_slope_late']:.2f})")
        tau = 0.226 / k
        if t[0] <= tau <= t[-1]:
            a1.plot([tau], [np.interp(tau, t, y / norm)], "o", ms=8,
                    mfc="none", mec=cols[k], mew=1.8, zorder=5)
    a1.plot([], [], "o", ms=8, mfc="none", mec="0.3", mew=1.8,
            label="$\\tau_{struct} = 0.226/k_BT$")
    a1.axhline(1.0, color="#c0392b", ls="--", lw=1.2,
               label="the protocol's fitted $D$")
    a1.set_xscale("log")
    a1.set_xlabel("lag time $t$  ($\\tau$)")
    a1.set_ylabel("MSD$/(6t)$, divided by the protocol's $D$")
    a1.set_title("(a)  compensated MSD of the long runs.  Below $k_BT\\approx10^{-4}$\n"
                 "the protocol's window ends long before $\\tau_{struct}$ and its\n"
                 "fitted $D$ is too high.  Legend gives the late log-log slope.",
                 fontsize=9.5, loc="left")
    a1.grid(alpha=0.25, which="both", lw=0.5)
    a1.legend(fontsize=7.8, loc="lower left", ncol=2)

    rows = [r for r in cv["rows"] if r["correction_f"] is not None]
    x = [r["kT"] for r in rows]
    y = [r["correction_f"] for r in rows]
    e = [r["D_converged_sem"] / r["D_protocol"] for r in rows]
    a2.errorbar(x, y, yerr=e, fmt="o", ms=7, color="#0b5394", capsize=3,
                lw=1.0, label="measured $f = D_{converged}/D_{protocol}$")
    fit = cv.get("correction_fit")
    if fit:
        xs = np.linspace(math.log10(min(an["table"][0]["kT"], min(x))),
                         math.log10(max(x)), 200)
        a2.plot(10**xs, 10**np.polyval(fit["coeffs"], xs), "-", color="0.3",
                lw=1.8, label="power-law fit to $f$")
        xe = np.linspace(math.log10(an["table"][0]["kT"]),
                         math.log10(fit["kT_range"][0]), 60)
        a2.plot(10**xe, 10**np.polyval(fit["coeffs"], xe), ":", color="#c0392b",
                lw=2.0, label="EXTRAPOLATION below the measured range")
    a2.axhline(1.0, color="0.3", lw=1.0)
    for name, m in cv["corrected_match"].items():
        if "kT_corrected" not in m:
            continue
        a2.axvline(m["kT_protocol"], color=SOLVENT_COLOUR[name], lw=1.2,
                   alpha=0.75)
        a2.annotate(SOLVENT_LABEL[name], xy=(m["kT_protocol"], 1.05),
                    rotation=90, fontsize=8, ha="right", va="bottom",
                    color=SOLVENT_COLOUR[name])
    a2.set_xscale("log")
    a2.set_xlabel("$k_BT$")
    a2.set_ylabel("$f = D_{converged} / D_{protocol}$")
    a2.set_title("(b)  how much the fixed protocol overstates $D$, and where\n"
                 "the four targets sit on that curve", fontsize=9.5,
                 loc="left")
    a2.grid(alpha=0.25, which="both", lw=0.5)
    a2.legend(fontsize=8.2, loc="lower right")

    fig.tight_layout()
    p = os.path.join(args.outdir, "fig_convergence.png")
    fig.savefig(p, dpi=150)
    print("wrote", p)


if __name__ == "__main__":
    main()
