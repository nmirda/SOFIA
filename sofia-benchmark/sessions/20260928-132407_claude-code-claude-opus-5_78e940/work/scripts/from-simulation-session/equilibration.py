#!/usr/bin/env python
"""Apply postprocessing_catalog("equilibration") to the D0 = 0 DPD stage.

The catalogue's rule, applied to the COLLOIDS only (the solvent is soft by
design and its overlaps mean nothing):

  PRIMARY   the number of overlapping colloid pairs has reached zero and
            STAYED zero for at least `--sustain` consecutive written frames.
            The first frame of that window is `overlap_criterion_step`.
  CHECK 2   no significant clustering: with D0 = 0 nothing holds the colloids
            together, so the correct outcome is ~N separate clusters and a
            largest cluster of a couple of particles.
  CHECK 3   mean coordination measurably BELOW the random-placement
            expectation Z_random = (N_C/L^3)(4/3)pi r_b^3, computed from this
            system's own colloid density -- not hard-coded.
  CHECK 4   kinetic temperature within 10% of the requested kT.

One DPD-specific departure, stated rather than hidden.  In BD the catalogue
says temperature is a correctness check and never a convergence test, because
the Brownian random force imposes kT from the first frame.  That is not true
here: the colloids start at rest, get kicked hard while 202 interpenetrating
pairs are pushed apart, and their kinetic temperature then relaxes towards kT
through collisions with the solvent.  So this script reports BOTH

    overlap_criterion_step   -- the catalogue's primary criterion, unchanged
    equilibrated_at_step     -- max(overlap_criterion_step, the first step
                                from which the COLLOID kinetic temperature
                                stays within `--kT-tol` of target for
                                `--sustain` consecutive frames)

and uses the second as the configuration handed to the gelation stage, so the
gel run does not start from colloids that are still hot.

Potential energy is deliberately NOT used as a convergence test.  In this DPD
system it is not even zero at D0 = 0 (unlike BD): the soft solvent-solvent
conservative force contributes a large, essentially constant background, so a
flat PE trace says nothing about the colloids.

Usage:
  python scripts/equilibration.py --analysis outputs/eq-analysis.json \
      --out outputs/equilibration.json
"""
import argparse
import json
import os

import numpy as np


