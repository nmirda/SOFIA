"""MSD and D for one reference solvent trajectory.

Positions are unwrapped with the image flags, the system center of mass is removed
frame by frame, and the MSD is averaged over all particles and all time origins.

D is fitted as MSD = 6 D t + c over a lag window. Two windows are reported:
  * "protocol": 10-250 tau, the window the agents used on 1000-tau runs;
  * "long":     lags between 3 and 10 tau_struct (tau_struct = 0.226 / kT), clipped
                to at most half the run, i.e. after the beads have rearranged
                several times. This is the asymptotic D.
The compensated MSD/(6t) curve is saved too, so the plateau can be checked by eye.
"""

import argparse
import json

import gsd.hoomd
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("gsd")
ap.add_argument("--kT", type=float, required=True)
ap.add_argument("--dt", type=float, default=0.01)
ap.add_argument("--out", required=True)
args = ap.parse_args()

with gsd.hoomd.open(args.gsd, "r") as tr:
    n = len(tr)
    box = tr[0].configuration.box[:3]
    steps = np.array([f.configuration.step for f in tr])
    X = np.empty((n, tr[0].particles.N, 3))
    kin, pe = [], []
    for i, f in enumerate(tr):
        X[i] = f.particles.position + f.particles.image * box
        lg = f.log
        kin.append(float(lg["md/compute/ThermodynamicQuantities/kinetic_temperature"][0]))
        pe.append(float(lg["md/compute/ThermodynamicQuantities/potential_energy"][0]))

t = (steps - steps[0]) * args.dt
dt_frame = t[1] - t[0]
com = X.mean(axis=1, keepdims=True)
com_disp = float(np.linalg.norm(com[-1, 0] - com[0, 0]))
X = X - com

lags = np.unique(np.round(np.logspace(0, np.log10(n - 1), 80)).astype(int))
msd = np.array([np.mean(np.sum((X[l:] - X[:-l]) ** 2, axis=2)) for l in lags])
tl = lags * dt_frame


def fit(t1, t2):
    m = (tl >= t1) & (tl <= t2)
    if m.sum() < 3:
        return None
    a, c = np.polyfit(tl[m], msd[m], 1)
    s = np.polyfit(np.log(tl[m]), np.log(msd[m]), 1)[0]
    return dict(t1=float(t1), t2=float(t2), D=float(a / 6.0), npts=int(m.sum()), loglog_slope=float(s))


tau_s = 0.226 / args.kT
T = t[-1]
res = dict(
    file=args.gsd, kT=args.kT, N=int(X.shape[1]), L=float(box[0]), run_tau=float(T),
    tau_struct=tau_s, run_over_tau_struct=float(T / tau_s),
    kT_measured=float(np.mean(kin[1:])), kT_rel_error=float(np.mean(kin[1:]) / args.kT - 1),
    PE_over_NkT=float(np.mean(pe[1:]) / X.shape[1] / args.kT),
    com_displacement=com_disp,
    protocol=fit(10.0, 250.0),
    long=fit(min(3 * tau_s, T / 4), min(10 * tau_s, T / 2)),
    lag_tau=tl.tolist(), msd=msd.tolist(),
)
json.dump(res, open(args.out, "w"))
g = lambda r, k: "n/a" if r is None else f"{r[k]:.5g}"
print(f"kT={args.kT:g} N={res['N']} T={T:g} T/tau_s={T/tau_s:.1f} kT_err={100*res['kT_rel_error']:+.2f}% "
      f"PE/NkT={res['PE_over_NkT']:.3f} D_protocol={g(res['protocol'], 'D')} "
      f"D_long={g(res['long'], 'D')} slope_long={g(res['long'], 'loglog_slope')}")
