"""msd analysis for task bd-gel-phi010, both trajectories. Requires the
postproc-venv (has freud) -- run with:
  /projects/props/Narges/software/postproc-venv/bin/python3 scripts/analyze_msd.py

Uses freud.msd.MSD(mode='window') which averages over ALL time origins
(not just frame 0), and unwraps positions with the stored image flags
(per postprocessing_catalog convention -- frame-to-frame minimum-image
differencing breaks when a particle moves more than L/2 between saved
frames).

NOTE on the late-time fit window: in 'window' mode the number of
independent time origins available at lag index i is (n_frames - i), so
the last ~20-30% of the curve is estimated from very few origins (down to
a single pair at the very last point) and is dominated by noise, not
dynamics -- verified on this trajectory: local point-to-point slope grows
monotonically from ~1.3 at 2/3 of the curve to >6 at the very end, which
is unphysical for overdamped BD. The fit window below is restricted to
[0.25*n, 0.5*n], which still probes long-time behaviour (well past any
short-time caging) while keeping at least half the frames as origins.
"""
import json

import freud
import gsd.hoomd
import numpy as np

FILES = dict(equilibrium="outputs/Equilibrium-BD.gsd", gel="outputs/Gelation-BD.gsd")
DT = 1.0e-3
PERIODS = dict(equilibrium=5000, gel=20000)
FIT_LO_FRAC = 0.25
FIT_HI_FRAC = 0.50

raw = {}
for label, path in FILES.items():
    period = PERIODS[label]
    positions = []
    images = []
    steps = []
    box = None
    with gsd.hoomd.open(path, mode="r") as f:
        for idx in range(len(f)):
            snap = f[idx]
            if box is None:
                Lx, Ly, Lz = snap.configuration.box[:3]
                box = freud.box.Box(Lx=Lx, Ly=Ly, Lz=Lz)
            positions.append(np.array(snap.particles.position, dtype=np.float64))
            img = snap.particles.image
            if img is None or len(img) == 0:
                img = np.zeros_like(positions[-1], dtype=np.int32)
            images.append(np.array(img, dtype=np.float64))
            steps.append(int(snap.configuration.step))

    positions = np.stack(positions, axis=0)
    images = np.stack(images, axis=0)
    steps = np.array(steps)
    lag_steps = steps - steps[0]
    lag_time = lag_steps * DT

    msd_calc = freud.msd.MSD(box=box, mode="window")
    msd_calc.compute(positions=positions, images=images)
    msd_curve = np.asarray(msd_calc.msd)

    n = len(msd_curve)
    lo = max(1, int(n * FIT_LO_FRAC))
    hi = max(lo + 2, int(n * FIT_HI_FRAC))
    x = np.log(lag_time[lo:hi])
    y = np.log(np.clip(msd_curve[lo:hi], 1e-12, None))
    if len(x) >= 2 and np.all(np.isfinite(x)) and np.all(np.isfinite(y)):
        slope_late = float(np.polyfit(x, y, 1)[0])
    else:
        slope_late = None

    if slope_late is not None and slope_late >= 0.85:
        regime = "diffusive"
    elif slope_late is not None and slope_late <= 0.35:
        regime = "arrested"
    elif slope_late is not None:
        regime = "subdiffusive"
    else:
        regime = "unknown"

    D = None
    if regime == "diffusive":
        t_lin = lag_time[lo:hi]
        m_lin = msd_curve[lo:hi]
        if len(t_lin) >= 2 and t_lin[-1] > t_lin[0]:
            D = float(np.polyfit(t_lin, m_lin, 1)[0] / 6.0)

    raw[label] = dict(
        path=path, lag_time=lag_time.tolist(), msd_curve=msd_curve.tolist(),
        fit_window_frac=[FIT_LO_FRAC, FIT_HI_FRAC], fit_window_idx=[lo, hi],
        loglog_slope_late=slope_late, regime=regime, D_or_null=D,
    )

D_eq = raw["equilibrium"]["D_or_null"]
if D_eq is None:
    eq = raw["equilibrium"]
    lag = np.array(eq["lag_time"])
    msdc = np.array(eq["msd_curve"])
    lo, hi = eq["fit_window_idx"]
    D_eq = float(np.polyfit(lag[lo:hi], msdc[lo:hi], 1)[0] / 6.0)

for label in raw:
    D = raw[label]["D_or_null"]
    if D is not None and D_eq:
        raw[label]["D_ratio_vs_equilibrium"] = D / D_eq
    else:
        raw[label]["D_ratio_vs_equilibrium"] = None
    raw[label]["D_equilibrium_reference"] = D_eq

with open("outputs/msd_analysis.json", "w") as fh:
    json.dump(raw, fh, indent=2)

for label in raw:
    r = raw[label]
    print(label, "slope_late=%.3f regime=%s D=%s D_ratio_vs_eq=%s (fit idx %s)" % (
        r["loglog_slope_late"] if r["loglog_slope_late"] is not None else float("nan"),
        r["regime"], r["D_or_null"], r["D_ratio_vs_equilibrium"], r["fit_window_idx"]))
print("Wrote outputs/msd_analysis.json")
