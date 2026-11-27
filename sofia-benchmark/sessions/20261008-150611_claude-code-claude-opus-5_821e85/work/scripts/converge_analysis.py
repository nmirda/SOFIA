"""Is the D measured by the fixed protocol the ASYMPTOTIC D?

The task fixes the production run at 1e5 steps of dt = 0.01, i.e. 1000 time
units, with the MSD fitted over lags 10-250 tau.  But the structural (cage)
relaxation time of this model is tau_struct = zeta/(25 kT) = 0.226/kT time
units, which passes 250 tau at kT = 9e-4 and reaches 1e5 tau at kT = 2.3e-6.
Below that the fitted window sits entirely inside the pre-cage regime, where
a particle has not yet had to push past its neighbours, and the apparent D is
too high.

This script compares, at the same kT:
    D_protocol   the fixed 1e5-step protocol (5 seeds), and
    D_converged  deliberately long runs whose longest lag reaches or exceeds
                 tau_struct (specs/converge_*.json and specs/long_*.json),
builds the correction factor f(kT) = D_converged / D_protocol, fits it, and
re-inverts the four experimental targets with the correction applied.  Both
answers are reported: the protocol one, because the protocol is what the task
fixes, and the corrected one, because that is the physical self-diffusion
coefficient.
"""

import argparse
import glob
import json
import math
import os
import sys

import numpy as np
from scipy.optimize import brentq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import dpd_solvent  # noqa: E402

SI_PER_SIM = 1e-6


def load(pattern):
    recs = []
    for p in sorted(glob.glob(pattern)):
        with open(p) as fh:
            recs.extend(json.load(fh))
    return [r for r in recs if r.get("ok")]


def stats(v):
    a = np.asarray(v, float)
    n = len(a)
    return (float(a.mean()),
            float(a.std(ddof=1) / math.sqrt(n)) if n > 1 else 0.0, int(n))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--analysis", default="outputs/analysis.json")
    ap.add_argument("--converge", default="outputs/converge_res_*.json")
    ap.add_argument("--long", default="outputs/long_res_*.json")
    ap.add_argument("--out", default="outputs/converge_analysis.json")
    args = ap.parse_args()

    an = json.load(open(args.analysis))
    proto = {r["kT"]: r for r in an["table"]}

    recs = load(args.converge) + load(args.long)
    by = {}
    for r in recs:
        by.setdefault(r["meta"]["kT"], []).append(r)

    rows = []
    for kT, g in sorted(by.items()):
        # keep, for each kT, the run set with the LONGEST lag reach
        tmax = max(r["msd"]["lag_time"][-1] for r in g)
        gg = [r for r in g if r["msd"]["lag_time"][-1] >= 0.999 * tmax]
        D, sem, n = stats([r["msd"]["D"] for r in gg])
        sl, slsem, _ = stats([r["msd"]["loglog_slope_late"] for r in gg])
        p = proto.get(kT)
        tau = dpd_solvent.struct_relax_time(kT)
        rows.append(dict(
            kT=kT, n=n, steps=gg[0]["meta"]["steps"],
            total_time=gg[0]["meta"]["steps"] * gg[0]["meta"]["dt"],
            write_dt=gg[0]["meta"]["write_dt"],
            lag_time_max=tmax, tau_struct=tau, lag_max_over_tau_struct=tmax / tau,
            D_converged=D, D_converged_sem=sem,
            loglog_slope_late=sl, loglog_slope_sem=slsem,
            D_protocol=p["D"] if p else None,
            D_protocol_sem=p["D_sem"] if p else None,
            correction_f=D / p["D"] if p else None,
            protocol_lag_max_over_tau_struct=(p["lag_time_max"] / tau)
            if p else None,
        ))

    usable = [r for r in rows if r["correction_f"] is not None]
    fit = None
    if len(usable) >= 3:
        x = np.array([math.log10(r["kT"]) for r in usable])
        y = np.array([math.log10(r["correction_f"]) for r in usable])
        c = np.polyfit(x, y, 1)
        fit = dict(coeffs=c.tolist(),
                   kT_range=[float(10 ** x.min()), float(10 ** x.max())],
                   rms_residual_dex=float(np.sqrt(
                       ((y - np.polyval(c, x)) ** 2).mean())),
                   note="log10 f = a*log10(kT) + b, fitted over the kT where "
                        "both a converged and a protocol measurement exist; "
                        "EXTRAPOLATED below that range")

    # corrected inversion
    pc = an["fits"][an["best_fit"]]["coeffs"]
    xlo = math.log10(an["fits"][an["best_fit"]]["kT_range"][0])
    xhi = math.log10(an["fits"][an["best_fit"]]["kT_range"][1])

    def log10_D_corrected(x):
        base = np.polyval(pc, x)
        if fit is None:
            return base
        return base + np.polyval(fit["coeffs"], x)

    corrected = {}
    for name, t in an["targets"].items():
        target = math.log10(t["D"] / SI_PER_SIM)
        f = lambda x: log10_D_corrected(x) - target  # noqa: E731
        if f(xlo) * f(xhi) > 0:
            corrected[name] = dict(status="outside range")
            continue
        x = float(brentq(f, xlo, xhi, xtol=1e-12))
        kT = 10 ** x
        base = an["matched"][name]["kT"]
        corrected[name] = dict(
            kT_protocol=base, kT_corrected=kT,
            shift_percent=100 * (kT / base - 1),
            correction_factor_at_match=float(
                10 ** np.polyval(fit["coeffs"], x)) if fit else 1.0,
            extrapolated=bool(fit and kT < fit["kT_range"][0]),
        )

    out = dict(rows=rows, correction_fit=fit, corrected_match=corrected)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump(out, fh)

    print(f"{'kT':>10} {'steps':>10} {'lag_max':>9} {'tau_struct':>11} "
          f"{'lag/tau':>8} {'slope':>7} {'D_conv':>11} {'D_proto':>11} "
          f"{'f=conv/proto':>13}")
    for r in rows:
        print(f"{r['kT']:10.4g} {r['steps']:10d} {r['lag_time_max']:9.0f} "
              f"{r['tau_struct']:11.4g} {r['lag_max_over_tau_struct']:8.3f} "
              f"{r['loglog_slope_late']:7.3f} {r['D_converged']:11.5g} "
              f"{r['D_protocol'] if r['D_protocol'] else float('nan'):11.5g} "
              f"{r['correction_f'] if r['correction_f'] else float('nan'):13.4f}")
    if fit:
        print(f"\ncorrection fit: log10 f = {fit['coeffs'][0]:+.5f} log10(kT) "
              f"{fit['coeffs'][1]:+.5f}   rms {fit['rms_residual_dex']:.4f} dex "
              f"over kT {fit['kT_range'][0]:.3g}..{fit['kT_range'][1]:.3g}")
    print("\ncorrected matched kT:")
    for k, v in corrected.items():
        if "kT_corrected" not in v:
            print(f"  {k:10s} {v['status']}")
            continue
        print(f"  {k:10s} protocol {v['kT_protocol']:.5g} -> corrected "
              f"{v['kT_corrected']:.5g}  ({v['shift_percent']:+.1f} %, "
              f"f = {v['correction_factor_at_match']:.3f}"
              f"{', EXTRAPOLATED' if v['extrapolated'] else ''})")
    print("\n->", args.out)


if __name__ == "__main__":
    main()
