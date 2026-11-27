#!/usr/bin/env python
"""postprocessing_catalog(name="equilibration"): decide when the attraction-off
stage actually equilibrated, instead of guessing a step count.

Stopping criterion (from the catalog, applied literally):
    the number of OVERLAPPING PAIRS has reached zero and stayed zero for at
    least `--sustain` consecutive written frames.  equilibrated_at_step is the
    step at which that window BEGINS.

Independent checks reported alongside it:
    * cluster statistics must show NO significant clustering (D0 = 0)
    * measured coordination number must sit measurably BELOW the
      random-placement expectation Z_random = (N/L^3)(4/3)pi r_b^3 computed
      from THIS system's own density
    * kinetic temperature within ~10% of the requested kT -- a correctness
      check only, never a convergence test
    * potential energy is only a consistency check on the overlap count; with
      D0 = 0 it is identically zero once overlaps clear and proves nothing

Consumes the JSON written by run_analysis.py for the equilibrium run.
"""
import argparse
import json

import numpy as np


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--analysis', default='outputs/eq-analysis.json')
    p.add_argument('--sustain', type=int, default=10)
    p.add_argument('--out', default='outputs/equilibration.json')
    a = p.parse_args()

    with open(a.analysis) as f:
        A = json.load(f)
    st = A['structure']
    lg = A['log_analysis']

    steps = np.array(st['step'])
    nov = np.array(st['n_overlapping_pairs'])
    lccf = np.array(st['largest_cluster_fraction'])
    ncl = np.array(st['n_clusters'])
    Z = np.array(st['mean_coordination'])
    Zrand = st['Z_random_expectation']
    N = A['gsd_health']['N']

    # first index starting a run of >= sustain consecutive zero-overlap frames
    eq_idx = None
    zero = nov == 0
    for k in range(len(zero) - a.sustain + 1):
        if zero[k:k + a.sustain].all():
            eq_idx = k
            break
    # also the very first zero-overlap frame, and whether it ever re-opened
    first_zero_idx = int(np.argmax(zero)) if zero.any() else None
    reopened = bool(zero.any() and (~zero[first_zero_idx:]).any())

    eq_step = int(steps[eq_idx]) if eq_idx is not None else None
    window_end_step = (int(steps[eq_idx + a.sustain - 1])
                       if eq_idx is not None else None)

    kTm = lg['kinetic_temperature_mean']
    kTt = lg['kT_target']
    kT_ok = abs(kTm - kTt) / kTt < 0.10

    # cluster check at / after the equilibrated window
    sel = slice(eq_idx if eq_idx is not None else 0, None)
    lcc_max_after = float(lccf[sel].max())
    ncl_mean_after = float(ncl[sel].mean())
    Z_after = float(Z[sel].mean())
    Z_final = float(Z[-1])
    no_clustering = bool(lcc_max_after < 0.05 and ncl_mean_after > 0.5 * N)
    Z_sub_random = bool(Z_after < 0.6 * Zrand)

    pe_final = lg['potential_energy_final']
    pe_consistent = bool(abs(pe_final) < 1e-9) == bool(nov[-1] == 0)

    verdict = 'EQUILIBRATED' if (eq_idx is not None and no_clustering
                                 and Z_sub_random and kT_ok) else 'NOT_EQUILIBRATED'

    res = {
        'overlap_history': {'step': steps.tolist(),
                            'n_overlapping_pairs': nov.tolist(),
                            'max_interpenetration': st['max_interpenetration']},
        'n_overlaps_first_frame': int(nov[0]),
        'max_interpenetration_first_frame': float(st['max_interpenetration'][0]),
        'steps_to_zero_overlaps': int(steps[first_zero_idx]) if first_zero_idx is not None else None,
        'overlaps_ever_reopened_after_first_zero': reopened,
        'sustain_frames_required': a.sustain,
        'equilibrated_at_step': eq_step,
        'sustained_window_end_step': window_end_step,
        'write_period': A['params']['period'],
        'Z_measured_mean_after_equilibration': Z_after,
        'Z_measured_final_frame': Z_final,
        'Z_random_expectation': Zrand,
        'Z_ratio_measured_over_random': (Z_after / Zrand) if Zrand else None,
        'Z_sub_random': Z_sub_random,
        'largest_cluster_fraction_max_after_equilibration': lcc_max_after,
        'largest_cluster_fraction_final': float(lccf[-1]),
        'n_clusters_mean_after_equilibration': ncl_mean_after,
        'n_clusters_final': int(ncl[-1]),
        'no_significant_clustering': no_clustering,
        'percolates_final_frame': st['final_frame']['percolates_xyz'],
        'kinetic_temperature_mean': kTm,
        'kT_target': kTt,
        'kT_within_10pct': bool(kT_ok),
        'potential_energy_final': pe_final,
        'potential_energy_consistent_with_overlaps': pe_consistent,
        'total_steps_run': A['gsd_health']['last_step'],
        'surplus_steps_beyond_criterion': (A['gsd_health']['last_step'] - window_end_step
                                           if window_end_step is not None else None),
        'verdict': verdict,
    }
    with open(a.out, 'w') as f:
        json.dump(res, f, indent=2)

    print('==== EQUILIBRATION (attraction OFF, D0 = 0) ====')
    for k in ['n_overlaps_first_frame', 'max_interpenetration_first_frame',
              'steps_to_zero_overlaps', 'overlaps_ever_reopened_after_first_zero',
              'sustain_frames_required', 'equilibrated_at_step',
              'sustained_window_end_step', 'write_period',
              'Z_measured_mean_after_equilibration', 'Z_measured_final_frame',
              'Z_random_expectation', 'Z_ratio_measured_over_random', 'Z_sub_random',
              'largest_cluster_fraction_max_after_equilibration',
              'largest_cluster_fraction_final',
              'n_clusters_mean_after_equilibration', 'n_clusters_final',
              'no_significant_clustering', 'percolates_final_frame',
              'kinetic_temperature_mean', 'kT_target', 'kT_within_10pct',
              'potential_energy_final', 'potential_energy_consistent_with_overlaps',
              'total_steps_run', 'surplus_steps_beyond_criterion', 'verdict']:
        print(f'  {k:<46s} {res[k]}')
    print(f'\nfirst 12 frames (step, n_overlapping_pairs):')
    for s, n in list(zip(steps, nov))[:12]:
        print(f'    {int(s):>9d}  {int(n):>5d}')
    print(f'\nwrote {a.out}')


if __name__ == '__main__':
    main()
