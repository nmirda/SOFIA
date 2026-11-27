#!/usr/bin/env python
"""How much of the arrest answer is the protocol, and how much is the physics?

The task fixes most of the MSD protocol but leaves two choices to the
implementer, and a negative result deserves to be shown to be robust against
both of them rather than to depend on them:

  1. how long the longest lag inside the late window may be.  arrest_msd.py
     uses window/4, so that even the longest lag still averages over ~3/4 of
     the window's frames as time origins.  window/2 and window/8 are equally
     defensible readings of "multiple time origins".
  2. how big the late window is.  The task says the last quarter; a last
     eighth or a last half would also be "late".

This sweeps both and reports the log-log slope over the last decade of lag in
every case.  If the slope stays far above 0.35 throughout, the negative result
is a property of the state point, not of where the window edges were put.

It also reports the slope WITHOUT centre-of-mass removal, and the slope over
the last HALF-decade and last TWO decades of lag, for the same reason.
"""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arrest_msd import (frame_index, read_frames, msd_at_lags,  # noqa: E402
                        log_lags, fit_decade)


def measure(unw, frame_dt, lag_frac, nwin, per_decade, n_decades=1.0):
    lag_max = max(3, int((nwin - 1) * lag_frac))
    lags = log_lags(lag_max, per_decade)
    msd, norig = msd_at_lags(unw, lags)
    lag_t = lags * frame_dt
    t_hi = float(lag_t[-1])
    t_lo = t_hi / (10.0 ** n_decades)
    sel = (lag_t >= t_lo * (1 - 1e-9)) & (lag_t <= t_hi * (1 + 1e-9)) & (msd > 0)
    if sel.sum() < 3:
        return None
    slope = float(np.polyfit(np.log(lag_t[sel]), np.log(msd[sel]), 1)[0])
    return dict(lag_fraction_of_window=lag_frac, lag_max_frames=int(lag_max),
                lag_max_time=t_hi, n_decades_fitted=n_decades,
                fit_range_time=[float(t_lo), t_hi], n_points=int(sel.sum()),
                n_origins_at_lag_max=int(norig[-1]),
                loglog_slope=slope,
                msd_at_lag_max=float(msd[-1]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gel', nargs='+', required=True)
    ap.add_argument('--dt', type=float, default=1e-3)
    ap.add_argument('--per-decade', type=int, default=24)
    ap.add_argument('--out', default='outputs/arrest-sensitivity.json')
    a = ap.parse_args()

    gidx = frame_index(a.gel)
    step_first, step_last = gidx[0][2], gidx[-1][2]
    span = step_last - step_first

    res = {'gel_first_step': int(step_first), 'gel_last_step': int(step_last),
           'windows': []}

    for wfrac, wname in ((0.50, 'last half'), (0.25, 'last quarter (the task)'),
                         (0.125, 'last eighth')):
        widx = [e for e in gidx if e[2] >= step_first + (1 - wfrac) * span]
        if len(widx) < 24:
            continue
        unw, wsteps, L = read_frames(widx)
        frame_dt = float(np.median(np.diff(wsteps))) * a.dt
        nwin = unw.shape[0]
        com = unw.mean(axis=1, keepdims=True)
        unw_c = unw - com

        entry = {'window_fraction': wfrac, 'window_name': wname,
                 'window_steps': [int(wsteps[0]), int(wsteps[-1])],
                 'window_n_frames': int(nwin), 'variants': []}
        for lf in (0.5, 0.25, 0.125):
            m = measure(unw_c, frame_dt, lf, nwin, a.per_decade)
            if m:
                m['com_drift_removed'] = True
                m['n_decades_fitted'] = 1.0
                entry['variants'].append(m)
        # the task's window/lag choice, but without COM removal, and over
        # half a decade and two decades of lag
        if wfrac == 0.25:
            m = measure(unw, frame_dt, 0.25, nwin, a.per_decade)
            if m:
                m['com_drift_removed'] = False
                entry['variants'].append(m)
            for nd in (0.5, 2.0):
                m = measure(unw_c, frame_dt, 0.25, nwin, a.per_decade, nd)
                if m:
                    m['com_drift_removed'] = True
                    entry['variants'].append(m)
        res['windows'].append(entry)

    slopes = [v['loglog_slope'] for w in res['windows'] for v in w['variants']]
    res['slope_min'] = float(min(slopes))
    res['slope_max'] = float(max(slopes))
    res['any_variant_below_0.35'] = bool(min(slopes) <= 0.35)
    res['conclusion'] = (
        'the late-window slope stays above the 0.35 arrest threshold under '
        'every window and lag-range choice tried, so the negative result is a '
        'property of the state point and not of the protocol choices'
        if min(slopes) > 0.35 else
        'at least one window/lag choice falls to or below 0.35, so the '
        'answer DOES depend on the protocol choices and must be reported that way')

    with open(a.out, 'w') as f:
        json.dump(res, f, indent=1)

    print('=== sensitivity of the late-window slope to the protocol choices ===')
    hdr = (f'{"window":>26s} {"lag_max":>18s} {"decades":>8s} {"COM":>5s} '
           f'{"origins":>8s} {"slope":>7s}')
    print(hdr)
    print('-' * len(hdr))
    for w in res['windows']:
        for v in w['variants']:
            lf = f'{v["lag_fraction_of_window"]:.3f} of window'
            print(f'{w["window_name"]:>26s} '
                  f'{lf:>18s} '
                  f'{v["n_decades_fitted"]:>8.1f} '
                  f'{("yes" if v["com_drift_removed"] else "NO"):>5s} '
                  f'{v["n_origins_at_lag_max"]:>8d} '
                  f'{v["loglog_slope"]:>7.3f}')
    print(f'\nslope range over all variants: {res["slope_min"]:.3f} to '
          f'{res["slope_max"]:.3f}')
    print(f'any variant <= 0.35: {res["any_variant_below_0.35"]}')
    print(f'\n{res["conclusion"]}')
    print(f'\nwrote {a.out}')


if __name__ == '__main__':
    main()
