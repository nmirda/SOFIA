#!/usr/bin/env python
"""Dynamical-arrest measurement for the bd-gel-arrest task.

The task fixes the protocol exactly, and this script implements that protocol
and no other:

  * UNWRAPPED coordinates, from the stored particles/image flags (never
    frame-to-frame minimum-image differencing).
  * The colloid CENTRE-OF-MASS drift is removed before displacements are
    formed.
  * LATE WINDOW ONLY: the last quarter of the gelation run so far.  The early
    aggregation stage is diffusive and averaging over it masks arrest.
  * MULTIPLE TIME ORIGINS inside that window: for lag m the MSD averages over
    all (nwin - m) origins and all colloids.
  * The arrest number is the log-log slope of MSD against lag time over the
    LAST DECADE of lag available in that window.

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

The equilibrium (D0 = 0) baseline is treated differently on purpose: free
diffusion is stationary, so there is no early/late distinction and the whole
baseline trajectory is used as origin material, evaluated at the SAME lag
times (in absolute time units) as the gel window.  That gives the baseline the
best statistics available while keeping the comparison like-for-like.

D is reported two ways for both runs over the same decade:
  D_secant = MSD(t_max) / (6 t_max)      <- headline; exact for free diffusion
  D_fit    = slope of a straight line through MSD(t) / 6
The headline D(equilibrium)/D(gel) ratio uses D_secant.  On a sub-diffusive
gel neither is a real diffusion coefficient; the ratio is a slowdown factor,
which is what the catalogue's arrest test (b) asks for.

Criterion (c) -- potential energy and cluster count flat over the same window
-- is evaluated from the live CSV the gelation run writes, by least-squares
line through the window and the total drift across it as a fraction of the
window mean.
"""
import argparse
import csv
import json
import math
import os

import numpy as np
import gsd.hoomd

# criterion (c) thresholds: total drift across the window, as a fraction of
# the window mean, below which the quantity counts as flat.
PE_FLAT_TOL = 0.02
NCLUST_FLAT_TOL = 0.05
ARREST_SLOPE = 0.35


# ---------------------------------------------------------------------------
# trajectory reading
# ---------------------------------------------------------------------------
def frame_index(files):
    """(file, frame_in_file, step) for every frame, sorted, duplicates dropped."""
    idx, seen = [], set()
    for fn in files:
        with gsd.hoomd.open(fn, mode='r') as t:
            for i in range(len(t)):
                s = int(t[i].configuration.step)
                if s in seen:
                    continue
                seen.add(s)
                idx.append((fn, i, s))
    idx.sort(key=lambda x: x[2])
    return idx


def read_frames(entries):
    """Unwrapped positions for the listed frames -> (nf, npart, 3), steps, L."""
    pos, steps, L = [], [], None
    by_file = {}
    for k, (fn, i, s) in enumerate(entries):
        by_file.setdefault(fn, []).append((k, i, s))
    out = [None] * len(entries)
    for fn, items in by_file.items():
        with gsd.hoomd.open(fn, mode='r') as t:
            box = np.asarray(t[0].configuration.box[:3], dtype=np.float64)
            if L is None:
                L = box
            for k, i, s in items:
                f = t[i]
                p = np.asarray(f.particles.position, dtype=np.float64)
                im = f.particles.image
                if im is None:
                    raise SystemExit(
                        f'{fn} frame {i} has no particles/image -- the MSD cannot '
                        'be unwrapped.  The GSD writer must have been given '
                        "dynamic=['property','momentum','attribute'].")
                p = p + np.asarray(im, dtype=np.float64) * box
                out[k] = p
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
    # value at the top of the decade, taken from the measured point closest to it
    i_hi = int(np.argmin(np.abs(lag_t - t_hi)))
    return dict(loglog_slope=slope, n_points=int(sel.sum()),
                decade=[float(t_lo), float(t_hi)],
                D_secant=float(msd[i_hi] / (6.0 * lag_t[i_hi])),
                D_fit=float(lin / 6.0),
                msd_at_t_hi=float(msd[i_hi]))


