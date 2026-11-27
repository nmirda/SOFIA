#!/usr/bin/env python
"""Dynamical-arrest test on the LATE part of the gelation trajectory.

Why this is needed: run_analysis.py averages the MSD over all time origins of
the whole gelation run, so it mixes the fluid stage (the colloids are still
dispersed and freely diffusing for the first ~0.3e6 steps) with the arrested
stage.  That average necessarily looks diffusive and understates the slowdown.
The verdict convention asks for the late-time behaviour, so the MSD is
recomputed here over a window taken from the END of the run, and compared with
the equilibrium (D0 = 0) run sampled at the SAME frame spacing and over the
same lag range.

Colloids only, unwrapped with the stored images, periodic box.  Reported with
and without removal of the drift of the colloid centre of mass (the colloid
subset can drift against the solvent even though total momentum is conserved).
"""
import argparse
import json

import numpy as np
import gsd.hoomd


def read_window(path, frames, colloid_typeid=1):
    pos, img, steps = [], [], []
    with gsd.hoomd.open(path, mode="r") as t:
        L = float(t[0].configuration.box[0])
        for i in frames:
            f = t[i]
            tid = np.asarray(f.particles.typeid)
            sel = tid == colloid_typeid
            pos.append(np.asarray(f.particles.position, dtype=np.float64)[sel])
            img.append(np.asarray(f.particles.image, dtype=np.float64)[sel])
            steps.append(int(f.configuration.step))
    return np.stack(pos), np.stack(img), np.array(steps), L


def msd_all_origins(unw):
    nf = unw.shape[0]
    msd = np.zeros(nf)
    for lag in range(1, nf):
        d = unw[lag:] - unw[:-lag]
        msd[lag] = float(np.mean(np.sum(d * d, axis=-1)))
    return msd


def analyse(unw, frame_dt, label, com_removed):
    nf = unw.shape[0]
    msd = msd_all_origins(unw)
    lag = np.arange(nf) * frame_dt
    lo, hi = lag[max(1, nf // 10)], lag[nf // 2]
    sel = (lag >= lo) & (lag <= hi) & (msd > 0)
    slope = float(np.polyfit(np.log(lag[sel]), np.log(msd[sel]), 1)[0])
    D = float(np.polyfit(lag[sel], msd[sel], 1)[0]) / 6.0
    return dict(label=label, com_drift_removed=com_removed, n_frames=nf,
                frame_dt=frame_dt, window_time=float(lag[-1]),
                fit_window=[float(lo), float(hi)], loglog_slope=slope,
                D_effective=D, msd_at_half_window=float(msd[nf // 2]),
                msd_final=float(msd[-1]), lag_time=lag.tolist(),
                msd=msd.tolist())


def block(path, frames, frame_dt, label):
    pos, img, steps, L = read_window(path, frames)
    unw = pos + img * L
    out = [analyse(unw, frame_dt, label, False)]
    out.append(analyse(unw - unw.mean(axis=1, keepdims=True), frame_dt,
                       label, True))
    for o in out:
        o["first_step"], o["last_step"] = int(steps[0]), int(steps[-1])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gel", default="outputs/Gelation-DPD-part00.gsd")
    ap.add_argument("--eq", default="outputs/Equilibrium-DPD.gsd")
    ap.add_argument("--nwin", type=int, default=51)
    ap.add_argument("--dt", type=float, default=1e-3)
    ap.add_argument("--gel-period", type=int, default=10000)
    ap.add_argument("--eq-period", type=int, default=1000)
    ap.add_argument("--out", default="outputs/late-msd.json")
    a = ap.parse_args()

    with gsd.hoomd.open(a.gel, mode="r") as t:
        ng = len(t)
    with gsd.hoomd.open(a.eq, mode="r") as t:
        ne = len(t)
    stride = a.gel_period // a.eq_period          # same frame spacing in time
    frame_dt = a.gel_period * a.dt

    res = {}
    res["gel_late"] = block(a.gel, range(ng - a.nwin, ng), frame_dt, "gel late")
    res["gel_early"] = block(a.gel, range(0, a.nwin), frame_dt, "gel early")
    eq_frames = range(ne - 1 - (a.nwin - 1) * stride, ne, stride)
    res["equilibrium_late"] = block(a.eq, eq_frames, frame_dt, "equilibrium run")

    def pick(k, com):
        return [d for d in res[k] if d["com_drift_removed"] is com][0]

    summary = {}
    for com in (False, True):
        g, e, g0 = pick("gel_late", com), pick("equilibrium_late", com), pick("gel_early", com)
        summary[f"com_removed_{com}"] = dict(
            gel_late_slope=g["loglog_slope"], gel_late_D=g["D_effective"],
            gel_early_slope=g0["loglog_slope"], gel_early_D=g0["D_effective"],
            equilibrium_slope=e["loglog_slope"], equilibrium_D=e["D_effective"],
            D_ratio_equilibrium_over_gel_late=(e["D_effective"] / g["D_effective"]
                                               if g["D_effective"] else None),
            gel_late_msd_at_window_end=g["msd_final"],
            equilibrium_msd_at_window_end=e["msd_final"],
            msd_ratio_equilibrium_over_gel_late=(e["msd_final"] / g["msd_final"]
                                                 if g["msd_final"] else None),
            arrest_by_slope=bool(g["loglog_slope"] <= 0.35),
            arrest_by_D_ratio=bool(e["D_effective"] / g["D_effective"] >= 10.0)
            if g["D_effective"] else None)
    res["summary"] = summary
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(summary, indent=1))
    for k in ("gel_late", "gel_early", "equilibrium_late"):
        d = pick(k, True)
        print(f"{k}: steps {d['first_step']:,}-{d['last_step']:,}, window "
              f"{d['window_time']:.0f} tau, slope {d['loglog_slope']:.3f}, "
              f"D {d['D_effective']:.5f}, MSD(end) {d['msd_final']:.4f}")


if __name__ == "__main__":
    main()
