#!/usr/bin/env python
"""
postprocessing_catalog('log_analysis') -- thermodynamic trace over time.

Reports kinetic_temperature_mean, kT_drift_vs_target, potential_energy_trend,
pressure_mean, tps, verdict -- and emits the FULL per-frame series, because
fig_thermo.png needs the whole trace and summary statistics cannot be plotted.

Conventions applied:
  * measured kinetic temperature should sit near the requested kT; sustained
    drift above ~25% means the thermostat is not controlling the run.
  * potential energy should fall and flatten during gelation. "Still falling at
    the last frame" means the structure had not finished evolving, so we
    quantify that: we compare the slope of PE over the last 25% of the run
    against the total drop over the whole run.

Usage:
  an_log.py --gsd Gelation-BD.gsd --kT 0.1 --label gel \
      --out outputs/log_gel.json
"""

import argparse

import numpy as np

import anlib


def trend(steps, y, tail_frac=0.25):
    """Characterise how a series is still moving at the end of the run."""
    if len(y) < 4:
        return dict(status='too few frames')
    n_tail = max(3, int(len(y) * tail_frac))
    st, yt = steps[-n_tail:].astype(float), y[-n_tail:]
    slope = float(np.polyfit(st, yt, 1)[0])            # per timestep
    total_drop = float(y[0] - y[-1])
    # how much would the tail slope move PE over another run of the same length?
    span = float(steps[-1] - steps[0])
    projected = -slope * span
    frac = (abs(projected) / abs(total_drop)) if total_drop != 0 else float('nan')
    if total_drop == 0:
        status = 'flat'
    elif frac < 0.02:
        status = 'settled (flat)'
    elif frac < 0.10:
        status = 'nearly settled, slight residual drift'
    else:
        status = 'STILL EVOLVING at the last frame'
    return dict(first=float(y[0]), last=float(y[-1]),
                min=float(np.min(y)), max=float(np.max(y)),
                total_change=float(y[-1] - y[0]),
                tail_slope_per_step=slope,
                tail_fraction_used=tail_frac,
                projected_further_change_over_same_span=projected,
                residual_drift_as_fraction_of_total_drop=frac,
                status=status)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--gsd', required=True)
    ap.add_argument('--kT', type=float, required=True, help='requested kT')
    ap.add_argument('--N', type=int, default=500)
    ap.add_argument('--label', required=True)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()

    series = {}
    for q in ['kinetic_temperature', 'potential_energy', 'kinetic_energy',
              'pressure', 'tps']:
        steps, vals = anlib.logged(args.gsd, q)
        if vals is None:
            print(f'WARNING: {q} was never logged in {args.gsd}')
            continue
        series[q] = (steps, vals)

    if 'kinetic_temperature' not in series:
        raise SystemExit('kinetic_temperature missing -- cannot judge the run')

    steps, kTm = series['kinetic_temperature']
    kT_mean = float(np.mean(kTm))
    kT_std = float(np.std(kTm))
    drift = (kT_mean - args.kT) / args.kT
    # sustained drift: compare the mean of each half, not single-frame noise
    half = len(kTm) // 2
    drift_late = float((np.mean(kTm[half:]) - args.kT) / args.kT)
    kT_ok = abs(drift) < 0.25 and abs(drift_late) < 0.25

    pe_steps, pe = series.get('potential_energy', (steps, None))
    pe_trend = trend(pe_steps, pe) if pe is not None else None
    # per-particle PE is the comparable number across runs
    pe_per_particle = (float(pe[-1]) / args.N) if pe is not None else None

    pr = series.get('pressure', (None, None))[1]
    tps = series.get('tps', (None, None))[1]

    problems = []
    if not kT_ok:
        problems.append(f'kinetic temperature off target by {drift:+.1%}')
    verdict = 'ok' if not problems else 'PROBLEM: ' + '; '.join(problems)

    out = dict(
        analysis='log_analysis', label=args.label, file=args.gsd,
        requested_kT=args.kT,
        kinetic_temperature_mean=kT_mean,
        kinetic_temperature_std=kT_std,
        kT_drift_vs_target=float(drift),
        kT_drift_vs_target_late_half=drift_late,
        kT_within_25pct=bool(kT_ok),
        potential_energy_trend=pe_trend,
        potential_energy_final_per_particle=pe_per_particle,
        pressure_mean=float(np.mean(pr)) if pr is not None else None,
        pressure_std=float(np.std(pr)) if pr is not None else None,
        tps=float(np.median(tps)) if tps is not None else None,
        n_frames=int(len(steps)),
        verdict=verdict,
        series={k: dict(steps=v[0].tolist(), values=v[1].tolist())
                for k, v in series.items()},
    )

    anlib.dump(out, args.out)
    print(f'[{args.label}] kT_meas = {kT_mean:.5f} +- {kT_std:.5f} '
          f'(target {args.kT}, drift {drift:+.2%})')
    if pe_trend:
        print(f'[{args.label}] PE/particle {pe[0] / args.N:.4f} -> '
              f'{pe[-1] / args.N:.4f} kT-units; {pe_trend["status"]}')
    print(f'[{args.label}] pressure_mean = {out["pressure_mean"]}, '
          f'tps = {out["tps"]}')
    print(f'[{args.label}] verdict: {verdict}')


if __name__ == '__main__':
    main()
