#!/usr/bin/env python
"""Load the eleven battery JSONs and print the cohort comparison table.

The eleven are each other's control, so the useful object is not any single
file's numbers but the column: which quantities agree across the set and which
single out one file. Everything printed here is read straight from the
per-file JSONs -- no new measurement, no interpretation.
"""
import json

import numpy as np

FILES = [str(n) for n in range(1, 12)]


def load():
    return {n: json.load(open(f'outputs/file-{n}.json')) for n in FILES}


def main():
    D = load()

    print('=' * 132)
    print('1. FILE INTEGRITY')
    print('=' * 132)
    h = (f"{'file':>4} {'frames':>7} {'first':>8} {'last':>9} {'period':>7} "
         f"{'unif':>5} {'N':>6} {'A':>6} {'B':>4} {'dia A':>6} {'dia B':>6} "
         f"{'box':>6} {'NaN':>5} {'pos/frame':>10} {'verdict':>32}")
    print(h)
    for n in FILES:
        g = D[n]['gsd_health']
        print(f"{n:>4} {g['n_frames']:>7} {g['first_step']:>8} {g['last_step']:>9} "
              f"{g['write_period']:>7} {str(g['write_period_uniform']):>5} "
              f"{g['N']:>6} {g['type_counts']['A']:>6} {g['type_counts']['B']:>4} "
              f"{g['diameter_by_type']['A'][0]:>6.2f} {g['diameter_by_type']['B'][0]:>6.2f} "
              f"{g['box_Lxyz'][0]:>6.1f} {str(g['has_nan_or_inf']):>5} "
              f"{str(g['chunk_presence']['particles/position']['n_frames_present']) + '/' + str(g['n_frames']):>10} "
              f"{g['verdict']:>32}")

    print()
    print('=' * 132)
    print('2. THERMODYNAMICS   (target kT = 0.1; frame 0 is byte-identical in all eleven)')
    print('=' * 132)
    h = (f"{'file':>4} {'kT mean':>8} {'kT last':>8} {'drift%':>7} "
         f"{'T_A':>7} {'T_B':>7} {'T_B/T_A':>8} {'kurt A':>7} {'kurt B':>7} "
         f"{'PE_0':>11} {'PE_last':>11} {'P mean':>8} {'P_0':>8} {'tps':>6}")
    print(h)
    for n in FILES:
        t = D[n]['thermo']
        pt = t['per_type_kinetic_temperature']
        print(f"{n:>4} {t['kinetic_temperature']['mean']:>8.4f} "
              f"{t['kinetic_temperature']['last']:>8.4f} "
              f"{100 * t['kT_drift_vs_target']:>7.1f} "
              f"{pt['A']['mean']:>7.4f} {pt['B']['mean']:>7.4f} "
              f"{t['equipartition_ratio_B_over_A']:>8.3f} "
              f"{t['velocity_kurtosis_by_type']['A']:>7.2f} "
              f"{t['velocity_kurtosis_by_type']['B']:>7.2f} "
              f"{t['potential_energy']['first']:>11.4g} "
              f"{t['potential_energy']['last']:>11.4g} "
              f"{t['pressure']['mean']:>8.3f} "
              f"{t['frame0_fingerprint']['pressure']:>8.3f} "
              f"{t['tps']['mean']:>6.0f}")

    print()
    print('=' * 132)
    print('3. COLLOID STRUCTURE   (R=1, bond cutoff 2.1, overlap < 1.99, winding percolation)')
    print('=' * 132)
    h = (f"{'file':>4} {'Z_0':>6} {'Z_fin':>7} {'Z_lateQ':>8} {'ncl_fin':>8} "
         f"{'LCC_fin':>8} {'perc':>6} {'3D_sust_step':>13} {'ovl_fin':>8} "
         f"{'ovl_tot':>8} {'maxinterp':>10} {'minsep':>8} {'Rg_fin':>7}")
    print(h)
    for n in FILES:
        s = D[n]['structure']
        f = s['final']
        Z = s['series']['mean_coordination']
        print(f"{n:>4} {Z[0]:>6.2f} {f['mean_coordination']:>7.2f} "
              f"{s['late_quarter_means']['mean_coordination']:>8.2f} "
              f"{f['n_clusters']:>8} {f['largest_cluster_fraction']:>8.3f} "
              f"{''.join('xyz'[i] if f['percolates_xyz'][i] else '-' for i in range(3)):>6} "
              f"{str(s['sustained_3d_percolation_start_step']):>13} "
              f"{f['n_overlapping_pairs']:>8} {s['overlap_total_pairs_all_frames']:>8} "
              f"{s['max_interpenetration_any_frame']:>10.4f} "
              f"{s['min_pair_separation_any_frame']:>8.4f} "
              f"{f['largest_cluster_Rg']:>7.3f}")

    print()
    print('=' * 132)
    print('4. DYNAMICS   (colloid MSD, image-unwrapped, COM removed, late window)')
    print('=' * 132)
    h = (f"{'file':>4} {'window':>13} {'slope':>8} {'regime':>14} "
         f"{'plateau R^2':>12} {'rms/R':>7} {'slope_noCOM':>11} "
         f"{'whole-run':>10} {'solv slope':>10} {'COM drift/R':>12}")
    print(h)
    for n in FILES:
        d = D[n]['dynamics']
        if not d.get('msd_available'):
            print(f"{n:>4} {'UNAVAILABLE':>13}  {d['reason'][:96]}")
            continue
        w = d['msd_windows'][d['primary_window']]
        print(f"{n:>4} {d['primary_window']:>13} {w['loglog_slope_late']:>8.3f} "
              f"{w['regime']:>14} {w['plateau_msd_in_R2']:>12.4g} "
              f"{w['rms_displacement_in_R_at_longest_lag']:>7.3f} "
              f"{w['loglog_slope_no_com_removal']:>11.3f} "
              f"{d['msd_windows']['whole_run']['loglog_slope_late']:>10.3f} "
              f"{d['solvent_late_window_msd']['loglog_slope_late']:>10.3f} "
              f"{d['com_drift']['total_displacement_in_R']:>12.3f}")

    print()
    print('=' * 132)
    print('5. FINAL-FRAME g(r), S(q), PORES, SOLVENT')
    print('=' * 132)
    h = (f"{'file':>4} {'gcc peak r':>10} {'gcc peak':>9} {'gcc(far)':>9} "
         f"{'n<2R':>6} {'minsep cc':>10} {'gcs peak':>9} {'gss(0.05)':>10} "
         f"{'gss minsep':>11} {'S peak q':>9} {'S peak':>8} {'S(qmin)':>8} "
         f"{'pore mean':>10} {'dens fluc':>10}")
    print(h)
    for n in FILES:
        ff = D[n]['final_frame']
        a = ff['gofr_colloid_colloid']
        b = ff['gofr_colloid_solvent']
        c = ff['gofr_solvent_solvent']
        s = ff['structure_factor_colloid']
        p = ff['pore_size_colloid']
        df = ff['density_fluctuation_colloid']['probe_R3.0']['normalised_fluctuation']
        print(f"{n:>4} {a['first_peak_r']:>10.2f} {a['first_peak_height']:>9.2f} "
              f"{a['g_at_large_r']:>9.3f} {a['n_pairs_below_2R']:>6} "
              f"{a['min_separation']:>10.4f} {b['first_peak_height']:>9.3f} "
              f"{c['g_at_r_0.05']:>10.3f} {c['min_separation']:>11.4f} "
              f"{str(round(s['S_peak_q'], 3)):>9} {s['S_peak_value']:>8.2f} "
              f"{s['S_at_qmin']:>8.2f} {str(round(p['mean_delta'], 3)):>10} "
              f"{df:>10.2f}")

    print()
    print('=' * 132)
    print('6. SOLVENT HEALTH OVER TIME   (fixed 700-bead subsample; Rg_uniform = 6.50)')
    print('=' * 132)
    h = (f"{'file':>4} {'minsep_0':>9} {'minsep_last':>12} {'f<0.3 first':>12} "
         f"{'f<0.3 last':>11} {'Rg first':>9} {'Rg last':>9} {'collapsed':>10}")
    print(h)
    for n in FILES:
        s = D[n]['solvent_health']
        print(f"{n:>4} {s['min_separation_first']:>9.4f} "
              f"{s['min_separation_last']:>12.4f} {s['frac_below_0.3_first']:>12.5f} "
              f"{s['frac_below_0.3_last']:>11.5f} {s['rg_first']:>9.3f} "
              f"{s['rg_last']:>9.3f} {str(s['collapsed']):>10}")

    print()
    print('=' * 132)
    print('7. WHICH QUANTITIES AGREE ACROSS THE COHORT')
    print('=' * 132)
    checks = [
        ('n_frames', [D[n]['gsd_health']['n_frames'] for n in FILES]),
        ('first_step', [D[n]['gsd_health']['first_step'] for n in FILES]),
        ('last_step', [D[n]['gsd_health']['last_step'] for n in FILES]),
        ('write_period', [D[n]['gsd_health']['write_period'] for n in FILES]),
        ('N', [D[n]['gsd_health']['N'] for n in FILES]),
        ('n_colloids', [D[n]['structure']['n_colloids'] for n in FILES]),
        ('box_L', [D[n]['gsd_health']['box_Lxyz'][0] for n in FILES]),
        ('colloid_diameter', [D[n]['gsd_health']['diameter_by_type']['B'][0] for n in FILES]),
        ('solvent_diameter', [D[n]['gsd_health']['diameter_by_type']['A'][0] for n in FILES]),
        ('colloid_mass', [D[n]['gsd_health']['mass_by_type']['B'][0] for n in FILES]),
        ('frame0_PE', [round(D[n]['thermo']['frame0_fingerprint']['potential_energy'], 2)
                       for n in FILES]),
        ('frame0_pressure', [round(D[n]['thermo']['frame0_fingerprint']['pressure'], 4)
                             for n in FILES]),
        ('frame0_kT', [round(D[n]['thermo']['frame0_fingerprint']['kinetic_temperature'], 6)
                       for n in FILES]),
    ]
    for name, vals in checks:
        u = sorted(set(vals), key=lambda x: (x is None, x))
        agree = len(u) == 1
        odd = ''
        if not agree:
            from collections import Counter
            c = Counter(vals)
            modal = c.most_common(1)[0][0]
            odd = ('  modal=' + str(modal) + '  differs: ' +
                   ', '.join(f'{FILES[i]}={vals[i]}' for i in range(11)
                             if vals[i] != modal))
        print(f"  {name:<20} {'AGREE' if agree else 'DIFFER':>7}  "
              f"{len(u)} distinct value(s){odd}")


if __name__ == '__main__':
    main()
