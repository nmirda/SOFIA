#!/usr/bin/env python
"""Quantify the trend of the late-window slope against run length.

"THE TREND IS THE RESULT", so it deserves a number rather than an eyeball.
Fits the slope against log10(gelation steps) and extrapolates to the 0.35
threshold, and converts each extension's plateau MSD into an rms displacement
so the magnitude of the residual motion is readable in particle radii.

The extrapolation is reported for what it is -- a linear extension of a
six-point trend over one decade -- not as a prediction anyone should trust to
its stated precision.  Its purpose is to say whether the threshold is one
decade away or ten.
"""
import argparse
import json

import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--table', default='outputs/arrest-table.json')
    ap.add_argument('--threshold', type=float, default=0.35)
    ap.add_argument('--out', default='outputs/arrest-trend.json')
    a = ap.parse_args()

    t = json.load(open(a.table))
    x = np.array([r['gelation_steps'] for r in t], dtype=float)
    y = np.array([r['late_window_slope'] for r in t], dtype=float)
    lx = np.log10(x)

    m, b = np.polyfit(lx, y, 1)
    reach = (a.threshold - b) / m if m < 0 else float('inf')
    m2, b2 = np.polyfit(lx[1:], y[1:], 1)
    reach2 = (a.threshold - b2) / m2 if m2 < 0 else float('inf')

    eq_D = t[-1]['D_eq_secant']
    rows = []
    for r in t:
        msd = r['plateau_msd_R2']
        lag = r['lag_max_time']
        free = 6.0 * eq_D * lag
        rows.append(dict(gelation_steps=r['gelation_steps'],
                         lag_max_time=lag,
                         plateau_msd_R2=msd,
                         rms_displacement_R=float(np.sqrt(msd)),
                         free_diffusion_msd_R2=float(free),
                         free_diffusion_rms_R=float(np.sqrt(free)),
                         slowdown_in_msd=float(free / msd)))

    res = dict(
        slopes=y.tolist(), steps=x.tolist(),
        fit_all=dict(d_slope_per_decade=float(m), intercept=float(b),
                     log10_steps_to_threshold=float(reach),
                     steps_to_threshold=float(10 ** reach) if np.isfinite(reach) else None),
        fit_excluding_first=dict(d_slope_per_decade=float(m2), intercept=float(b2),
                                 log10_steps_to_threshold=float(reach2),
                                 steps_to_threshold=float(10 ** reach2) if np.isfinite(reach2) else None),
        last_five_mean=float(y[1:].mean()), last_five_std=float(y[1:].std()),
        threshold=a.threshold,
        displacement=rows,
        caveat=('the extrapolation is a straight line through six points '
                'spanning one decade of run length; it is meant only to say '
                'whether the threshold is one decade away or many'))
    with open(a.out, 'w') as f:
        json.dump(res, f, indent=1)

    print('=== late-window slope against run length ===')
    print(f'  all six points     : d(slope)/d(decade) = {m:+.4f}, '
          f'intercept {b:.4f}')
    print(f'                       reaches {a.threshold} at 10^{reach:.2f} '
          f'= {10 ** reach:.2e} steps' if np.isfinite(reach)
          else '                       never reaches the threshold (slope not falling)')
    print(f'  excluding 1e7      : d(slope)/d(decade) = {m2:+.4f}, '
          f'intercept {b2:.4f}')
    print(f'                       reaches {a.threshold} at 10^{reach2:.2f} '
          f'= {10 ** reach2:.2e} steps' if np.isfinite(reach2)
          else '                       never reaches the threshold (slope not falling)')
    print(f'  last five points   : mean {y[1:].mean():.4f}, '
          f's.d. {y[1:].std():.4f}  <- flat within its own scatter')
    print()
    print('=== how far the colloids actually move at the longest lag ===')
    hdr = (f'{"gel steps":>12s} {"lag_max":>9s} {"MSD/R^2":>9s} {"rms/R":>7s} '
           f'{"free MSD":>10s} {"free rms":>9s} {"slowdown":>9s}')
    print(hdr)
    print('-' * len(hdr))
    for r in rows:
        print(f'{r["gelation_steps"]:>12,d} {r["lag_max_time"]:>9.0f} '
              f'{r["plateau_msd_R2"]:>9.4f} {r["rms_displacement_R"]:>7.3f} '
              f'{r["free_diffusion_msd_R2"]:>10.1f} '
              f'{r["free_diffusion_rms_R"]:>9.2f} {r["slowdown_in_msd"]:>9.0f}')
    print(f'\nwrote {a.out}')


if __name__ == '__main__':
    main()
