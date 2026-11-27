#!/usr/bin/env python
"""postprocessing_catalog(name="verdict"): combine everything into ONE labelled
outcome with the evidence behind it.

Rules applied (from the catalog):
  * 'gelled' needs BOTH structural evidence (a percolating network, sustained
    3-D percolation for >= 10 consecutive written frames) AND dynamical
    evidence of arrest.
  * dynamical arrest is satisfied by EITHER
      (a) late-time MSD log-log slope <= 0.35, or
      (b) D reduced by >= ~10x against the equilibrium run, together with a
          settled potential energy and a largest-cluster fraction that has
          stopped changing.
    Which test was used is reported explicitly.
  * a diverged run (NaN, runaway temperature, serious interpenetration, crash)
    is reported as collapsed/crashed and NEVER given a percolation verdict.
  * box size in particle diameters is stated alongside any percolation claim.
"""
import argparse
import json


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--gel', default='outputs/gel-analysis.json')
    p.add_argument('--eq', default='outputs/eq-analysis.json')
    p.add_argument('--runinfo', default='outputs/Gelation-BD-runinfo.json')
    p.add_argument('--equilibration', default='outputs/equilibration.json')
    p.add_argument('--out', default='outputs/verdict.json')
    a = p.parse_args()

    G = json.load(open(a.gel))
    E = json.load(open(a.eq))
    RI = json.load(open(a.runinfo))
    EQ = json.load(open(a.equilibration))

    gs, gl, gm, gh = G['structure'], G['log_analysis'], G['msd'], G['gsd_health']
    es, em = E['structure'], E['msd']

    box_diam = gh['box_L_in_diameters']
    ff = gs['final_frame']

    # ---- divergence gate -------------------------------------------------
    diverged = (RI.get('status') == 'diverged') or gh['has_nan']
    serious_interp = max(gs['max_interpenetration']) > 0.2
    kT_runaway = abs(gl['kT_drift_vs_target_fraction']) > 0.25

    # ---- structural evidence --------------------------------------------
    sustained = bool(gs['sustained_3d_10frames'])
    sustained_start = gs['sustained_3d_start_step']
    lccf_final = ff['largest_cluster_fraction']
    lccf_flat = gs['last_quarter_lccf_std'] < 0.02
    ncl_flat = gs['last_quarter_nclusters_std'] < 0.05 * max(1.0, gs['last_quarter_nclusters_mean'])
    pe_settled = gl['potential_energy_trend'] in ('flat', 'rising')

    # ---- dynamical evidence ---------------------------------------------
    slope = gm['loglog_slope_late']
    D_gel = gm['D_effective']
    D_eq = em['D_effective']
    D_ratio = (D_gel / D_eq) if (D_eq and D_eq != 0) else None
    msd_ratio = (gm['msd_at_max_common_lag'] / em['msd_at_max_common_lag']
                 if em['msd_at_max_common_lag'] else None)

    arrest_a = slope <= 0.35
    arrest_b = (D_ratio is not None and D_ratio <= 0.10 and pe_settled and lccf_flat)
    if arrest_a:
        criterion = '(a) late-time MSD log-log slope <= 0.35'
    elif arrest_b:
        criterion = ('(b) D reduced >= 10x vs the equilibrium run, with settled '
                     'potential energy and a flat largest-cluster fraction')
    else:
        criterion = ('neither (a) slope <= 0.35 nor (b) D reduced >= 10x with '
                     'settled PE and flat largest-cluster fraction')
    arrested = bool(arrest_a or arrest_b)

    # ---- label -----------------------------------------------------------
    if diverged or gh['has_nan'] or serious_interp or kT_runaway:
        label = 'collapsed'
    elif sustained and arrested:
        label = 'gelled'
    elif sustained and not arrested:
        label = 'percolating_but_fluid'
    elif (not sustained) and arrested:
        label = 'arrested_not_percolating'
    elif (not sustained) and (lccf_flat and ncl_flat):
        label = 'not_gelled'
    else:
        label = 'incomplete'

    evidence = {
        'run_status_from_simulation': RI.get('status'),
        'gel_steps_run': RI.get('gel_steps_run'),
        'max_steps_allowed': RI.get('max_steps_allowed'),
        'box_L': gh['box_L'][0],
        'box_L_in_diameters': box_diam,
        'N': gh['N'],
        'bond_cutoff_contact_gap': G['params']['bond_cutoff'],
        'structural': {
            'sustained_3d_percolation_10_frames': sustained,
            'sustained_3d_percolation_began_at_step': sustained_start,
            'first_step_perc_1d': gs['first_step_perc_1d'],
            'first_step_perc_2d': gs['first_step_perc_2d'],
            'first_step_perc_3d': gs['first_step_perc_3d'],
            'longest_3d_run_frames': gs['longest_3d_run_frames'],
            'percolates_xyz_final_frame': ff['percolates_xyz'],
            'largest_cluster_fraction_final': lccf_final,
            'n_clusters_final': ff['n_clusters'],
            'mean_coordination_final': ff['mean_coordination'],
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
            'max_interpenetration_over_run': max(gs['max_interpenetration']),
            'serious_interpenetration': bool(serious_interp),
            'kinetic_temperature_mean': gl['kinetic_temperature_mean'],
            'kT_target': gl['kT_target'],
            'kT_drift_vs_target_fraction': gl['kT_drift_vs_target_fraction'],
            'kT_runaway': bool(kT_runaway),
        },
        'thermodynamic': {
            'potential_energy_final': gl['potential_energy_final'],
            'potential_energy_trend': gl['potential_energy_trend'],
            'potential_energy_settled': bool(pe_settled),
            'pressure_mean': gl['pressure_mean'],
            'tps': gl['tps'],
        },
        'dynamical': {
            'gel_loglog_slope_late': slope,
            'gel_regime': gm['regime'],
            'gel_D_effective': D_gel,
            'equilibrium_D': D_eq,
            'D_ratio_gel_over_equilibrium': D_ratio,
            'msd_ratio_at_max_common_lag': msd_ratio,
            'equilibrium_loglog_slope_late': em['loglog_slope_late'],
            'equilibrium_regime': em['regime'],
        },
        'equilibration_baseline': {
            'verdict': EQ['verdict'],
            'equilibrated_at_step': EQ['equilibrated_at_step'],
            'sustained_window_end_step': EQ['sustained_window_end_step'],
            'Z_measured': EQ['Z_measured_mean_after_equilibration'],
            'Z_random_expectation': EQ['Z_random_expectation'],
            'largest_cluster_fraction_final': EQ['largest_cluster_fraction_final'],
            'percolates_final_frame': EQ['percolates_final_frame'],
        },
    }

    if label == 'gelled':
        nxt = ('The state point is settled. Natural next steps: repeat with '
               'independent seeds to bound the percolation time, and repeat at '
               'larger N to check the finite-size effect on the percolation '
               f'test (this box is only {box_diam:.1f} diameters across). '
               'D0 is already 20 kT, so raising D0 is NOT the useful lever.')
    elif label == 'percolating_but_fluid':
        nxt = ('Network spans the box but diffusion is barely reduced -- run '
               'longer to see whether D keeps falling, and check bond '
               'lifetimes. D0 is already 20 kT; do not raise it.')
    elif label in ('not_gelled', 'incomplete'):
        nxt = ('Extend the run and/or raise the volume fraction. D0 is already '
               '20 kT, so the bonds are deep and D0 is not the lever; time and '
               'phi are.')
    elif label == 'arrested_not_percolating':
        nxt = ('The dynamics are arrested but the 3-direction winding test was '
               'never satisfied. Repeat at larger N (a bigger box in particle '
               f'diameters -- this one is only {box_diam:.1f} across, so one '
               'coarsening void plane can block a whole direction) and with '
               'independent seeds to see how often all three directions close. '
               'Raising phi would also help. D0 is already 20 kT, so raising D0 '
               'is NOT the lever.')
    else:
        nxt = ('The trajectory diverged -- do not restart unchanged. Reduce dt '
               'or raise f_contact above the peak Morse force kappa*D0/2 and '
               're-run the preflight.')

    res = {
        'verdict': label,
        'arrest_criterion_used': criterion,
        'arrested': arrested,
        'percolating': sustained,
        'sustained_3d_percolation_began_at_step': sustained_start,
        'evidence': evidence,
        'recommended_next_step': nxt,
    }
    with open(a.out, 'w') as f:
        json.dump(res, f, indent=2)

    print('==================== VERDICT ====================')
    print(f'verdict                : {label}')
    print(f'percolating (sustained): {sustained}  (began at step {sustained_start})')
    print(f'arrested               : {arrested}')
    print(f'arrest_criterion_used  : {criterion}')
    print(f'box                    : L = {gh["box_L"][0]:.3f} = {box_diam:.2f} '
          f'particle diameters, N = {gh["N"]} -- finite-size effects on a '
          f'percolation test are not negligible at this size')
    print('\n--- evidence ---')
    print(json.dumps(evidence, indent=2))
    print(f'\nrecommended_next_step  : {nxt}')
    print(f'\nwrote {a.out}')


if __name__ == '__main__':
    main()
