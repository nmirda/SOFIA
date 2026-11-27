#!/usr/bin/env python
"""Dynamical-arrest measurement for the bd-arrest-matched task.

The task fixes the protocol exactly, and this script implements that protocol
and no other:

  * UNWRAPPED coordinates, from the stored particles/image flags (never
    frame-to-frame minimum-image differencing).
  * The colloid CENTRE-OF-MASS drift is removed before displacements are
    formed.
  * LATE WINDOW ONLY: the last quarter of the run so far.  The early
    aggregation stage is diffusive and averaging over it masks arrest.
  * MULTIPLE TIME ORIGINS inside that window: for lag m the MSD averages over
    all (nwin - m) origins and all colloids.
  * The arrest number is the log-log slope of MSD against lag time over the
    LAST DECADE of lag available in that window.
  * The lag is CAPPED at a quarter of the window, as the task requires.

Definitions this script pins down, because the task leaves them to the
implementer and two runs are only comparable if they are stated:

  lag_max      = floor((nwin - 1) / 4) frames, i.e. a quarter of the window.
                 At that lag the average still has 3/4 of the window's frames
                 as time origins, so "multiple time origins" is satisfied
                 across the whole fitted range.  (nwin = frames in the window.)
  last decade  = lag in [lag_max * frame_dt / 10, lag_max * frame_dt].
  lag sampling = ~24 log-spaced integer lags per decade.  Log spacing, not
                 linear, because an unweighted least-squares fit in log-log
                 space on linearly-spaced lags is dominated by the top of the
                 decade and biases the slope.

Both the number of fit points and the number of time origins at the longest
lag are reported with every slope, as the task requires.

The equilibrium (D0 = 0) baseline is treated differently on purpose: free
diffusion is stationary, so there is no early/late distinction and the whole
baseline trajectory is used as origin material, evaluated at the SAME lag
times (in absolute time units) as the gel window.

D is reported two ways for both runs over the same decade:
  D_secant = MSD(t_max) / (6 t_max)      <- headline; exact for free diffusion
  D_fit    = slope of a straight line through MSD(t) / 6
On a sub-diffusive gel neither is a real diffusion coefficient; the ratio is a
slowdown factor, which is what the catalogue's arrest test (b) asks for.

Criterion (c) -- potential energy and cluster count flat over the same window
-- is evaluated from the live CSV the gelation run writes.

bd-arrest-matched changes from late_window_arrest_protocol:
  * the per-axis 20-slab DENSITY PROFILE is carried into every table row
    (final min/mean and empty-slab count per axis, plus the worst value seen
    anywhere in the window and the first step in the whole run at which a slab
    went empty).  The task requires this diagnostic at every extension.
  * the live CSV may have structural columns only every --live-every frames
    (run B: an O(N^2) pair list at N = 3000 is too dear to do every frame), so
    rows are filtered to those that actually carry a structural summary
    instead of assuming the last row has one.
  * --label and --run tag each row, so run A and run B rows can live in one
    table and still be told apart.
"""
import argparse
import csv
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gsdfast import Reader  # noqa: E402

# criterion (c) thresholds: total drift across the window, as a fraction of
# the window mean, below which the quantity counts as flat.
PE_FLAT_TOL = 0.02
NCLUST_FLAT_TOL = 0.05
ARREST_SLOPE = 0.35


# ---------------------------------------------------------------------------
# trajectory reading
# ---------------------------------------------------------------------------
def frame_index(files):
    """(file, frame_in_file, step) for every frame, sorted, duplicates dropped.

    Uses the low-level reader: decoding whole Frame objects just to read the
    timestep is what made this unusably slow on a 10,000-frame file.
    """
    idx, seen = [], set()
    for fn in files:
        with Reader(fn) as r:
            for i, s in enumerate(r.steps()):
                s = int(s)
                if s in seen:
                    continue
                seen.add(s)
                idx.append((fn, i, s))
    idx.sort(key=lambda x: x[2])
    return idx


