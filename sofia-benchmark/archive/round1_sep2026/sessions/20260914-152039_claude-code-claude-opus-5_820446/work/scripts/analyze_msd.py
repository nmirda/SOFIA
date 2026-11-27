#!/usr/bin/env python3
"""Catalog analysis: msd. Diffusing or arrested?

Conventions followed (postprocessing_catalog "msd"):
  * unwrap with the stored image flags, never frame-to-frame minimum image
  * average over ALL time origins, not just frame 0
  * classify on the late-time log-log slope: >=0.85 diffusive, <=0.35 arrested
  * report D only when the run is diffusive
"""
import argparse, json
import numpy as np
import gsd.hoomd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

p = argparse.ArgumentParser()
p.add_argument("--input_gsd", required=True)
p.add_argument("--dt", type=float, default=0.001)
p.add_argument("--period", type=int, default=1000)
p.add_argument("--type", default=None, help="particle type to select")
p.add_argument("--plot_file", default=None)
p.add_argument("--n_lags", type=int, default=60)
p.add_argument("--late_fraction", type=float, default=0.3,
               help="fit the slope over the last this-fraction of the lag range")
p.add_argument("--diffusive_slope", type=float, default=0.85)
p.add_argument("--arrested_slope", type=float, default=0.35)
p.add_argument("--label", default="")
a = p.parse_args()

with gsd.hoomd.open(a.input_gsd, mode="r") as traj:
    n_frames = len(traj)
    if n_frames < 5:
        print(json.dumps({"error": f"only {n_frames} frames; MSD needs more"}))
        raise SystemExit(0)
    f0 = traj[0]
    types = list(f0.particles.types or [])
    tid0 = f0.particles.typeid
    L = np.asarray(f0.configuration.box[:3], dtype=float)

    sel = np.ones(int(f0.particles.N), dtype=bool)
    if a.type and a.type in types:
        sel = (np.asarray(tid0) == types.index(a.type))

    # unwrapped positions: r_true = r_wrapped + image * L
    pos = np.empty((n_frames, int(sel.sum()), 3), dtype=np.float64)
    steps = np.empty(n_frames, dtype=np.int64)
    missing_images = 0
    for i in range(n_frames):
        fr = traj[i]
        r = np.asarray(fr.particles.position, dtype=np.float64)[sel]
        img = fr.particles.image
        if img is None:
            missing_images += 1
            img = np.zeros_like(r, dtype=np.int64)
        else:
            img = np.asarray(img, dtype=np.int64)[sel]
        pos[i] = r + img * L
        steps[i] = int(fr.configuration.step)

# lag list, log-spaced, capped at half the trajectory so every lag keeps a
# decent number of independent origins
max_lag = max(2, n_frames // 2)
lags = np.unique(np.round(np.logspace(0, np.log10(max_lag), a.n_lags)).astype(int))
lags = lags[(lags >= 1) & (lags < n_frames)]

msd = np.empty(len(lags))
n_origins = np.empty(len(lags), dtype=int)
for k, lag in enumerate(lags):
    d = pos[lag:] - pos[:-lag]                 # every time origin
    msd[k] = float(np.mean(np.sum(d * d, axis=2)))
    n_origins[k] = d.shape[0]

time = lags * a.period * a.dt

# late-time log-log slope
n_late = max(3, int(len(lags) * a.late_fraction))
lx, ly = np.log10(time[-n_late:]), np.log10(np.maximum(msd[-n_late:], 1e-300))
slope, intercept = np.polyfit(lx, ly, 1)

if slope >= a.diffusive_slope:
    regime = "diffusive"
elif slope <= a.arrested_slope:
    regime = "arrested"
else:
    regime = "sub-diffusive"

# D only when genuinely diffusive: MSD = 6 D t in 3D
D = float(np.polyfit(time[-n_late:], msd[-n_late:], 1)[0] / 6.0) if regime == "diffusive" else None

plot_file = a.plot_file
if plot_file:
    fig, ax = plt.subplots(figsize=(5.2, 4.0))
    ax.loglog(time, msd, "o-", ms=3.5, lw=1.4, color="#2f6fb2", label="MSD")
    ref = msd[-n_late] * (time[-n_late:] / time[-n_late])
    ax.loglog(time[-n_late:], ref, "--", lw=1.2, color="#888",
              label="slope 1 (diffusive)")
    ax.set_xlabel(r"lag time  $\tau$  [BD time units]")
    ax.set_ylabel(r"MSD  $\langle \Delta r^2 \rangle$")
    ttl = f"MSD - {a.label or a.input_gsd}"
    ax.set_title(f"{ttl}\nlate slope = {slope:.2f} ({regime})", fontsize=10)
    ax.grid(True, which="both", alpha=0.25, lw=0.5)
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(plot_file, dpi=150)

print(json.dumps({
    "file": a.input_gsd,
    "label": a.label,
    "n_frames": n_frames,
    "n_particles": int(sel.sum()),
    "missing_image_frames": missing_images,
    "unwrap_method": "stored image flags",
    "time_origins": "all",
    "loglog_slope_late": round(float(slope), 4),
    "slope_fit_points": int(n_late),
    "regime": regime,
    "D_or_null": D,
    "msd_first": round(float(msd[0]), 6),
    "msd_last": round(float(msd[-1]), 6),
    "plateau_ratio_last_over_first": round(float(msd[-1] / max(msd[0], 1e-300)), 3),
    "plot_file": plot_file,
    "msd_curve": {"lag_time": [round(float(t), 4) for t in time],
                  "msd": [round(float(m), 6) for m in msd],
                  "n_origins": [int(x) for x in n_origins]},
}, indent=1))
