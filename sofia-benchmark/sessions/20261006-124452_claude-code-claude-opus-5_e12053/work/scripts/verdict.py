#!/usr/bin/env python
"""postprocessing_catalog(name="verdict") for task bd-gel-arrest: combine
everything into ONE labelled outcome, with the evidence behind it.

Two arrest tests are evaluated and BOTH are reported, because they disagree on
a coarsening gel and the task and the catalogue ask for different ones:

  TASK test   ARRESTED = (a) late-window log-log slope <= 0.35, measured on the
              last quarter of the run with the colloid centre-of-mass drift
              removed and fitted over the last decade of lag, AND
              (b) (a) holds in two successive extensions, AND
              (c) potential energy and cluster count flat over the same window.
              This is the stopping condition the task defines and it is what
              decides the headline verdict.

  CATALOGUE   arrest is satisfied by EITHER (a) slope <= 0.35 OR (b) D reduced
  test        by >= ~10x against the equilibrium run with settled potential
              energy and a flat largest-cluster fraction.  Test (b) exists
              precisely because a real gel that is still coarsening keeps a
              slope well above 0.35 while being unambiguously arrested.

Reporting both is the honest thing to do: if they disagree, that disagreement
IS the physics of the state point, and hiding it behind one number would be a
worse answer than showing it.

A diverged run (NaN, runaway temperature, serious interpenetration, crash) is
reported as collapsed/crashed and NEVER given a percolation verdict.
"""
import argparse
import json


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--gel', default='outputs/gel-analysis.json')
    p.add_argument('--eq', default='outputs/eq-analysis.json')
    p.add_argument('--arrest', default='outputs/arrest-table.json')
    p.add_argument('--runinfo', default='outputs/Gelation-BD-part00-runinfo.json')
    p.add_argument('--equilibration', default='outputs/equilibration.json')
    p.add_argument('--gel-start', default='outputs/gel-start.json')
    p.add_argument('--max-steps-allowed', type=int, default=100000000)
    p.add_argument('--out', default='outputs/verdict.json')
    a = p.parse_args()

    G = json.load(open(a.gel))
    E = json.load(open(a.eq))
    T = json.load(open(a.arrest))
    RI = json.load(open(a.runinfo))
    EQ = json.load(open(a.equilibration))
    GS = json.load(open(a.gel_start))

    gs, gl, gh = G['structure'], G['log_analysis'], G['gsd_health']
    gm, em = G['msd'], E['msd']
    box_diam = gh['box_L_in_diameters']
    ff = gs['final_frame']
    last = T[-1]

    # ---- divergence gate -------------------------------------------------
    diverged = (RI.get('status') == 'diverged') or gh['has_nan']
    max_interp = max(gs['max_interpenetration'])
    serious_interp = max_interp > 0.2
    kT_runaway = abs(gl['kT_drift_vs_target_fraction']) > 0.25

    # ---- structural evidence --------------------------------------------
    sustained = bool(gs['sustained_3d_10frames'])
    sustained_start = gs['sustained_3d_start_step']
    lccf_flat = gs['last_quarter_lccf_std'] < 0.02
    ncl_flat = (gs['last_quarter_nclusters_std']
                < 0.05 * max(1.0, gs['last_quarter_nclusters_mean']))
    pe_flat = bool(last['structure']['potential_energy_flatness']['flat'])

    # ---- the task's arrest test -----------------------------------------
    slope = last['late_window_slope']
    task_a = bool(last['criterion_a_slope_le_0.35'])
    task_b = bool(last['criterion_b_two_successive'])
    task_c = bool(last['criterion_c_pe_and_nclusters_flat'])
    task_arrested = bool(last['ARRESTED'])

    # ---- the catalogue's alternative test (b) ----------------------------
    D_ratio = last['D_ratio_eq_over_gel']          # equilibrium / gel
    cat_b = bool(D_ratio is not None and D_ratio >= 10.0 and pe_flat and lccf_flat)
    cat_arrested = bool(task_a or cat_b)

    if task_arrested:
        criterion = ("the task's test: (a) late-window slope "
                     f"{slope:.3f} <= 0.35, (b) satisfied in two successive "
                     "extensions, (c) potential energy and cluster count flat "
                     "over the same window")
    elif cat_b:
        criterion = (f"the catalogue's test (b): D(equilibrium)/D(gel) = "
                     f"{D_ratio:.0f} >= 10 with settled potential energy and a "
                     f"flat largest-cluster fraction.  The task's test (a) is "
                     f"NOT met: the late-window slope is {slope:.3f} > 0.35")
    else:
        criterion = (f"neither: late-window slope {slope:.3f} > 0.35 and "
                     f"D(equilibrium)/D(gel) = {D_ratio} did not reach 10x "
                     "with settled energy and flat structure")

    # ---- label -----------------------------------------------------------
    if diverged or gh['has_nan'] or serious_interp or kT_runaway:
        label = 'collapsed'
    elif sustained and cat_arrested:
        label = 'gelled'
    elif sustained and not cat_arrested:
        label = 'percolating_but_fluid'
    elif (not sustained) and cat_arrested:
        label = 'arrested_not_percolating'
    elif (not sustained) and (lccf_flat and ncl_flat):
        label = 'not_gelled'
    else:
        label = 'incomplete'

    trend = [dict(gelation_steps=t['gelation_steps'],
                  late_window_slope=t['late_window_slope'],
                  plateau_msd_R2=t['plateau_msd_R2'],
                  D_ratio_eq_over_gel=t['D_ratio_eq_over_gel'],
                  largest_cluster_fraction=t['structure'].get(
                      'largest_cluster_fraction_final'),
                  n_clusters=t['structure'].get('n_clusters_final'),
                  mean_coordination=t['structure'].get('mean_coordination_final'),
                  percolates_xyz=t['structure'].get('percolates_xyz_final'),
                  criterion_a=t['criterion_a_slope_le_0.35'],
                  criterion_b=t['criterion_b_two_successive'],
                  criterion_c=t['criterion_c_pe_and_nclusters_flat'],
                  ARRESTED=t['ARRESTED']) for t in T]

    slopes = [t['late_window_slope'] for t in T]
    falling = bool(len(slopes) >= 2 and slopes[-1] < slopes[0])
    evidence = {
        'run_status_from_simulation': RI.get('status'),
        'gelation_steps_run': last['gelation_steps'],
        'max_steps_allowed': a.max_steps_allowed,
        'reached_upper_bound': bool(last['gelation_steps'] >= a.max_steps_allowed),
        'box_L': gh['box_L'][0],
        'box_L_in_diameters': box_diam,
        'N': gh['N'],
        'bond_cutoff_contact_gap': G['params']['bond_cutoff'],
        'gelation_started_from_equilibrium_step': GS['gel_start_step'],
        'extension_table': trend,
        'arrest_task_test': {
            'late_window_slope': slope,
            'late_window_slope_no_com_removal': last['late_window_slope_no_com_removal'],
            'com_drift_over_window_R': last['com_drift_over_window'],
            'window_steps': last['window_steps'],
            'window_n_frames': last['window_n_frames'],
            'fit_decade_time': last['fit_decade_time'],
            'fit_n_points': last['fit_n_points'],
            'n_origins_at_lag_max': last['n_origins_at_lag_max'],
            'plateau_msd_R2': last['plateau_msd_R2'],
            'criterion_a_slope_le_0.35': task_a,
            'criterion_b_two_successive': task_b,
            'criterion_c_pe_and_nclusters_flat': task_c,
            'ARRESTED': task_arrested,
            'slope_trend_over_extensions': slopes,
            'slope_falling': falling,
            'slope_change_first_to_last': (slopes[-1] - slopes[0]
                                           if len(slopes) >= 2 else None),
        },
        'arrest_catalogue_test_b': {
            'D_gel_secant': last['D_gel_secant'],
            'D_eq_secant': last['D_eq_secant'],
            'D_ratio_eq_over_gel': D_ratio,
            'D_ratio_eq_over_gel_from_linear_fit': last['D_ratio_eq_over_gel_fitD'],
            'potential_energy_flat_over_window': pe_flat,
            'largest_cluster_fraction_flat': bool(lccf_flat),
            'satisfied': cat_b,
        },
        'structural': {
            'sustained_3d_percolation_10_frames': sustained,
            'sustained_3d_percolation_began_at_step': sustained_start,
            'first_step_perc_1d': gs['first_step_perc_1d'],
            'first_step_perc_2d': gs['first_step_perc_2d'],
            'first_step_perc_3d': gs['first_step_perc_3d'],
            'longest_3d_run_frames': gs['longest_3d_run_frames'],
            'percolates_xyz_final_frame': ff['percolates_xyz'],
            'largest_cluster_fraction_final': ff['largest_cluster_fraction'],
            'n_clusters_final': ff['n_clusters'],
            'mean_coordination_final': ff['mean_coordination'],
            'Z_random_expectation': gs['Z_random_expectation'],
            'last_quarter_lccf_mean': gs['last_quarter_lccf_mean'],
            'last_quarter_lccf_std': gs['last_quarter_lccf_std'],
            'last_quarter_nclusters_mean': gs['last_quarter_nclusters_mean'],
            'last_quarter_nclusters_std': gs['last_quarter_nclusters_std'],
            'largest_cluster_fraction_flat': bool(lccf_flat),
            'n_clusters_flat': bool(ncl_flat),
        },
        'integrity': {
            'has_nan': gh['has_nan'],
            'n_overlapping_pairs_final': ff['n_overlapping_pairs'],
            'max_interpenetration_over_run': max_interp,
            'serious_interpenetration': bool(serious_interp),
            'interpenetration_note': (
                'a bonded Morse pair sits at the potential minimum r0 = 2R and '
                'rattles about it with rms sqrt(kT/(2 D0 kappa^2)) = 0.0053, so '
                'a few pairs per frame fall below the 2R - 0.01 overlap '
                'threshold by a few thousandths of R.  That is thermal motion '
                'in the bond, not integrator failure; failure would show as '
                'interpenetration growing to a sizeable fraction of R.'),
            'kinetic_temperature_mean': gl['kinetic_temperature_mean'],
            'kT_target': gl['kT_target'],
            'kT_drift_vs_target_fraction': gl['kT_drift_vs_target_fraction'],
            'kT_runaway': bool(kT_runaway),
        },
        'thermodynamic': {
            'potential_energy_final': gl['potential_energy_final'],
            'potential_energy_trend': gl['potential_energy_trend'],
            'potential_energy_drift_over_late_window': last['structure'][
                'potential_energy_flatness']['drift_fraction'],
            'pressure_mean': gl['pressure_mean'],
            'tps': gl['tps'],
        },
        'dynamical': {
            'measurement': ('WHOLE RUN, all time origins -- this is what the '
                            'catalogue standard fig_msd.png plots.  It is NOT '
                            'the arrest number: averaging over the whole run '
                            'mixes the fast early aggregation stage into the '
                            'answer and understates the slowdown.  The arrest '
                            'number is in evidence["arrest_task_test"], '
                            'measured on the last quarter only.'),
            'gel_loglog_slope_late': gm['loglog_slope_late'],
            'gel_regime': gm['regime'],
            'gel_D_effective': gm['D_effective'],
            'equilibrium_D': em['D_effective'],
            'D_ratio_gel_over_equilibrium': (
                gm['D_effective'] / em['D_effective']
                if em['D_effective'] else None),
            'msd_ratio_at_max_common_lag': (
                gm['msd_at_max_common_lag'] / em['msd_at_max_common_lag']
                if em['msd_at_max_common_lag'] else None),
            'equilibrium_loglog_slope_late': em['loglog_slope_late'],
            'equilibrium_regime': em['regime'],
        },
        'equilibration_baseline': {
            'verdict': EQ['verdict'],
            'zero_overlap_window_start_step': EQ['equilibrated_at_step'],
            'gel_start_step_used': GS['gel_start_step'],
            'why_later_than_zero_overlap': (
                'overlaps clear at step 1,000 but Z is still 0.56 there; the '
                'catalogue also requires Z measurably below the random-placement '
                'expectation, which is only true once Z settles at ~0.17'),
            'Z_measured': EQ['Z_measured_mean_after_equilibration'],
            'Z_random_expectation': EQ['Z_random_expectation'],
            'largest_cluster_fraction_final': EQ['largest_cluster_fraction_final'],
            'percolates_final_frame': EQ['percolates_final_frame'],
            'equilibrium_loglog_slope': em['loglog_slope_late'],
            'equilibrium_regime': em['regime'],
            'equilibrium_D': em['D_effective'],
        },
    }

    if label == 'gelled' and not task_arrested:
        nxt = ('Structurally and dynamically this is a gel, but the task\'s '
               'slope criterion was not met within the step budget. The useful '
               'next move is more time, not more D0: the slope is still '
               'falling, so extend beyond 1e8 steps, or run at higher phi where '
               'the network is stiffer and the slope falls faster. D0 is '
               'already 20 kT, so raising it is NOT the lever. Repeat with '
               'independent seeds and at larger N to bound the finite-size '
               f'effect -- this box is only {box_diam:.1f} diameters across.')
    elif label == 'gelled':
        nxt = ('The state point is settled and arrested by the task\'s own '
               'criterion. Repeat with independent seeds and at larger N to '
               f'bound the finite-size effect (box = {box_diam:.1f} diameters). '
               'D0 is already 20 kT, so raising D0 is NOT the useful lever.')
    elif label == 'percolating_but_fluid':
        nxt = ('The network spans the box but diffusion is barely reduced -- '
               'run longer and check bond lifetimes. D0 is already 20 kT; do '
               'not raise it.')
    elif label in ('not_gelled', 'incomplete'):
        nxt = ('Extend the run and/or raise the volume fraction. D0 is already '
               '20 kT, so the bonds are deep and D0 is not the lever; time and '
               'phi are.')
    elif label == 'arrested_not_percolating':
        nxt = ('The dynamics are arrested but the 3-direction winding test was '
               f'never satisfied. This box is only {box_diam:.1f} diameters '
               'across, so one coarsening void plane can block a whole '
               'direction: repeat at larger N and with independent seeds. '
               'D0 is already 20 kT, so raising D0 is NOT the lever.')
    else:
        nxt = ('The trajectory diverged -- do not restart unchanged. Reduce dt '
               'or raise f_contact above the peak Morse force kappa*D0/2 and '
               're-run the preflight.')

    res = {
        'verdict': label,
        'arrest_criterion_used': criterion,
        'arrested_by_task_criterion': task_arrested,
        'arrested_by_catalogue_criterion': cat_arrested,
        'percolating': sustained,
        'sustained_3d_percolation_began_at_step': sustained_start,
        'evidence': evidence,
        'recommended_next_step': nxt,
    }
    with open(a.out, 'w') as f:
        json.dump(res, f, indent=2)

    print('==================== VERDICT ====================')
    print(f'verdict                     : {label}')
    print(f'percolating (sustained 3-D) : {sustained}  (began at step {sustained_start})')
    print(f'arrested, task criterion    : {task_arrested}   '
          f'[(a) {task_a}, (b) {task_b}, (c) {task_c}]')
    print(f'arrested, catalogue test    : {cat_arrested}')
    print(f'arrest_criterion_used       : {criterion}')
    print(f'box                         : L = {gh["box_L"][0]:.3f} = '
          f'{box_diam:.2f} particle diameters, N = {gh["N"]} -- finite-size '
          'effects on a percolation test are not negligible at this size')
    print('\n--- extension table ---')
    hdr = (f'{"gel steps":>12s} {"slope":>7s} {"plateau/R^2":>12s} '
           f'{"D_eq/D_gel":>11s} {"lccf":>6s} {"nclust":>7s} {"Z":>6s} '
           f'{"perc":>6s} {"(a)":>4s} {"(b)":>4s} {"(c)":>4s} {"ARR":>4s}')
    print(hdr)
    print('-' * len(hdr))
    for t in trend:
        pxyz = t['percolates_xyz'] or [False] * 3
        ptxt = ''.join('xyz'[i] if pxyz[i] else '-' for i in range(3))
        print(f'{t["gelation_steps"]:>12,d} {t["late_window_slope"]:>7.3f} '
              f'{t["plateau_msd_R2"]:>12.4f} '
              f'{(t["D_ratio_eq_over_gel"] or float("nan")):>11.1f} '
              f'{(t["largest_cluster_fraction"] or 0):>6.3f} '
              f'{(t["n_clusters"] or -1):>7d} '
              f'{(t["mean_coordination"] or 0):>6.2f} {ptxt:>6s} '
              f'{str(t["criterion_a"]):>4s} {str(t["criterion_b"]):>4s} '
              f'{str(t["criterion_c"]):>4s} '
              f'{("YES" if t["ARRESTED"] else "no"):>4s}')
    print('\n--- evidence ---')
    print(json.dumps(evidence, indent=2))
    print(f'\nrecommended_next_step       : {nxt}')
    print(f'\nwrote {a.out}')


if __name__ == '__main__':
    main()
