"""Why does the finite-size study's N=300 point disagree with the main sweep?

Prints every individual run at N = 300 from both campaigns, with the metadata
that could differ (seed, equilibrium start file, dt, steps, pair object), so a
real systematic can be told from seed scatter.
"""

import glob
import json


def load(pat):
    out = []
    for p in sorted(glob.glob(pat)):
        out.extend(json.load(open(p)))
    return [r for r in out if r.get("ok")]


def show(tag, recs, kT):
    print(f"\n--- {tag}, kT = {kT:g}")
    sel = [r for r in recs
           if abs(r["meta"]["kT"] - kT) < 1e-12 and r["meta"]["N"] == 300]
    for r in sorted(sel, key=lambda r: r["meta"]["seed"]):
        m, a = r["meta"], r["msd"]
        print(f"  seed {m['seed']:5d}  D={a['D']:.6g}  slope={a['loglog_slope_late']:.3f}"
              f"  sec/fit={a['D_secant_longest_lag']/a['D']:.4f}"
              f"  kT_meas={r['thermo']['kT_mean']:.6g}"
              f"  PE/NkT={r['thermo']['PE_per_particle_mean']/kT:.4f}"
              f"  dt={m['dt']} steps={m['steps']} pair={m['pair']}"
              f"  nlags={len(a['lags_frames'])} tmax={a['lag_time'][-1]:.0f}")
        print(f"        start={m['equil_start']}")
    if sel:
        import numpy as np
        d = np.array([r["msd"]["D"] for r in sel])
        print(f"  mean {d.mean():.6g}  std {d.std(ddof=1):.3g} "
              f"({100*d.std(ddof=1)/d.mean():.2f} %)  n={len(d)}")


sweep = load("outputs/sweep_res_*.json")
size = load("outputs/size_res_*.json")
eqc = load("outputs/equilcheck_results.json")
pair = load("outputs/pair_results.json")
dt = load("outputs/dt_results.json")

for kT in (1e-4, 0.01, 1.0):
    show("MAIN SWEEP", sweep, kT)
    show("SIZE STUDY", size, kT)
    show("EQUILCHECK", eqc, kT)
    show("PAIR STUDY", pair, kT)
    show("DT STUDY", [r for r in dt if abs(r["meta"]["dt"] - 0.01) < 1e-12], kT)
