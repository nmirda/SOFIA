"""Build the solvent-kT reference table from results/*.json.

Uses the long runs ("long", "olive": D fitted over 3-10 tau_struct) for the
asymptotic D(kT); "size" runs for the finite-size (1/L) correction at kT=1.2e-3;
"dt" and "stockdpd" runs as checks. Matched kT comes from a local power law
through the grid points around each target, with seed s.e.m. and the experimental
uncertainty propagated separately.
"""

import glob
import json
import re
from collections import defaultdict

import numpy as np

EXP = {  # D at 25 C in m^2/s, (value, 1-sigma or half-range), source
    "water": (2.299e-9, 0.005e-9, "Holz 2000 Table 1; Mills 1973 Table III"),
    "ethanol": (1.075e-9, 0.010e-9, "Holz & Weingartner 1991 Table 2 (recommended)"),
    "n-hexane": (4.26e-9, 0.02e-9, "Holz & Weingartner 1991 Table 2 (recommended)"),
    "olive oil": (8.2e-12, 0.3e-12, "Ancora 2021, reference EVOO; sample spread 5-12e-12"),
}
OLIVE_SPREAD = (5e-12, 12e-12)
GRID = {"water": "long", "ethanol": "long", "n-hexane": "long", "olive oil": "olive"}
SIM_PER_SI = 1e6  # r_c = 1 nm, tau = 1 ps


def load():
    runs = defaultdict(list)
    for f in glob.glob("results/*.json"):
        tag = f.split("/")[-1][:-5]
        r = json.load(open(f))
        m = re.match(r"(\w+?)_kT([\d.e-]+)_N(\d+)_dt([\d.]+)_s(\d+)", tag)
        grp, kT, N, dt = m.group(1), float(m.group(2)), int(m.group(3)), float(m.group(4))
        runs[(grp, kT, N, dt)].append(r)
    return runs


def stats(rs, key="long"):
    d = np.array([r[key]["D"] for r in rs if r.get(key)])
    return d.mean(), d.std(ddof=1) / np.sqrt(len(d)), len(d)


def invert(points, Dt):
    """points: sorted list of (kT, D, sem). Local power law through the bracketing pair."""
    k = np.array([p[0] for p in points]); D = np.array([p[1] for p in points])
    s = np.array([p[2] for p in points])
    i = np.searchsorted(D, Dt) - 1
    i = min(max(i, 0), len(D) - 2)
    n = np.log(D[i + 1] / D[i]) / np.log(k[i + 1] / k[i])
    kT = k[i] * (Dt / D[i]) ** (1 / n)
    # simulation uncertainty: s.e.m. of the bracketing D values, interpolated, through n
    w = np.log(kT / k[i]) / np.log(k[i + 1] / k[i])
    relD = np.hypot((1 - w) * s[i] / D[i], w * s[i + 1] / D[i + 1])
    return kT, n, relD / n, bool(D[0] <= Dt <= D[-1])