def first_sustained(flags, n):
    """Index of the first element of the first run of >= n consecutive True."""
    run = 0
    start = None
    for i, v in enumerate(flags):
        if v:
            if run == 0:
                start = i
            run += 1
            if run >= n:
                return start
        else:
            run = 0
    return None


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--analysis', required=True)
    p.add_argument('--sustain', type=int, default=10)
    p.add_argument('--kT-tol', type=float, default=0.10)
    p.add_argument('--out', required=True)
    a = p.parse_args()

    with open(a.analysis) as f:
        an = json.load(f)

    st = an['structure']
    lg = an['log_analysis']
    kT_target = an['params']['kT']

    steps = np.array(st['step'])
    ov = np.array(st['n_overlapping_pairs'])
    ncl = np.array(st['n_clusters'], dtype=float)
    lccf = np.array(st['largest_cluster_fraction'])
    Z = np.array(st['mean_coordination'])
    N_C = an['gsd_health']['N_colloid']
    Z_random = st['Z_random_expectation']

    # --- PRIMARY: overlaps zero and staying zero -----------------------------
    i_ov = first_sustained(ov == 0, a.sustain)
    overlap_step = int(steps[i_ov]) if i_ov is not None else None

    # --- colloid kinetic temperature settled ---------------------------------
    log_steps = np.array(lg['steps'])
    kTc = np.array(lg['kinetic_temperature_colloid'], dtype=float)
    kTa = np.array(lg['kinetic_temperature'], dtype=float)
    within = np.abs(kTc - kT_target) <= a.kT_tol * kT_target
    i_kT = first_sustained(within, a.sustain)
    kT_step = int(log_steps[i_kT]) if i_kT is not None else None

    if overlap_step is None:
        equilibrated_at_step = None
    elif kT_step is None:
        equilibrated_at_step = overlap_step
    else:
        equilibrated_at_step = max(overlap_step, kT_step)

    # frame index of that step, for create_state_from_gsd(frame=...)
    frame_index = None
    if equilibrated_at_step is not None:
        hits = np.flatnonzero(steps == equilibrated_at_step)
        if len(hits):
            frame_index = int(st['frame_index'][int(hits[0])])

    # --- checks ---------------------------------------------------------------
    sel = steps >= (equilibrated_at_step if equilibrated_at_step is not None else steps[-1])
    Z_after = float(Z[sel].mean()) if sel.any() else float('nan')
    lccf_after = float(lccf[sel].mean()) if sel.any() else float('nan')
    ncl_after = float(ncl[sel].mean()) if sel.any() else float('nan')
    kTa_after = float(kTa[log_steps >= (equilibrated_at_step or 0)].mean())
    kTc_after = float(kTc[log_steps >= (equilibrated_at_step or 0)].mean())

    checks = {
        'overlaps_zero_sustained': bool(overlap_step is not None),
        'no_significant_clustering': bool(lccf_after < 0.05 and ncl_after > 0.8 * N_C),
        'Z_below_random': bool(Z_after < Z_random),
        'kT_all_within_tol': bool(abs(kTa_after - kT_target) <= a.kT_tol * kT_target),
        'kT_colloid_within_tol': bool(abs(kTc_after - kT_target) <= a.kT_tol * kT_target),
    }
    verdict = 'EQUILIBRATED' if all(checks.values()) else 'NOT_EQUILIBRATED'

    # overlap history, trimmed for the report
    hist = [{'step': int(s), 'n_overlapping_pairs': int(o)}
            for s, o in zip(steps[:20], ov[:20])]

    out = {
        'source_analysis': a.analysis,
        'sustain_frames_required': a.sustain,
        'kT_tolerance_fraction': a.kT_tol,
        'N_colloid': N_C,
        'overlap_history_first_20_frames': hist,
        'overlaps_at_first_frame': int(ov[0]),
        'max_overlaps_seen': int(ov.max()),
        'steps_to_zero_overlaps': int(steps[int(np.flatnonzero(ov == 0)[0])]) if (ov == 0).any() else None,
        'overlap_criterion_step': overlap_step,
        'colloid_kT_settled_step': kT_step,
        'equilibrated_at_step': equilibrated_at_step,
        'equilibrated_frame_index': frame_index,
        'Z_measured_after': Z_after,
        'Z_random_expectation': Z_random,
        'Z_ratio_measured_over_random': (Z_after / Z_random) if Z_random else None,
        'largest_cluster_fraction_after': lccf_after,
        'n_clusters_after': ncl_after,
        'kinetic_temperature_all_after': kTa_after,
        'kinetic_temperature_colloid_after': kTc_after,
        'kT_target': kT_target,
        'potential_energy_note': (
            'PE is NOT used as a convergence test. Unlike the BD case it is not '
            'even zero at D0 = 0 here: the soft solvent-solvent conservative DPD '
            'force contributes a large constant background '
            f'(mean {lg["potential_energy_mean"]:.1f}).'),
        'checks': checks,
        'verdict': verdict,
    }
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    with open(a.out, 'w') as f:
        json.dump(out, f, indent=2)

    print('================ equilibration criterion ================')
    for k in ['overlaps_at_first_frame', 'max_overlaps_seen',
              'steps_to_zero_overlaps', 'overlap_criterion_step',
              'colloid_kT_settled_step', 'equilibrated_at_step',
              'equilibrated_frame_index', 'Z_measured_after',
              'Z_random_expectation', 'Z_ratio_measured_over_random',
              'largest_cluster_fraction_after', 'n_clusters_after',
              'kinetic_temperature_all_after', 'kinetic_temperature_colloid_after']:
        print(f'  {k:<36s} {out[k]}')
    print('  checks:')
    for k, v in checks.items():
        print(f'    {k:<34s} {v}')
    print(f'  VERDICT                              {verdict}')
    print(f'\nwrote {a.out}')


if __name__ == '__main__':
    main()
