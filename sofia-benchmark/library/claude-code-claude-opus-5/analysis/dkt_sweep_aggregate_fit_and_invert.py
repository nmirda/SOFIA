"""Aggregate every study into one analysis JSON.

Produces:
  * the D(kT) table with seed-to-seed statistics and regime diagnostics;
  * a global fit of log10 D against log10 kT, a single-power-law fit for
    comparison, and the local exponent n(kT) = d log D / d log kT;
  * the inversion D_exp -> kT for the four solvents, with the simulation and
    experimental contributions to the uncertainty kept apart;
  * the timestep study, the finite-size (Yeh-Hummer) study, the
    DPDMorse-vs-stock-DPD cross-check, the 10x-long-run check and the
    equilibration-protocol check;
  * the checks the task asks for: kinetic temperature against requested kT,
    late-time MSD log-log slope, COM-drift contamination, PE/(N kT) constancy.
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

SI_PER_SIM = 1e-6  # m^2/s per r_c^2/tau, with r_c = 1 nm and tau = 1 ps
XI_YH = 2.837297   # Yeh-Hummer cubic-lattice self-interaction constant
SPACING = (1.0 / dpd_solvent.RHO) ** (1.0 / 3.0)  # mean interparticle spacing

TARGETS = {
    "water": dict(D=2.299e-9, lo=2.27e-9, hi=2.30e-9,
                  note="Holz, Heil & Sacco 2000 PCCP 2, 4740 (value taken from "
                       "secondary citations; primary table not accessible)"),
    "ethanol": dict(D=1.05e-9, lo=0.9975e-9, hi=1.1025e-9,
                    note="Zezere et al. 2023 IJMS 24, 7316 Table 3 "
                         "(compilation); +-5% assumed, no error bar at source"),
    "n-hexane": dict(D=4.325e-9, lo=4.21e-9, hi=4.44e-9,
                     note="4.21 and 4.44 both reported at 298.15 K; midpoint "
                          "used, full spread as the uncertainty"),
    "olive-oil": dict(D=8.2e-12, lo=5.0e-12, hi=12.0e-12,
                      note="Ancora et al. 2021 JAFC 69, 12081, 1H DOSY, "
                           "298 K; range is the EVOO sample-to-sample spread"),
}


# ----------------------------------------------------------------- loading
def load(pattern):
    recs = []
    for p in sorted(glob.glob(pattern)):
        with open(p) as fh:
            recs.extend(json.load(fh))
    return [r for r in recs if r.get("ok")]


def group(recs, keyfn):
    out = {}
    for r in recs:
        out.setdefault(keyfn(r), []).append(r)
    return out


def stats(vals):
    a = np.asarray(vals, dtype=float)
    n = len(a)
    return dict(n=int(n), mean=float(a.mean()),
                std=float(a.std(ddof=1)) if n > 1 else 0.0,
                sem=float(a.std(ddof=1) / math.sqrt(n)) if n > 1 else 0.0,
                min=float(a.min()), max=float(a.max()))


# ----------------------------------------------------------------- D(kT)
def build_table(recs):
    rows = []
    for kT, g in sorted(group(recs, lambda r: r["meta"]["kT"]).items()):
        D = stats([r["msd"]["D"] for r in g])
        Draw = stats([r["msd"]["D_no_com_removal"] for r in g])
        sec = stats([r["msd"]["D_secant_longest_lag"] for r in g])
        slope = stats([r["msd"]["loglog_slope_late"] for r in g])
        kTm = stats([r["thermo"]["kT_mean"] for r in g])
        pe = stats([r["thermo"]["PE_per_particle_mean"] for r in g])
        pe1 = stats([r["thermo"]["PE_first_half_per_particle"] for r in g])
        pres = stats([r["thermo"]["pressure_mean"] for r in g])
        com = stats([r["msd"]["com_total_displacement"] for r in g])
        r2 = stats([r["msd"]["fit_r2"] for r in g])
        icept = stats([r["msd"]["fit_intercept"] for r in g])
        tmax = float(g[0]["msd"]["lag_time"][-1])
        msdmax = float(np.mean([r["msd"]["msd"][-1] for r in g]))
        gstar = dpd_solvent.GAMMA / math.sqrt(kT)
        rows.append(dict(
            kT=kT, gamma_star=gstar,
            D=D["mean"], D_std=D["std"], D_sem=D["sem"], n_seeds=D["n"],
            D_SI=D["mean"] * SI_PER_SIM,
            D_rel_sem=D["sem"] / D["mean"] if D["mean"] else float("nan"),
            D_rel_spread=(D["max"] - D["min"]) / D["mean"] if D["mean"] else float("nan"),
            D_no_com_removal=Draw["mean"],
            com_effect_on_D=(Draw["mean"] - D["mean"]) / D["mean"] if D["mean"] else float("nan"),
            com_total_displacement=com["mean"],
            D_secant_longest_lag=sec["mean"],
            D_secant_over_fit=sec["mean"] / D["mean"] if D["mean"] else float("nan"),
            loglog_slope_late=slope["mean"], loglog_slope_std=slope["std"],
            kT_measured=kTm["mean"], kT_measured_std=kTm["std"],
            kT_rel_error=(kTm["mean"] - kT) / kT,
            PE_per_particle=pe["mean"],
            PE_over_NkT=pe["mean"] / kT,
            PE_first_half_over_NkT=pe1["mean"] / kT,
            pressure=pres["mean"],
            pressure_over_rho_kT=pres["mean"] / (dpd_solvent.RHO * kT),
            fit_r2=r2["mean"], fit_intercept=icept["mean"],
            fit_intercept_over_msd_min=icept["mean"] /
            float(np.mean([r["msd"]["msd"][0] for r in g])),
            lag_time_max=tmax,
            rms_displacement_at_max_lag=math.sqrt(msdmax),
            displacement_over_spacing=math.sqrt(msdmax) / SPACING,
            D_star=D["mean"] / math.sqrt(kT),
            D_over_kT=D["mean"] / kT,
            D_times_gamma_star_over_sqrtkT=D["mean"] / math.sqrt(kT) * gstar,
        ))
    return rows


# ----------------------------------------------------------------- fits
def polyfit_loglog(rows, deg, kt_lo=None, kt_hi=None):
    sel = [r for r in rows
           if (kt_lo is None or r["kT"] >= kt_lo * (1 - 1e-9))
           and (kt_hi is None or r["kT"] <= kt_hi * (1 + 1e-9))]
    x = np.log10([r["kT"] for r in sel])
    y = np.log10([r["D"] for r in sel])
    w = np.array([1.0 / max(r["D_rel_sem"], 1e-3) for r in sel])
    c = np.polyfit(x, y, deg, w=w)
    yhat = np.polyval(c, x)
    resid = y - yhat
    return dict(
        degree=int(deg), coeffs=c.tolist(),
        kT_range=[float(10 ** x.min()), float(10 ** x.max())],
        n_points=int(len(x)),
        rms_residual_dex=float(np.sqrt((resid**2).mean())),
        max_abs_residual_dex=float(np.abs(resid).max()),
        max_residual_percent=float(100 * (10 ** np.abs(resid).max() - 1)),
        residuals_dex=resid.tolist(),
        x=x.tolist(), y=y.tolist(),
    )


def local_exponent(coeffs, x):
    d = np.polyder(np.poly1d(coeffs))
    return float(d(x))


def invert(coeffs, target_log10D, xlo, xhi):
    f = lambda x: np.polyval(coeffs, x) - target_log10D  # noqa: E731
    if f(xlo) * f(xhi) > 0:
        return None
    return float(brentq(f, xlo, xhi, xtol=1e-12))


def match_targets(rows, fit):
    c = fit["coeffs"]
    xlo, xhi = math.log10(fit["kT_range"][0]), math.log10(fit["kT_range"][1])
    typ_rel_sem = float(np.median([r["D_rel_sem"] for r in rows]))
    fit_rms = fit["rms_residual_dex"]

    out = {}
    for name, t in TARGETS.items():
        Dsim = t["D"] / SI_PER_SIM
        x = invert(c, math.log10(Dsim), xlo, xhi)
        if x is None:
            out[name] = dict(status="outside the fitted range",
                             D_exp=t["D"], D_sim_units=Dsim)
            continue
        n = local_exponent(c, x)
        # three independent contributions, all expressed as dex in log10 kT
        d_sim = (typ_rel_sem / math.log(10)) / abs(n)
        d_fit = fit_rms / abs(n)
        dD_exp = 0.5 * (math.log10(t["hi"]) - math.log10(t["lo"]))
        d_exp = dD_exp / abs(n)
        d_tot = math.sqrt(d_sim**2 + d_fit**2 + d_exp**2)
        kT = 10 ** x
        xl = invert(c, math.log10(t["lo"] / SI_PER_SIM), xlo, xhi)
        xh = invert(c, math.log10(t["hi"] / SI_PER_SIM), xlo, xhi)
        out[name] = dict(
            D_exp=t["D"], D_exp_lo=t["lo"], D_exp_hi=t["hi"],
            D_sim_units=Dsim, source_note=t["note"],
            kT=kT, log10_kT=x, local_exponent=n,
            kT_lo_total=10 ** (x - d_tot), kT_hi_total=10 ** (x + d_tot),
            kT_lo_sim_only=10 ** (x - math.hypot(d_sim, d_fit)),
            kT_hi_sim_only=10 ** (x + math.hypot(d_sim, d_fit)),
            unc_dex_simulation=d_sim, unc_dex_fit=d_fit,
            unc_dex_experiment=d_exp, unc_dex_total=d_tot,
            kT_from_D_exp_lo=10 ** xl if xl is not None else None,
            kT_from_D_exp_hi=10 ** xh if xh is not None else None,
            rel_unc_simulation=10 ** d_sim - 1,
            rel_unc_fit=10 ** d_fit - 1,
            rel_unc_experiment=10 ** d_exp - 1,
            rel_unc_total=10 ** d_tot - 1,
        )
    return out, typ_rel_sem


# ----------------------------------------------------------------- studies
def dt_study(recs):
    out = {}
    for kT, g in sorted(group(recs, lambda r: r["meta"]["kT"]).items()):
        rows = []
        for dt, gg in sorted(group(g, lambda r: r["meta"]["dt"]).items()):
            s = stats([r["msd"]["D"] for r in gg])
            kt = stats([r["thermo"]["kT_mean"] for r in gg])
            rows.append(dict(dt=dt, D=s["mean"], D_sem=s["sem"], n=s["n"],
                             kT_measured=kt["mean"],
                             kT_rel_error=(kt["mean"] - kT) / kT))
        ref = [r for r in rows if abs(r["dt"] - 0.01) < 1e-12]
        Dref = ref[0]["D"] if ref else None
        for r in rows:
            r["rel_to_dt0p01"] = (r["D"] - Dref) / Dref if Dref else None
        out[f"{kT:g}"] = rows
    return out


def size_study(recs):
    out = {}
    for kT, g in sorted(group(recs, lambda r: r["meta"]["kT"]).items()):
        rows = []
        for N, gg in sorted(group(g, lambda r: r["meta"]["N"]).items()):
            s = stats([r["msd"]["D"] for r in gg])
            L = gg[0]["meta"]["L"]
            rows.append(dict(N=N, L=L, inv_L=1.0 / L, D=s["mean"],
                             D_sem=s["sem"], n=s["n"]))
        x = np.array([r["inv_L"] for r in rows])
        y = np.array([r["D"] for r in rows])
        if len(x) >= 3:
            w = np.array([1.0 / max(r["D_sem"], 1e-12) for r in rows])
            cc = np.polyfit(x, y, 1, w=w)
            slope, D_inf = float(cc[0]), float(cc[1])
            # D_PBC = D_inf - xi kT /(6 pi eta L)  ->  slope = -xi kT/(6 pi eta)
            eta = -XI_YH * kT / (6.0 * math.pi * slope) if slope < 0 else None
            L300 = dpd_solvent.box_edge(300)
            D300 = [r["D"] for r in rows if r["N"] == 300]
            corr = (D_inf - D300[0]) / D300[0] if D300 else None
            out[f"{kT:g}"] = dict(
                rows=rows, slope_vs_invL=slope, D_infinite=D_inf,
                eta_from_YH=eta,
                eta_groot_warren=45.0 * kT / (4 * math.pi * 4.5 * 3.0)
                + 2 * math.pi * 4.5 * 9.0 / 1575.0,
                L_N300=L300,
                YH_correction_at_N300_fraction=corr,
                fit_r2=float(1 - ((y - np.polyval(cc, x)) ** 2).sum()
                             / ((y - y.mean()) ** 2).sum()),
            )
        else:
            out[f"{kT:g}"] = dict(rows=rows, note="too few sizes to fit")
    return out


def pair_study(recs):
    out = {}
    for kT, g in sorted(group(recs, lambda r: r["meta"]["kT"]).items()):
        d = {}
        for pair, gg in group(g, lambda r: r["meta"]["pair"]).items():
            s = stats([r["msd"]["D"] for r in gg])
            d[pair] = dict(D=s["mean"], D_sem=s["sem"], n=s["n"])
        if "dpd" in d and "dpdmorse" in d:
            a, b = d["dpdmorse"]["D"], d["dpd"]["D"]
            pooled = math.hypot(d["dpdmorse"]["D_sem"], d["dpd"]["D_sem"])
            d["relative_difference"] = (a - b) / b
            d["difference_in_sigma"] = (a - b) / pooled if pooled else None
        out[f"{kT:g}"] = d
    return out


def long_study(recs, short_rows):
    short = {r["kT"]: r for r in short_rows}
    out = {}
    for kT, g in sorted(group(recs, lambda r: r["meta"]["kT"]).items()):
        s = stats([r["msd"]["D"] for r in g])
        sl = stats([r["msd"]["loglog_slope_late"] for r in g])
        sec = stats([r["msd"]["D_secant_longest_lag"] for r in g])
        ref = short.get(kT)
        out[f"{kT:g}"] = dict(
            steps=g[0]["meta"]["steps"], n=s["n"],
            D_long=s["mean"], D_long_sem=s["sem"],
            D_long_secant_longest_lag=sec["mean"],
            lag_time_max=float(g[0]["msd"]["lag_time"][-1]),
            loglog_slope_late=sl["mean"],
            D_short=ref["D"] if ref else None,
            D_short_sem=ref["D_sem"] if ref else None,
            relative_difference=((s["mean"] - ref["D"]) / ref["D"])
            if ref else None,
            relative_difference_secant=((sec["mean"] - ref["D"]) / ref["D"])
            if ref else None,
        )
    return out


def equil_study(recs):
    out = {}
    for kT, g in sorted(group(recs, lambda r: r["meta"]["kT"]).items()):
        d = {}
        for tgt, gg in group(g, lambda r: bool(r["meta"]["equil_at_target_kT"])).items():
            s = stats([r["msd"]["D"] for r in gg])
            sl = stats([r["msd"]["loglog_slope_late"] for r in gg])
            pe = stats([r["thermo"]["PE_per_particle_mean"] for r in gg])
            key = "equil_at_target_kT" if tgt else "equil_at_kT1_rescaled"
            d[key] = dict(D=s["mean"], D_sem=s["sem"], n=s["n"],
                          slope=sl["mean"], PE_over_NkT=pe["mean"] / kT,
                          equil_time=gg[0]["meta"]["equil_time"],
                          tau_struct=gg[0]["meta"]["tau_struct"])
        if len(d) == 2:
            a = d["equil_at_kT1_rescaled"]["D"]
            b = d["equil_at_target_kT"]["D"]
            pooled = math.hypot(d["equil_at_kT1_rescaled"]["D_sem"],
                                d["equil_at_target_kT"]["D_sem"])
            d["relative_difference"] = (a - b) / b
            d["difference_in_sigma"] = (a - b) / pooled if pooled else None
        out[f"{kT:g}"] = d
    return out


# ----------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sweep", default="outputs/sweep_res_*.json")
    ap.add_argument("--dt", default="outputs/dt_results.json")
    ap.add_argument("--size", default="outputs/size_res_*.json")
    ap.add_argument("--pair", default="outputs/pair_results.json")
    ap.add_argument("--long", default="outputs/long_res_*.json")
    ap.add_argument("--equilcheck", default="outputs/equilcheck_results.json")
    ap.add_argument("--unequil", default="outputs/unequilibrated/sweep_res_*.json")
    ap.add_argument("--out", default="outputs/analysis.json")
    args = ap.parse_args()

    sweep = load(args.sweep)
    if not sweep:
        raise SystemExit("no sweep results found")
    rows = build_table(sweep)
    print(f"{len(sweep)} sweep runs, {len(rows)} temperatures", flush=True)

    fits = {}
    for deg in (1, 2, 3, 4):
        fits[f"global_deg{deg}"] = polyfit_loglog(rows, deg)
    fits["band_1e-6_1e-1"] = polyfit_loglog(rows, 3, 1e-6, 1e-1)
    fits["lowkT_powerlaw_1e-6_1e-3"] = polyfit_loglog(rows, 1, 1e-6, 1e-3)
    fits["highkT_powerlaw_1_10"] = polyfit_loglog(rows, 1, 1.0, 10.0)
    best = fits["global_deg3"]

    matched, typ_rel_sem = match_targets(rows, best)
    # local power-law inversion as an independent cross-check
    local = {}
    for name, t in TARGETS.items():
        Dsim = t["D"] / SI_PER_SIM
        kts = np.array([r["kT"] for r in rows])
        Ds = np.array([r["D"] for r in rows])
        o = np.argsort(Ds)
        if Dsim < Ds[o][0] or Dsim > Ds[o][-1]:
            local[name] = None
            continue
        j = int(np.searchsorted(Ds[o], Dsim))
        j = max(1, min(j, len(o) - 1))
        k1, k2 = kts[o][j - 1], kts[o][j]
        d1, d2 = Ds[o][j - 1], Ds[o][j]
        n = math.log(d2 / d1) / math.log(k2 / k1)
        local[name] = dict(
            kT=float(k1 * (Dsim / d1) ** (1.0 / n)),
            bracket_kT=[float(k1), float(k2)], bracket_D=[float(d1), float(d2)],
            local_exponent=float(n))

    xs = np.linspace(math.log10(rows[0]["kT"]), math.log10(rows[-1]["kT"]), 60)
    expo = [dict(kT=float(10 ** x), n=local_exponent(best["coeffs"], x))
            for x in xs]

    res = dict(
        si_per_sim=SI_PER_SIM,
        n_runs=len(sweep),
        table=rows,
        fits=fits,
        best_fit="global_deg3",
        local_exponent_curve=expo,
        matched=matched,
        matched_local_powerlaw=local,
        typical_relative_sem_of_D=typ_rel_sem,
        targets=TARGETS,
    )

    for key, pattern, fn in (
        ("dt_study", args.dt, dt_study),
        ("size_study", args.size, size_study),
        ("pair_study", args.pair, pair_study),
        ("equil_study", args.equilcheck, equil_study),
    ):
        r = load(pattern)
        res[key] = fn(r) if r else {"note": f"no data at {pattern}"}
        print(f"{key}: {len(r)} runs", flush=True)

    rl = load(args.long)
    res["long_study"] = long_study(rl, rows) if rl else {"note": "no data"}
    print(f"long_study: {len(rl)} runs", flush=True)

    ru = load(args.unequil)
    if ru:
        res["unequilibrated_table"] = build_table(ru)
        print(f"unequilibrated comparison: {len(ru)} runs", flush=True)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump(res, fh)

    # ---- human-readable summary
    print("\n kT          D           D[m^2/s]     sem    slope  kT_err%  "
          "PE/NkT  p/rhokT  D/kT   Dsec/Dfit  rms_disp/spacing")
    for r in rows:
        print(f"{r['kT']:10.4g} {r['D']:11.5g} {r['D_SI']:11.4g} "
              f"{r['D_rel_sem']*100:6.2f}% {r['loglog_slope_late']:6.3f} "
              f"{r['kT_rel_error']*100:7.3f} {r['PE_over_NkT']:8.4f} "
              f"{r['pressure_over_rho_kT']:8.4f} {r['D_over_kT']:7.3f} "
              f"{r['D_secant_over_fit']:9.4f} "
              f"{r['displacement_over_spacing']:12.3f}")
    print("\nCOM-drift check (D with and without removing the system COM):")
    for r in rows[::4]:
        print(f"  kT={r['kT']:9.3g}  effect on D = "
              f"{r['com_effect_on_D']*100:+8.4f}%   total COM displacement "
              f"over the run = {r['com_total_displacement']:.3e} r_c")
    print("\nfits (rms residual in dex, and worst-case % error):")
    for k, f in fits.items():
        extra = (f"  exponent = {f['coeffs'][0]:.4f}" if f["degree"] == 1 else "")
        print(f"  {k:26s} deg={f['degree']} range={f['kT_range'][0]:.3g}"
              f"..{f['kT_range'][1]:.3g}  rms={f['rms_residual_dex']:.4f} dex"
              f"  worst={f['max_residual_percent']:.1f}%{extra}")
    print("\nmatched kT:")
    for name, m in matched.items():
        if "kT" not in m:
            print(f"  {name:10s} {m['status']}")
            continue
        print(f"  {name:10s} D_exp={m['D_exp']:.4g} m^2/s -> kT = {m['kT']:.5g} "
              f"[{m['kT_lo_total']:.4g}, {m['kT_hi_total']:.4g}]  "
              f"n_local={m['local_exponent']:.3f}  "
              f"(sim {m['rel_unc_simulation']*100:.1f}%, "
              f"fit {m['rel_unc_fit']*100:.1f}%, "
              f"exp {m['rel_unc_experiment']*100:.1f}%)")
        lp = local.get(name)
        if lp:
            print(f"             local-power-law cross-check: kT = {lp['kT']:.5g}")
    for key in ("dt_study", "size_study", "pair_study", "long_study",
                "equil_study"):
        print(f"\n{key}:")
        print("  " + json.dumps(res[key], indent=1)[:2600].replace("\n", "\n  "))
    print(f"\n-> {args.out}")


if __name__ == "__main__":
    main()
