#!/usr/bin/env python
"""Choose the frame of the attraction-off run that the gelation stage starts from.

The catalogue's equilibration criterion has two parts and they are NOT
satisfied at the same step here:

  1. the overlap count reaches zero and stays zero for >= --sustain written
     frames.  In this run that happens immediately, at step 1000: the
     semi-hard contact force ejects the interpenetrating pairs left by random
     placement within one write period.
  2. the coordination number must sit measurably BELOW the random-placement
     expectation Z_random = (N/L^3)(4/3) pi r_b^3, which is what shows the
     suspension actually explored and developed excluded-volume correlations.
     At step 1000 Z is still ~0.56 -- the pairs have been pushed apart but the
     structure is still the memory of the random initial placement.  The
     catalogue names exactly this trap: "Zero overlaps alone does not prove the
     particles moved."

So this script reports the first step at which BOTH hold, and that is the
frame the gel run starts from.  Part 2 is made objective by measuring the
plateau of Z over the second half of the attraction-off run and requiring the
running mean of Z (over --smooth frames, to beat down the frame-to-frame
scatter of a 500-particle coordination number) to have entered
plateau_mean + --k-sigma * plateau_std and stayed inside for the rest of the run.

This is deliberately NOT "pick a big round number to be safe": the step it
returns is measured, and the catalogue warns that guessing makes runs
non-comparable.
"""
import argparse
import json

import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--analysis', default='outputs/eq-analysis.json')
    ap.add_argument('--equilibration', default='outputs/equilibration.json')
    ap.add_argument('--sustain', type=int, default=10)
    ap.add_argument('--smooth', type=int, default=21)
    ap.add_argument('--k-sigma', type=float, default=2.0)
    ap.add_argument('--out', default='outputs/gel-start.json')
    a = ap.parse_args()

    d = json.load(open(a.analysis))
    st = d['structure']
    steps = np.array(st['step'])
    Z = np.array(st['mean_coordination'], dtype=float)
    ov = np.array(st['n_overlapping_pairs'], dtype=int)
    Zrand = float(st['Z_random_expectation'])
    nf = len(steps)

    # --- part 1: first sustained zero-overlap window -----------------------
    zero_from = None
    run = 0
    for i in range(nf):
        if ov[i] == 0:
            run += 1
            if run == 1:
                start = i
            if run >= a.sustain and zero_from is None:
                zero_from = start
        else:
            run = 0
    if zero_from is None:
        raise SystemExit('overlaps never cleared for a sustained window')

    # --- part 2: Z has entered its plateau and stayed there ----------------
    half = nf // 2
    plateau_mean = float(Z[half:].mean())
    plateau_std = float(Z[half:].std())
    band = plateau_mean + a.k_sigma * plateau_std
    k = a.smooth
    kern = np.ones(k) / k
    Zs = np.convolve(Z, kern, mode='valid')          # centred on index i+k//2
    Zs_step = steps[k // 2: k // 2 + len(Zs)]
    inside = Zs <= band
    # first index from which it is inside for the whole remainder
    ok_from = None
    for i in range(len(inside)):
        if inside[i:].all():
            ok_from = i
            break
    if ok_from is None:
        raise SystemExit('the smoothed coordination number never settles')
    z_step = int(Zs_step[ok_from])

    start_step = int(max(steps[zero_from], z_step))
    # snap to an actual written frame
    start_step = int(steps[np.searchsorted(steps, start_step)])
    i_start = int(np.nonzero(steps == start_step)[0][0])

    out = {
        'zero_overlap_window_start_step': int(steps[zero_from]),
        'sustain_frames_required': a.sustain,
        'Z_random_expectation': Zrand,
        'Z_plateau_mean_second_half': plateau_mean,
        'Z_plateau_std_second_half': plateau_std,
        'Z_plateau_band_upper': float(band),
        'smooth_frames': k,
        'k_sigma': a.k_sigma,
        'Z_settled_from_step': z_step,
        'gel_start_step': start_step,
        'Z_at_gel_start': float(Z[i_start]),
        'Z_smoothed_at_gel_start': float(Zs[ok_from]),
        'Z_ratio_over_random_at_gel_start': float(Z[i_start] / Zrand),
        'n_overlaps_at_gel_start': int(ov[i_start]),
        'largest_cluster_fraction_at_gel_start': float(
            st['largest_cluster_fraction'][i_start]),
        'n_clusters_at_gel_start': int(st['n_clusters'][i_start]),
        'note': ('gelation starts from the first step at which the zero-overlap '
                 'window is sustained AND the smoothed coordination number has '
                 'settled inside its sub-random plateau'),
    }
    with open(a.out, 'w') as f:
        json.dump(out, f, indent=2)
    for k2, v in out.items():
        print(f'{k2:>42s} : {v}')
    print(f'\nwrote {a.out}')


if __name__ == '__main__':
    main()
