#!/usr/bin/env python
"""
postprocessing_catalog('msd') -- is the system diffusing or arrested?

Reports msd_curve, loglog_slope_late, regime, D_or_null,
D_ratio_vs_equilibrium, plot_file.

Conventions applied:
  * positions are unwrapped with the STORED IMAGE FLAGS (anlib.load_traj).
  * the MSD is averaged over ALL time origins, not just frame 0.
  * regime from the late-time log-log slope: >=0.85 diffusive, <=0.35 arrested,
    otherwise sub-diffusive.
  * a fitted diffusion coefficient is reported ONLY when the run is diffusive.
    Fitting a straight line through a plateau returns a meaningless number.
  * D is ALSO reported as a ratio against the equilibrium (D0=0) run. Because
    the two runs have different lengths, the ratio is taken from an APPARENT
    diffusivity D_app = MSD(t_ref)/(6 t_ref) evaluated at the same reference
    lag t_ref for both runs -- the largest lag the two trajectories share.
    That keeps the comparison honest: a coarsening gel can fit a late slope
    near 0.9 while its actual mobility has fallen by more than a decade.

The equilibration trajectory starts from a random overlapping configuration,
so its first --eq-skip-steps timesteps (the overlap-resolution transient) are
excluded from the baseline; the gel run needs no such trim because it starts
from the equilibrated state.

Usage:
  an_msd.py --gel Gelation-BD.gsd --eq Equilibrium-BD.gsd --dt 1e-3 \
      --eq-skip-steps 200000 --out outputs/msd.json
"""

import argparse

import numpy as np

import anlib


def one_run(path, dt, label, start_step=None, n_points=60):
    tr = anlib.load_traj(path, stride=1, start_step=start_step)
    unw, steps = tr['unw'], tr['steps']
    if len(steps) < 3:
        raise SystemExit(f'{label}: only {len(steps)} usable frames')
    period = int(np.median(np.diff(steps)))
    lags = anlib.log_lags(len(steps), n_points=n_points)
    msd = anlib.msd_all_origins(unw, lags)
    lag_steps = lags * period
    lag_time = lag_steps * dt
    slope, n_fit = anlib.loglog_slope(lag_time, msd)
    print(f'[{label}] {len(steps)} frames, steps {steps[0]}..{steps[-1]}, '
          f'period {period}, {len(lags)} lags')
    print(f'[{label}] late log-log slope = {slope:.3f} '
          f'({anlib.classify_regime(slope)}) from {n_fit} points')
    return dict(label=label, file=path, n_frames=int(len(steps)),
                first_step=int(steps[0]), last_step=int(steps[-1]),
                write_period=period, dt=dt,
                lag_steps=lag_steps.tolist(),
                lag_time=lag_time.tolist(),
                msd=msd.tolist(),
                loglog_slope_late=float(slope),
                n_points_in_slope_fit=int(n_fit),
                regime=anlib.classify_regime(slope))


def fitted_D(lag_time, msd, frac=0.1):
    """D from MSD = 6 D t over the last decade of lag (diffusive runs only)."""
    t = np.asarray(lag_time, float)
    y = np.asarray(msd, float)
    sel = t >= frac * t.max()
    # constrained through the origin is wrong for a plateau+drift mix; use a
    # plain linear fit and take the slope
    slope = float(np.polyfit(t[sel], y[sel], 1)[0])
    return slope / 6.0


def apparent_D(lag_time, msd, t_ref):
    """D_app = MSD(t_ref) / (6 t_ref), interpolated in log-log space."""
    t = np.asarray(lag_time, float)
    y = np.asarray(msd, float)
    m = float(np.interp(np.log10(t_ref), np.log10(t), np.log10(y)))
    m = 10.0 ** m
    return m / (6.0 * t_ref), m


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--gel', required=True)
    ap.add_argument('--eq', required=True)
    ap.add_argument('--dt', type=float, default=1e-3)
    ap.add_argument('--kT', type=float, default=0.1)
    ap.add_argument('--R', type=float, default=1.0)
    ap.add_argument('--eta0', type=float, default=1.0)
    ap.add_argument('--eq-skip-steps', type=int, default=200_000,
                    help='drop this much of the start of the equilibration '
                         '(overlap-resolution transient)')
    ap.add_argument('--out', default='outputs/msd.json')
    args = ap.parse_args()

    gel = one_run(args.gel, args.dt, 'gel')
    eq = one_run(args.eq, args.dt, 'equilibrium',
                 start_step=args.eq_skip_steps)

    # theoretical free-particle diffusivity, as a reference point
    gamma = 6.0 * np.pi * args.eta0 * args.R
    D_free = args.kT / gamma

    # common reference lag = largest lag the two runs share
    t_ref = float(min(max(gel['lag_time']), max(eq['lag_time'])))
    D_app_gel, msd_gel_ref = apparent_D(gel['lag_time'], gel['msd'], t_ref)
    D_app_eq, msd_eq_ref = apparent_D(eq['lag_time'], eq['msd'], t_ref)
    ratio = D_app_gel / D_app_eq

    for run in (gel, eq):
        if run['regime'] == 'diffusive':
            run['D_or_null'] = fitted_D(run['lag_time'], run['msd'])
        else:
            run['D_or_null'] = None
            run['D_note'] = ('no D reported: the run is '
                             f'{run["regime"]}, so a linear fit would be '
                             'meaningless')

    out = dict(
        analysis='msd',
        conventions=dict(unwrapped_with_image_flags=True,
                         all_time_origins=True,
                         eq_skip_steps=args.eq_skip_steps,
                         slope_window='last decade of lag time'),
        D_free_theory_kT_over_6pi_eta_R=float(D_free),
        gel=gel, equilibrium=eq,
        comparison=dict(
            t_ref_used=t_ref,
            msd_at_t_ref_gel=float(msd_gel_ref),
            msd_at_t_ref_equilibrium=float(msd_eq_ref),
            D_apparent_gel=float(D_app_gel),
            D_apparent_equilibrium=float(D_app_eq),
            D_ratio_vs_equilibrium=float(ratio),
            reduction_factor=float(1.0 / ratio) if ratio > 0 else None,
            note=('D_apparent = MSD(t_ref)/(6 t_ref) at the largest lag the '
                  'two runs share; this is the ratio the verdict test (b) '
                  'uses.'),
        ),
        plot_file='figures/fig_msd.png',
    )

    anlib.dump(out, args.out)
    print(f'\nD_free (theory)          = {D_free:.6g}')
    print(f'D_apparent equilibrium   = {D_app_eq:.6g} '
          f'(at t_ref = {t_ref:g})')
    print(f'D_apparent gel           = {D_app_gel:.6g}')
    print(f'D_ratio gel/equilibrium  = {ratio:.4g}  '
          f'(reduction {1.0 / ratio:.1f}x)')


if __name__ == '__main__':
    main()