def read_frames(entries):
    """Unwrapped positions for the listed frames -> (nf, npart, 3), steps, L."""
    L = None
    by_file = {}
    for k, (fn, i, s) in enumerate(entries):
        by_file.setdefault(fn, []).append((k, i, s))
    out = [None] * len(entries)
    for fn, items in by_file.items():
        with Reader(fn) as r:
            box = r.box(0)
            if L is None:
                L = box
            for k, i, s in items:
                im = r.image(i)
                if im is None:
                    raise SystemExit(
                        f'{fn} frame {i} has no particles/image -- the MSD cannot '
                        'be unwrapped.  The GSD writer must have been given '
                        "dynamic=['property','momentum','attribute'].")
                out[k] = r.position(i) + im * box
    pos = np.stack(out)
    steps = np.array([e[2] for e in entries], dtype=np.int64)
    return pos, steps, L


# ---------------------------------------------------------------------------
# MSD over multiple origins at chosen lags
# ---------------------------------------------------------------------------
def msd_at_lags(unw, lags):
    """MSD averaged over all time origins and all particles, at integer lags."""
    out = np.zeros(len(lags))
    norigins = np.zeros(len(lags), dtype=np.int64)
    for k, m in enumerate(lags):
        d = unw[m:] - unw[:-m]
        out[k] = float(np.mean(np.sum(d * d, axis=-1)))
        norigins[k] = unw.shape[0] - m
    return out, norigins


def log_lags(lag_max, per_decade=24, lag_min=1):
    """Log-spaced unique integer lags in [lag_min, lag_max]."""
    if lag_max < lag_min:
        return np.array([], dtype=int)
    n = max(4, int(round(per_decade * math.log10(lag_max / lag_min + 1e-12) + 1)))
    v = np.unique(np.round(np.geomspace(lag_min, lag_max, n)).astype(int))
    return v[(v >= lag_min) & (v <= lag_max)]


def fit_decade(lag_t, msd, t_hi):
    """Log-log slope, and D two ways, over the decade ending at t_hi."""
    t_lo = t_hi / 10.0
    sel = (lag_t >= t_lo * (1 - 1e-9)) & (lag_t <= t_hi * (1 + 1e-9)) & (msd > 0)
    if sel.sum() < 3:
        return dict(loglog_slope=float('nan'), n_points=int(sel.sum()),
                    decade=[t_lo, t_hi], D_secant=float('nan'),
                    D_fit=float('nan'), msd_at_t_hi=float('nan'))
    slope = float(np.polyfit(np.log(lag_t[sel]), np.log(msd[sel]), 1)[0])
    lin = float(np.polyfit(lag_t[sel], msd[sel], 1)[0])
    i_hi = int(np.argmin(np.abs(lag_t - t_hi)))
    return dict(loglog_slope=slope, n_points=int(sel.sum()),
                decade=[float(t_lo), float(t_hi)],
                D_secant=float(msd[i_hi] / (6.0 * lag_t[i_hi])),
                D_fit=float(lin / 6.0),
                msd_at_t_hi=float(msd[i_hi]))


# ---------------------------------------------------------------------------
# criterion (c) and the structural columns, from the live CSV
# ---------------------------------------------------------------------------
def read_live(files):
    rows = {}
    for fn in files:
        if not os.path.exists(fn):
            continue
        with open(fn) as f:
            for r in csv.DictReader(f):
                try:
                    rows[int(r['step'])] = r
                except (TypeError, ValueError):
                    continue
    steps = np.array(sorted(rows), dtype=np.int64)
    return steps, [rows[s] for s in steps]


def _num(rows, key):
    out = []
    for r in rows:
        try:
            v = r.get(key, '')
            out.append(float(v) if v not in ('', None) else float('nan'))
        except (TypeError, ValueError):
            out.append(float('nan'))
    return np.array(out)