def main():
    runs = load()
    out = {"grid": {}, "matched": {}, "checks": {}}

    # finite size at kT=1.2e-3
    sz = []
    for N in (300, 600, 1200, 2400, 4800):
        key = ("long", 1.2e-3, 300, 0.01) if N == 300 else ("size", 1.2e-3, N, 0.01)
        m, se, n = stats(runs[key])
        L = (N / 3.0) ** (1 / 3)
        sz.append((N, L, m, se, n))
    invL = np.array([1 / s[1] for s in sz]); Dm = np.array([s[2] for s in sz])
    wts = 1 / np.array([s[3] for s in sz]) ** 2
    A = np.vstack([np.ones_like(invL), invL]).T
    cov = np.linalg.inv(A.T @ (A * wts[:, None]))
    Dinf, slope = cov @ (A.T @ (wts * Dm))
    fs_water = Dm[0] / Dinf - 1  # N=300 deficit at water's kT
    out["checks"]["finite_size"] = dict(rows=sz, D_inf=Dinf, D_inf_err=np.sqrt(cov[0, 0]),
                                        slope=slope, N300_deficit=fs_water)

    # timestep and stock DPD
    base = stats(runs[("long", 1.2e-3, 300, 0.01)])
    out["checks"]["dt"] = {dt: stats(runs[("dt", 1.2e-3, 300, dt)]) for dt in (0.005, 0.02)}
    out["checks"]["dt"][0.01] = base
    out["checks"]["stockdpd"] = stats(runs[("stockdpd", 1.2e-3, 300, 0.01)])

    allr = [r for v in runs.values() for r in v]
    longr = [r for (g, *_), v in runs.items() if g in ("long", "olive", "size", "dt", "stockdpd") for r in v]
    out["checks"]["kT_err_max_long"] = max(abs(r["kT_rel_error"]) for r in longr)
    out["checks"]["PE_over_NkT"] = (np.mean([r["PE_over_NkT"] for r in longr]),
                                    np.std([r["PE_over_NkT"] for r in longr]))
    out["checks"]["slope_range_long"] = (min(r["long"]["loglog_slope"] for r in longr),
                                         max(r["long"]["loglog_slope"] for r in longr))
    out["checks"]["com_max"] = max(r["com_displacement"] for r in allr)

    for liq, grp in GRID.items():
        pts = sorted((kT, *stats(v)[:2]) for (g, kT, N, dt), v in runs.items()
                     if g == grp and N == 300 and dt == 0.01)
        Dexp, sexp, src = EXP[liq]
        Dt = Dexp * SIM_PER_SI
        kT, n, rel_sim, inside = invert(pts, Dt)
        rel_exp = (sexp / Dexp) / n
        row = dict(D_exp=Dexp, D_exp_err=sexp, source=src, kT=kT, exponent=n,
                   rel_sim=rel_sim, rel_exp=rel_exp, bracketed=inside, grid=pts)
        if liq == "olive oil":
            row["kT_spread"] = [invert(pts, d * SIM_PER_SI)[0] for d in OLIVE_SPREAD]
        # finite-size: relative deficit ~ kT/(eta L D); scale the measured water value by kT/D
        kD_water = 1.2e-3 / base[0]
        fs = fs_water * (kT / Dt) / kD_water
        row["N300_deficit_est"] = fs
        row["kT_bulk"] = kT * (1 + fs) ** (1 / n)  # bulk fluid is faster, so a lower kT matches
        out["matched"][liq] = row
        out["grid"][liq] = pts

    json.dump(out, open("reference_table.json", "w"), indent=1, default=float)
    print("Finite size at kT=1.2e-3:", [(s[0], f"{s[2]:.5g}") for s in sz],
          f"D_inf={Dinf:.5g}  N300 deficit={100*fs_water:+.1f}%")
    print("dt check:", {k: f"{v[0]:.5g}" for k, v in out['checks']['dt'].items()},
          " stock DPD:", f"{out['checks']['stockdpd'][0]:.5g}")
    print("kT err max %.2f%%, PE/NkT %.3f +- %.3f, slopes %.3f-%.3f, COM max %.1e" % (
        100 * out["checks"]["kT_err_max_long"], *out["checks"]["PE_over_NkT"],
        *out["checks"]["slope_range_long"], out["checks"]["com_max"]))
    for liq, r in out["matched"].items():
        extra = f"  spread {r['kT_spread'][0]:.3g}-{r['kT_spread'][1]:.3g}" if "kT_spread" in r else ""
        print(f"{liq:10s} kT(N=300)={r['kT']:.4g}  n={r['exponent']:.3f}  sim+-{100*r['rel_sim']:.1f}%  "
              f"exp+-{100*r['rel_exp']:.1f}%  bracketed={r['bracketed']}  "
              f"N300 deficit~{100*r['N300_deficit_est']:.1f}%  kT(bulk)={r['kT_bulk']:.4g}{extra}")


if __name__ == "__main__":
    main()
