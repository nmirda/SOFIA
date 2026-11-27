#!/usr/bin/env python3
"""Catalog analysis: msd. Diffusing or arrested?

Conventions followed (postprocessing_catalog "msd"):
  * unwrap with the stored image flags, never frame-to-frame minimum image
  * average over ALL time origins, not just frame 0
  * classify on the late-time log-log slope: >=0.85 diffusive, <=0.35 arrested
  * report a fitted D (D_or_null) ONLY when the run is genuinely diffusive --
    fitting a line through a plateau returns a meaningless number
  * ALSO report D as a ratio against the equilibrium (D0=0) run. Because the
    fitted D does not exist for a sub-diffusive curve, the ratio is built from
    a chord estimate D_eff = MSD(t_max)/(6 t_max), which is defined for every
    curve and is compared at the SAME lag time in both runs. Pass the
    equilibrium run's own JSON with --control_msd_json.

--start_frame restricts every time origin to the settled part of a run. The
default (0) is the catalog convention and is what the headline numbers use; a
second pass with --start_frame set to the half-way point is a supplementary
diagnostic, because averaging over all origins from frame 0 folds the one-off
aggregation transient (particles falling into the forming network) into the
same average as the steady network's creep, which inflates both the MSD and
its late-time slope.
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
p.add_argument("--period", type=int, default=10000)
p.add_argument("--type", default=None, help="particle type to select")
p.add_argument("--plot_file", default=None)
p.add_argument("--n_lags", type=int, default=60)
p.add_argument("--late_fraction", type=float, default=0.3,
               help="fit the slope over the last this-fraction of the lag range")
p.add_argument("--diffusive_slope", type=float, default=0.85)
p.add_argument("--arrested_slope", type=float, default=0.35)
p.add_argument("--start_frame", type=int, default=0,
               help="ignore frames before this one (0 = catalog default)")
p.add_argument("--control_msd_json", default=None,
               help="the equilibrium run's msd json, for D_ratio_vs_equilibrium")
p.add_argument("--label", default="")
a = p.parse_args()

with gsd.hoomd.open(a.input_gsd, mode="r") as traj:
    n_total = len(traj)
    start = max(0, a.start_frame)
    n_frames = n_total - start
    if n_frames < 5:
        print(json.dumps({"error": f"only {n_frames} usable frames; MSD needs more"}))
        raise SystemExit(0)
    f0 = traj[start]
    types = list(f0.particles.types or [])
    L = np.asarray(f0.configuration.box[:3], dtype=float)

    sel = np.ones(int(f0.particles.N), dtype=bool)
    if a.type and a.type in types:
        sel = (np.asarray(f0.particles.typeid) == types.index(a.type))

    # unwrapped positions: r_true = r_wrapped + image * L
    pos = np.empty((n_frames, int(sel.sum()), 3), dtype=np.float64)
    steps = np.empty(n_frames, dtype=np.int64)
    missing_images = 0
    for k in range(n_frames):
        fr = traj[start + k]
        r = np.asarray(fr.particles.position, dtype=np.float64)[sel]
        img = fr.particles.image
        if img is None:
            missing_images += 1
            img = np.zeros_like(r, dtype=np.int64)
        else:
            img = np.asarray(img, dtype=np.int64)[sel]
        pos[k] = r + img * L
        steps[k] = int(fr.configuration.step)

# lag list, log-spaced, capped at half the (used) trajectory so every lag keeps
# a decent number of independent origins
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

# fitted D only when genuinely diffusive: MSD = 6 D t in 3D
D = float(np.polyfit(time[-n_late:], msd[-n_late:], 1)[0] / 6.0) if regime == "diffusive" else None

# chord estimate: always defined, used only for the run-to-run ratio
t_ref = float(time[-1])
D_eff = float(msd[-1] / (6.0 * t_ref))

out = {
    "file": a.input_gsd,
    "label": a.label,
    "n_frames_in_file": n_total,
    "start_frame": int(start),
    "n_frames": int(n_frames),
    "step_range_used": [int(steps[0]), int(steps[-1])],
    "n_particles": int(sel.sum()),
    "missing_image_frames": missing_images,
    "unwrap_method": "stored image flags",
    "time_origins": "all",
    "loglog_slope_late": round(float(slope), 4),
    "slope_fit_points": int(n_late),
    "regime": regime,
    "D_or_null": D,
    "D_eff_chord": D_eff,
    "D_eff_chord_definition": "MSD(t_max)/(6*t_max); defined for any regime, "
                              "used only to compare two runs at the same lag",
    "D_eff_reference_lag_time": round(t_ref, 4),
    "msd_first": round(float(msd[0]), 6),
    "msd_last": round(float(msd[-1]), 6),
    "plateau_ratio_last_over_first": round(float(msd[-1] / max(msd[0], 1e-300)), 3),
    "msd_curve": {"lag_time": [round(float(t), 4) for t in time],
                  "msd": [round(float(m), 6) for m in msd],
                  "n_origins": [int(x) for x in n_origins]},
}

# --- ratio against the equilibrium run ------------------------------------
out["D_ratio_vs_equilibrium"] = None
if a.control_msd_json:
    ctl = json.load(open(a.control_msd_json))
    ctl_D_eff = ctl.get("D_eff_chord")
    ctl_t = ctl.get("D_eff_reference_lag_time")
    if ctl_D_eff:
        same_lag = (ctl_t is not None and abs(ctl_t - t_ref) / max(t_ref, 1e-12) < 0.01)
        out["D_ratio_vs_equilibrium"] = round(D_eff / ctl_D_eff, 5)
        out["D_reduction_factor_vs_equilibrium"] = round(ctl_D_eff / D_eff, 3)
        out["ratio_basis"] = {
            "gel_D_eff_chord": D_eff,
            "equilibrium_D_eff_chord": ctl_D_eff,
            "compared_at_same_lag_time": bool(same_lag),
            "gel_lag_time": round(t_ref, 4),
            "equilibrium_lag_time": ctl_t,
        }
        if ctl.get("D_or_null") and D:
            out["D_ratio_vs_equilibrium_fittedD"] = round(D / ctl["D_or_null"], 5)

if a.plot_file:
    fig, ax = plt.subplots(figsize=(5.2, 4.0))
    ax.loglog(time, msd, "o-", ms=3.5, lw=1.4, color="#0072B2", label="MSD")
    ref = msd[-n_late] * (time[-n_late:] / time[-n_late])
    ax.loglog(time[-n_late:], ref, "--", lw=1.2, color="0.4",
              label="slope 1 (diffusive)")
    ax.set_xlabel(r"lag time  $\tau$  [BD time units]")
    ax.set_ylabel(r"MSD  $\langle |\Delta \mathbf{r}|^2 \rangle$  [$R^2$]")
    ax.set_title(f"MSD - {a.label or a.input_gsd}\n"
                 f"late slope = {slope:.2f} ({regime})", fontsize=10)
    ax.grid(True, which="both", alpha=0.25, lw=0.5)
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(a.plot_file, dpi=150)
out["plot_file"] = a.plot_file

print(json.dumps(out, indent=1))