# ---------------------------------------------------------------------------
# criterion (c) from the live CSV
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
            out.append(float(r[key]))
        except (TypeError, ValueError, KeyError):
            out.append(float('nan'))
    return np.array(out)


def flatness(steps, y, tol):
    """Total drift of a least-squares line across the window, as a fraction of
    the window mean."""
    ok = np.isfinite(y)
    if ok.sum() < 3:
        return dict(mean=float('nan'), std=float('nan'),
                    drift_fraction=float('nan'), flat=False, tol=tol)
    s, yy = steps[ok].astype(float), y[ok]
    sl = float(np.polyfit(s, yy, 1)[0])
    span = float(s[-1] - s[0])
    mean = float(yy.mean())
    drift = sl * span / (abs(mean) if abs(mean) > 1e-12 else 1.0)
    return dict(mean=mean, std=float(yy.std()), slope_per_step=sl,
                drift_fraction=float(drift), flat=bool(abs(drift) <= tol),
                tol=tol)


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gel', nargs='+', required=True)
    ap.add_argument('--eq', nargs='+', required=True)
    ap.add_argument('--live-csv', nargs='*', default=[])
    ap.add_argument('--upto', type=int, default=0,
                    help='treat the gelation run as if it had stopped at this '
                         'step (0 = use everything present)')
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
    span = step_last - step_first
    win_start = step_first + 0.75 * span            # last quarter
    widx = [e for e in gidx if e[2] >= win_start]
    if len(widx) < 12:
        raise SystemExit(f'late window has only {len(widx)} frames -- too few')

    unw, wsteps, L = read_frames(widx)
    npart = unw.shape[1]
    # centre-of-mass drift of the colloids, removed before displacements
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

    # ---------------- equilibrium baseline, same lag times ----------------
    eidx = frame_index(a.eq)
    epos, esteps, eL = read_frames(eidx)
    e_frame_dt = float(np.median(np.diff(esteps))) * a.dt
    epos = epos - epos.mean(axis=1, keepdims=True)
    # the same lag TIMES, expressed in this trajectory's frames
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
    if len(lsteps):
        m = (lsteps >= win_start) & (lsteps <= step_last)
        ws, wr = lsteps[m], [lrows[i] for i in np.nonzero(m)[0]]
        pe = _num(wr, 'potential_energy')
        nc = _num(wr, 'n_clusters')
        lccf = _num(wr, 'largest_cluster_fraction')
        Z = _num(wr, 'mean_coordination')
        nd = _num(wr, 'n_perc_dirs')
        px = _num(wr, 'perc_x'); py = _num(wr, 'perc_y'); pz = _num(wr, 'perc_z')
        struct = {
            'n_window_rows': int(len(ws)),
            'largest_cluster_fraction_final': float(lccf[-1]),
            'largest_cluster_fraction_window_mean': float(np.nanmean(lccf)),
            'n_clusters_final': int(nc[-1]),
            'n_clusters_window_mean': float(np.nanmean(nc)),
            'mean_coordination_final': float(Z[-1]),
            'mean_coordination_window_mean': float(np.nanmean(Z)),
            'percolates_xyz_final': [bool(px[-1]), bool(py[-1]), bool(pz[-1])],
            'n_perc_dirs_final': int(nd[-1]),
            'n_perc_dirs_window_min': int(np.nanmin(nd)),
            'frac_window_frames_3d': float(np.mean(nd >= 3)),
            'potential_energy_final': float(pe[-1]),
            'potential_energy_flatness': flatness(ws, pe, PE_FLAT_TOL),
            'n_clusters_flatness': flatness(ws, nc, NCLUST_FLAT_TOL),
            'largest_cluster_fraction_flatness': flatness(ws, lccf, PE_FLAT_TOL),
        }

    crit_a = bool(np.isfinite(gel_fit['loglog_slope'])
                  and gel_fit['loglog_slope'] <= ARREST_SLOPE)
    crit_c = bool(struct
                  and struct['potential_energy_flatness']['flat']
                  and struct['n_clusters_flatness']['flat'])

    row = {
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
        'n_origins_at_lag_max': int(norig[-1]),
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
    table = [t for t in table if t['gelation_steps'] != row['gelation_steps']]
    table.append(row)
    table.sort(key=lambda t: t['gelation_steps'])

    # criterion (b): (a) satisfied in two SUCCESSIVE extensions
    for k, t in enumerate(table):
        prev = table[k - 1] if k > 0 else None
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
    print(f'=== arrest measurement, gelation steps {row["gelation_steps"]:,} ===')
    print(f'  late window            : steps {row["window_steps"][0]:,} - '
          f'{row["window_steps"][1]:,}  ({nwin} frames, last quarter)')
    print(f'  lag range in window    : {frame_dt:g} - {t_hi:g} time units '
          f'(1 - {lag_max} frames), {row["n_origins_at_lag_max"]} origins at lag_max')
    print(f'  fitted decade          : {gel_fit["decade"][0]:g} - {gel_fit["decade"][1]:g} '
          f'({gel_fit["n_points"]} points)')
    print(f'  COM drift over window  : {com_disp:.4f} R')
    print(f'  LATE-WINDOW SLOPE      : {gel_fit["loglog_slope"]:.4f}   '
          f'(without COM removal {gel_fit_raw["loglog_slope"]:.4f})')
    print(f'  plateau MSD at lag_max : {row["plateau_msd_R2"]:.4f} R^2')
    print(f'  D_gel  (secant / fit)  : {gel_fit["D_secant"]:.6g} / {gel_fit["D_fit"]:.6g}')
    print(f'  D_eq   (secant / fit)  : {eq_fit["D_secant"]:.6g} / {eq_fit["D_fit"]:.6g}'
          f'   [eq slope {eq_fit["loglog_slope"]:.3f}]')
    print(f'  D_eq / D_gel           : {D_ratio:.2f}' if D_ratio else '  D_eq / D_gel : n/a')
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
              f'(flat if |x|<={PE_FLAT_TOL})  -> {struct["potential_energy_flatness"]["flat"]}')
        print(f'  n_clusters drift       : '
              f'{struct["n_clusters_flatness"]["drift_fraction"]:+.4f} '
              f'(flat if |x|<={NCLUST_FLAT_TOL}) -> {struct["n_clusters_flatness"]["flat"]}')
    cur = [t for t in table if t['gelation_steps'] == row['gelation_steps']][0]
    print(f'  (a) slope <= {ARREST_SLOPE}       : {cur["criterion_a_slope_le_0.35"]}')
    print(f'  (b) two successive     : {cur["criterion_b_two_successive"]}')
    print(f'  (c) PE + nclust flat   : {cur["criterion_c_pe_and_nclusters_flat"]}')
    print(f'  ==> ARRESTED           : {cur["ARRESTED"]}')

    print('\n=== extension table so far ===')
    hdr = (f'{"gel steps":>12s} {"slope":>7s} {"plateau MSD/R^2":>16s} '
           f'{"D_eq/D_gel":>11s} {"lcc frac":>9s} {"nclust":>7s} {"Z":>6s} {"perc":>6s} {"arr":>4s}')
    print(hdr)
    print('-' * len(hdr))
    for t in table:
        s = t.get('structure') or {}
        pxyz = s.get('percolates_xyz_final', [False, False, False])
        ptxt = ''.join('xyz'[i] if pxyz[i] else '-' for i in range(3))
        print(f'{t["gelation_steps"]:>12,d} {t["late_window_slope"]:>7.3f} '
              f'{t["plateau_msd_R2"]:>16.4f} '
              f'{(t["D_ratio_eq_over_gel"] or float("nan")):>11.1f} '
              f'{s.get("largest_cluster_fraction_final", float("nan")):>9.3f} '
              f'{s.get("n_clusters_final", -1):>7d} '
              f'{s.get("mean_coordination_final", float("nan")):>6.2f} '
              f'{ptxt:>6s} {"YES" if t["ARRESTED"] else "no":>4s}')
    print(f'\nwrote {a.table}')


if __name__ == '__main__':
    main()
