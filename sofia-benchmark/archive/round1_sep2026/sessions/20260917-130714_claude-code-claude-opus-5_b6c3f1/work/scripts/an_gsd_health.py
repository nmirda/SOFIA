#!/usr/bin/env python
"""
postprocessing_catalog('gsd_health') -- file integrity, run BEFORE any physics.

Reports n_frames, expected_frames, first_step, last_step, has_nan, verdict.

"COMPLETED plus a file on disk" is not evidence that anything was simulated,
so we compare the frames actually present against steps/period and scan every
frame's positions and image flags for NaN/inf.

Usage:
  an_gsd_health.py --gsd Gelation-BD.gsd --period 5000 --steps 6000000 \
      --label gel --out outputs/gsd_health_gel.json
"""

import argparse

import numpy as np
import gsd.hoomd

import anlib


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--gsd', required=True)
    ap.add_argument('--period', type=int, required=True)
    ap.add_argument('--steps', type=int, required=True,
                    help='number of steps the run was asked to do')
    ap.add_argument('--label', required=True)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()

    # write_at_start=True writes the initial state too, hence the +1
    expected = args.steps // args.period + 1

    n_nan = 0
    steps = []
    nan_frames = []
    with gsd.hoomd.open(args.gsd, mode='r') as f:
        n_frames = len(f)
        for k, fr in enumerate(f):
            steps.append(int(fr.configuration.step))
            p = np.asarray(fr.particles.position)
            bad = not np.all(np.isfinite(p))
            im = fr.particles.image
            if im is not None:
                bad = bad or not np.all(np.isfinite(np.asarray(im,
                                                               dtype=float)))
            if bad:
                n_nan += 1
                if len(nan_frames) < 10:
                    nan_frames.append(k)

    steps = np.asarray(steps)
    gaps = np.unique(np.diff(steps)) if len(steps) > 1 else np.array([])
    keys = anlib.log_keys(args.gsd)

    complete = n_frames >= expected
    has_nan = n_nan > 0
    if has_nan:
        verdict = 'BROKEN: non-finite positions'
    elif not complete:
        verdict = (f'INCOMPLETE: {n_frames} frames present, {expected} '
                   f'expected -- the run died early')
    else:
        verdict = 'ok'

    out = dict(analysis='gsd_health', label=args.label, file=args.gsd,
               n_frames=int(n_frames), expected_frames=int(expected),
               first_step=int(steps[0]) if len(steps) else None,
               last_step=int(steps[-1]) if len(steps) else None,
               write_period=args.period, requested_steps=args.steps,
               step_gaps_seen=gaps.tolist(),
               has_nan=bool(has_nan), n_frames_with_nan=int(n_nan),
               nan_frame_examples=nan_frames,
               logged_quantities=keys,
               verdict=verdict)

    anlib.dump(out, args.out)
    print(f'[{args.label}] frames {n_frames}/{expected}, steps '
          f'{out["first_step"]}..{out["last_step"]}, has_nan={has_nan} '
          f'-> {verdict}')


if __name__ == '__main__':
    main()