def flatness(steps, y, tol):
    """Total drift of a least-squares line across the window, as a fraction of
    the window mean."""
    ok = np.isfinite(y)
    if ok.sum() < 3:
        return dict(mean=float('nan'), std=float('nan'),
                    drift_fraction=float('nan'), flat=False, tol=tol,
                    n_points=int(ok.sum()))
    s, yy = steps[ok].astype(float), y[ok]
    sl = float(np.polyfit(s, yy, 1)[0])
    span = float(s[-1] - s[0])
    mean = float(yy.mean())
    drift = sl * span / (abs(mean) if abs(mean) > 1e-12 else 1.0)
    return dict(mean=mean, std=float(yy.std()), slope_per_step=sl,
                drift_fraction=float(drift), flat=bool(abs(drift) <= tol),
                tol=tol, n_points=int(ok.sum()))


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gel', nargs='+', required=True)
    ap.add_argument('--eq', nargs='+', required=True)
    ap.add_argument('--live-csv', nargs='*', default=[])
    ap.add_argument('--upto', type=int, default=0,
                    help='treat the gelation run as if it had stopped at this '
                         'step (0 = use everything present)')
    ap.add_argument('--run', default='A', help='run label carried into the table')
    ap.add_argument('--dt', type=float, default=1e-3)
    ap.add_argument('--R', type=float, default=1.0)
    ap.add_argument('--per-decade', type=int, default=24)
    ap.add_argument('--table', default='outputs/arrest-table.json')
    ap.add_argument('--out', default='')
    a = ap.parse_args()

    # ---------------- gel late window ----------------
    gidx = frame_index(a.gel)
    if a.upto:
        gidx = [e for e in gidx if e[2] <= a.upto]
    if len(gidx) < 20:
        raise SystemExit(f'only {len(gidx)} gel frames up to step {a.upto} -- too few')
    step_first, step_last = gidx[0][2], gidx[-1][2]
    if a.upto and step_last < 0.995 * a.upto:
        raise SystemExit(
            f'checkpoint not reached: the trajectory runs to step {step_last:,} '
            f'but this checkpoint asks for {a.upto:,}. Without this guard every '
            'unreached checkpoint would silently produce another row at the '
            'CURRENT last step, filling the table with near-duplicates.')
    span = step_last - step_first
    win_start = step_first + 0.75 * span            # last quarter
    widx = [e for e in gidx if e[2] >= win_start]
    if len(widx) < 12:
        raise SystemExit(f'late window has only {len(widx)} frames -- too few')

    unw, wsteps, L = read_frames(widx)
    npart = unw.shape[1]
    com = unw.mean(axis=1, keepdims=True)
    com_disp = float(np.linalg.norm(com[-1, 0] - com[0, 0]))
    unw_c = unw - com

    nwin = unw.shape[0]
    frame_dt = float(np.median(np.diff(wsteps))) * a.dt
    lag_max = max(3, (nwin - 1) // 4)
    lags = log_lags(lag_max, a.per_decade)
    msd_g, norig = msd_at_lags(unw_c, lags)
    msd_g_raw, _ = msd_at_lags(unw, lags)           # kept for the record
    lag_t = lags * frame_dt
    t_hi = float(lag_t[-1])
    gel_fit = fit_decade(lag_t, msd_g, t_hi)
    gel_fit_raw = fit_decade(lag_t, msd_g_raw, t_hi)

    # number of time origins at the longest lag INSIDE the fitted decade
    in_dec = (lag_t >= t_hi / 10.0 * (1 - 1e-9)) & (lag_t <= t_hi * (1 + 1e-9))
    norig_at_lag_max = int(norig[-1])
    norig_min_in_decade = int(norig[in_dec].min()) if in_dec.any() else -1

    # ---------------- equilibrium baseline, same lag times ----------------
    eidx = frame_index(a.eq)
    if len(eidx) < 12:
        raise SystemExit(
            f'equilibrium baseline {a.eq} has only {len(eidx)} frames. A\n'
            'baseline job that is still in the queue has written none: HOOMD\n'
            'does not flush the GSD until the run ends. Point --eq at a\n'
            'finished trajectory (the short equilibration run will do for an\n'
            'interim table -- the SLOPE does not use the baseline at all).')
    epos, esteps, eL = read_frames(eidx)
    e_frame_dt = float(np.median(np.diff(esteps))) * a.dt
    epos = epos - epos.mean(axis=1, keepdims=True)
    elags = np.unique(np.round(lag_t / e_frame_dt).astype(int))
    elags = elags[(elags >= 1) & (elags <= epos.shape[0] - 8)]
    if len(elags) < 3:
        raise SystemExit('equilibrium baseline is too short for the gel lag range')
    msd_e, enorig = msd_at_lags(epos, elags)
    elag_t = elags * e_frame_dt
    e_t_hi = float(min(t_hi, elag_t[-1]))
    eq_fit = fit_decade(elag_t, msd_e, e_t_hi)
    eq_lag_covered = bool(elag_t[-1] >= t_hi * 0.999)

    D_ratio = (eq_fit['D_secant'] / gel_fit['D_secant']
               if gel_fit['D_secant'] and np.isfinite(gel_fit['D_secant']) else None)
    D_ratio_fit = (eq_fit['D_fit'] / gel_fit['D_fit']
                   if gel_fit['D_fit'] and np.isfinite(gel_fit['D_fit']) else None)

    # ---------------- structure + criterion (c) over the same window -------
    lsteps, lrows = read_live(a.live_csv) if a.live_csv else (np.array([]), [])
    struct = {}
    slabrow = {}
    if len(lsteps):
        in_win = (lsteps >= win_start) & (lsteps <= step_last)
        ws_all, wr_all = lsteps[in_win], [lrows[i] for i in np.nonzero(in_win)[0]]
        pe = _num(wr_all, 'potential_energy')

        # structural columns exist only on the live-every frames
        nc_all = _num(wr_all, 'n_clusters')
        has_struct = np.isfinite(nc_all)
        ws, wr = ws_all[has_struct], [wr_all[i] for i in np.nonzero(has_struct)[0]]
        nc = nc_all[has_struct]
        lccf = _num(wr, 'largest_cluster_fraction')
        Z = _num(wr, 'mean_coordination')
        nd = _num(wr, 'n_perc_dirs')
        px, py, pz = (_num(wr, 'perc_x'), _num(wr, 'perc_y'), _num(wr, 'perc_z'))
        if len(ws):
            struct = {
                'n_window_rows_thermo': int(len(ws_all)),
                'n_window_rows_structure': int(len(ws)),
                'largest_cluster_fraction_final': float(lccf[-1]),
                'largest_cluster_fraction_window_mean': float(np.nanmean(lccf)),
                'n_clusters_final': int(nc[-1]),
                'n_clusters_window_mean': float(np.nanmean(nc)),
                'mean_coordination_final': float(Z[-1]),
                'mean_coordination_window_mean': float(np.nanmean(Z)),
                'percolates_xyz_final': [bool(px[-1]), bool(py[-1]), bool(pz[-1])],
                'percolates_xyz_window_any': [bool(np.nanmax(px)),
                                              bool(np.nanmax(py)),
                                              bool(np.nanmax(pz))],
                'percolates_xyz_window_frac': [float(np.nanmean(px)),
                                               float(np.nanmean(py)),
                                               float(np.nanmean(pz))],
                'n_perc_dirs_final': int(nd[-1]),
                'n_perc_dirs_window_min': int(np.nanmin(nd)),
                'frac_window_frames_3d': float(np.mean(nd >= 3)),
                'potential_energy_final': float(pe[np.isfinite(pe)][-1]),
                'potential_energy_flatness': flatness(ws_all, pe, PE_FLAT_TOL),
                'n_clusters_flatness': flatness(ws, nc, NCLUST_FLAT_TOL),
                'largest_cluster_fraction_flatness': flatness(ws, lccf, PE_FLAT_TOL),
            }
            # ---- the required slab density diagnostic ----
            mom = {ax: _num(wr, f'slab_minovermean_{ax}') for ax in 'xyz'}
            emp = {ax: _num(wr, f'slab_empty_{ax}') for ax in 'xyz'}
            if np.isfinite(mom['x']).any():
                # first step ANYWHERE in the run (not just the window) at which
                # some axis had a completely empty slab
                e_all = {ax: _num(lrows, f'slab_empty_{ax}') for ax in 'xyz'}
                anyempty = np.zeros(len(lsteps), dtype=bool)
                for ax in 'xyz':
                    anyempty |= (np.nan_to_num(e_all[ax], nan=0.0) > 0)
                first_gap = int(lsteps[anyempty][0]) if anyempty.any() else None
                first_gap_axis = None
                if first_gap is not None:
                    k0 = int(np.nonzero(lsteps == first_gap)[0][0])
                    first_gap_axis = [ax for ax in 'xyz'
                                      if np.nan_to_num(e_all[ax][k0], nan=0.0) > 0]
                slabrow = {
                    'nslab': 20,
                    'min_over_mean_final': [float(mom[ax][-1]) for ax in 'xyz'],
                    'min_over_mean_window_worst': [float(np.nanmin(mom[ax]))
                                                   for ax in 'xyz'],
                    'n_empty_final': [int(emp[ax][-1]) for ax in 'xyz'],
                    'n_empty_window_max': [int(np.nanmax(emp[ax])) for ax in 'xyz'],
                    'first_step_with_empty_slab': first_gap,
                    'first_empty_slab_axes': first_gap_axis,
                }

    crit_a = bool(np.isfinite(gel_fit['loglog_slope'])
                  and gel_fit['loglog_slope'] <= ARREST_SLOPE)
    crit_c = bool(struct
                  and struct['potential_energy_flatness']['flat']
                  and struct['n_clusters_flatness']['flat'])

    row = {
        'run': a.run,
        'gelation_steps': int(step_last - step_first),
        'gel_first_step': int(step_first),
        'gel_last_step': int(step_last),
        'n_gel_frames': len(gidx),
        'window_steps': [int(wsteps[0]), int(wsteps[-1])],
        'window_n_frames': int(nwin),
        'window_span_steps': int(wsteps[-1] - wsteps[0]),
        'frame_dt_time': frame_dt,
        'lag_max_frames': int(lag_max),
        'lag_max_time': t_hi,
        'lag_max_steps': int(lag_max * round(frame_dt / a.dt)),
        'n_origins_at_lag_max': norig_at_lag_max,
        'n_origins_min_in_fitted_decade': norig_min_in_decade,
        'com_drift_over_window': com_disp,
        'late_window_slope': gel_fit['loglog_slope'],
        'late_window_slope_no_com_removal': gel_fit_raw['loglog_slope'],
        'fit_decade_time': gel_fit['decade'],
        'fit_n_points': gel_fit['n_points'],
        'plateau_msd_R2': gel_fit['msd_at_t_hi'] / (a.R ** 2),
        'D_gel_secant': gel_fit['D_secant'],
        'D_gel_fit': gel_fit['D_fit'],
        'D_eq_secant': eq_fit['D_secant'],
        'D_eq_fit': eq_fit['D_fit'],
        'eq_slope': eq_fit['loglog_slope'],
        'eq_covers_full_gel_lag_range': eq_lag_covered,
        'D_ratio_eq_over_gel': D_ratio,
        'D_ratio_eq_over_gel_fitD': D_ratio_fit,
        'criterion_a_slope_le_0.35': crit_a,
        'criterion_c_pe_and_nclusters_flat': crit_c,
        'structure': struct,
        'slab': slabrow,
        'curves': {
            'gel_lag_time': lag_t.tolist(),
            'gel_msd': msd_g.tolist(),
            'gel_n_origins': norig.tolist(),
            'eq_lag_time': elag_t.tolist(),
            'eq_msd': msd_e.tolist(),
        },
        'N_colloids': int(npart),
        'box_L': L.tolist(),
    }

    # ---------------- append to the running extension table ----------------
    table = []
    if os.path.exists(a.table):
        with open(a.table) as f:
            table = json.load(f)
    table = [t for t in table
             if not (t.get('run', 'A') == row['run']
                     and t['gelation_steps'] == row['gelation_steps'])]
    table.append(row)
    table.sort(key=lambda t: (t.get('run', 'A'), t['gelation_steps']))

    # criterion (b): (a) satisfied in two SUCCESSIVE extensions OF THE SAME RUN
    by_run = {}
    for t in table:
        by_run.setdefault(t.get('run', 'A'), []).append(t)
    for rows_ in by_run.values():
        for k, t in enumerate(rows_):
            prev = rows_[k - 1] if k > 0 else None
            t['criterion_b_two_successive'] = bool(
                t['criterion_a_slope_le_0.35'] and prev is not None
                and prev['criterion_a_slope_le_0.35'])
            t['ARRESTED'] = bool(t['criterion_a_slope_le_0.35']
                                 and t['criterion_b_two_successive']
                                 and t['criterion_c_pe_and_nclusters_flat'])
    os.makedirs(os.path.dirname(a.table) or '.', exist_ok=True)
    with open(a.table, 'w') as f:
        json.dump(table, f)
    if a.out:
        with open(a.out, 'w') as f:
            json.dump(row, f, indent=1)

    # ---------------- report ----------------
    print(f'=== run {a.run}: arrest measurement, gelation steps '
          f'{row["gelation_steps"]:,} ===')
    print(f'  late window            : steps {row["window_steps"][0]:,} - '
          f'{row["window_steps"][1]:,}  ({nwin} frames, last quarter)')
    print(f'  lag range in window    : {frame_dt:g} - {t_hi:g} time units '
          f'(1 - {lag_max} frames, cap = window/4)')
    print(f'  origins at longest lag : {norig_at_lag_max} '
          f'(min inside fitted decade {norig_min_in_decade})')
    print(f'  fitted decade          : {gel_fit["decade"][0]:g} - '
          f'{gel_fit["decade"][1]:g}  ({gel_fit["n_points"]} fit points)')
    print(f'  COM drift over window  : {com_disp:.4f} R')
    print(f'  LATE-WINDOW SLOPE      : {gel_fit["loglog_slope"]:.4f}   '
          f'(without COM removal {gel_fit_raw["loglog_slope"]:.4f})')
    print(f'  plateau MSD at lag_max : {row["plateau_msd_R2"]:.4f} R^2')
    print(f'  D_gel  (secant / fit)  : {gel_fit["D_secant"]:.6g} / {gel_fit["D_fit"]:.6g}')
    print(f'  D_eq   (secant / fit)  : {eq_fit["D_secant"]:.6g} / {eq_fit["D_fit"]:.6g}'
          f'   [eq slope {eq_fit["loglog_slope"]:.3f}]')
    print(f'  D_eq / D_gel           : {D_ratio:.2f}' if D_ratio
          else '  D_eq / D_gel : n/a')
    print(f'  eq covers gel lag range: {eq_lag_covered}')
    if struct:
        print(f'  largest cluster frac   : {struct["largest_cluster_fraction_final"]:.4f}')
        print(f'  n clusters             : {struct["n_clusters_final"]}')
        print(f'  mean coordination Z    : {struct["mean_coordination_final"]:.4f}')
        print(f'  percolation (x,y,z)    : {struct["percolates_xyz_final"]}  '
              f'({struct["n_perc_dirs_final"]} dirs; 3-D in '
              f'{100 * struct["frac_window_frames_3d"]:.0f}% of window frames)')
        print(f'  PE drift over window   : '
              f'{struct["potential_energy_flatness"]["drift_fraction"]:+.4f} '
              f'(flat if |x|<={PE_FLAT_TOL})  -> '
              f'{struct["potential_energy_flatness"]["flat"]}')
        print(f'  n_clusters drift       : '
              f'{struct["n_clusters_flatness"]["drift_fraction"]:+.4f} '
              f'(flat if |x|<={NCLUST_FLAT_TOL}) -> '
              f'{struct["n_clusters_flatness"]["flat"]}')
    if slabrow:
        print(f'  slab min/mean (x,y,z)  : '
              + ' '.join(f'{v:.3f}' for v in slabrow['min_over_mean_final'])
              + f'   worst in window: '
              + ' '.join(f'{v:.3f}' for v in slabrow['min_over_mean_window_worst']))
        print(f'  slab empty bins        : {slabrow["n_empty_final"]} '
              f'(max in window {slabrow["n_empty_window_max"]})')
        print(f'  first empty slab       : step '
              f'{slabrow["first_step_with_empty_slab"]} '
              f'axes {slabrow["first_empty_slab_axes"]}')
    cur = [t for t in table if t.get('run', 'A') == row['run']
           and t['gelation_steps'] == row['gelation_steps']][0]
    print(f'  (a) slope <= {ARREST_SLOPE}       : {cur["criterion_a_slope_le_0.35"]}')
    print(f'  (b) two successive     : {cur["criterion_b_two_successive"]}')
    print(f'  (c) PE + nclust flat   : {cur["criterion_c_pe_and_nclusters_flat"]}')
    print(f'  ==> ARRESTED           : {cur["ARRESTED"]}')

    print('\n=== extension table so far ===')
    hdr = (f'{"run":>3s} {"gel steps":>12s} {"slope":>7s} {"nfit":>5s} {"orig":>6s} '
           f'{"plateau/R^2":>12s} {"D_eq/D_gel":>11s} {"lccf":>6s} {"nclust":>7s} '
           f'{"Z":>6s} {"perc":>5s} {"slab min/mean xyz":>21s} {"empty":>7s} {"arr":>4s}')
    print(hdr)
    print('-' * len(hdr))
    for t in table:
        s = t.get('structure') or {}
        sl = t.get('slab') or {}
        pxyz = s.get('percolates_xyz_final', [False, False, False])
        ptxt = ''.join('xyz'[i] if pxyz[i] else '-' for i in range(3))
        mom = sl.get('min_over_mean_final', [float('nan')] * 3)
        emp = sl.get('n_empty_final', [-1] * 3)
        print(f'{t.get("run","A"):>3s} {t["gelation_steps"]:>12,d} '
              f'{t["late_window_slope"]:>7.3f} {t["fit_n_points"]:>5d} '
              f'{t["n_origins_at_lag_max"]:>6d} '
              f'{t["plateau_msd_R2"]:>12.4f} '
              f'{(t["D_ratio_eq_over_gel"] or float("nan")):>11.1f} '
              f'{s.get("largest_cluster_fraction_final", float("nan")):>6.3f} '
              f'{s.get("n_clusters_final", -1):>7d} '
              f'{s.get("mean_coordination_final", float("nan")):>6.2f} '
              f'{ptxt:>5s} '
              f'{mom[0]:>6.3f}{mom[1]:>7.3f}{mom[2]:>7.3f} '
              f'{emp[0]:>2d}{emp[1]:>2d}{emp[2]:>2d} '
              f'{"YES" if t["ARRESTED"] else "no":>4s}')
    print(f'\nwrote {a.table}')


if __name__ == '__main__':
    main()
