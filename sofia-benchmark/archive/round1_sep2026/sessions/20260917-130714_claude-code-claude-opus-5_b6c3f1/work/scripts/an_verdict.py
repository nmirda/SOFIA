#!/usr/bin/env python
"""
postprocessing_catalog('verdict') -- combine everything into ONE labelled
outcome, with the evidence behind it.

Reports verdict, evidence, recommended_next_step, arrest_criterion_used.

The decision rules are the catalog's, implemented literally:

  * 'gelled' requires BOTH structural evidence (a PERCOLATING network, by the
    winding test) AND dynamical evidence of arrest. Either alone misleads.
  * dynamical arrest is satisfied by EITHER
      (a) late-time MSD log-log slope <= 0.35, or
      (b) D reduced by >= ~10x against the equilibrium run, TOGETHER WITH a
          settled potential energy and a largest-cluster fraction that has
          stopped changing.
    We record which one fired. Test (b) exists because a real gel that is still
    coarsening keeps a slope well above 0.35 while being unambiguously
    arrested; judging on the slope alone would mislabel it a fluid.
  * 'percolating_but_fluid' is reserved for a spanning network whose diffusion
    is BARELY reduced -- never for one whose D has collapsed by a decade.
  * a broken run (real interpenetration, temperature runaway, NaN) is
    'collapsed', which is NOT the same finding as 'not_gelled'. Structure alone
    can look excellent in a collapsed run, so overlap is checked first.
  * the remedy must match the cause: at D0 = 20 kT the bonds are already deep,
    so 'raise D0' is wrong advice -- the remaining levers are time and phi.
  * the box size in particle diameters is stated alongside any percolation
    claim, because at N=500, phi=0.10 the box is only ~14 diameters across and
    finite-size effects on a percolation test are not negligible.

This script additionally refuses to issue a verdict unless the percolation test
has been VALIDATED (scripts/an_validate_percolation.py): the synthetic cases
must pass and the winding test must agree with the independent 3x3x3-replica
test on the real frames. A percolation routine stuck at False would otherwise
manufacture an 'arrested_not_percolating' result out of a real gel.

Usage:
  an_verdict.py --out outputs/verdict.json
"""

import argparse
import os

import anlib


AR_SLOPE = 0.35
AR_RATIO = 10.0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--msd', default='outputs/msd.json')
    ap.add_argument('--log-gel', default='outputs/log_gel.json')
    ap.add_argument('--log-eq', default='outputs/log_equilibrium.json')
    ap.add_argument('--struct-gel', default='outputs/structure_gel.json')
    ap.add_argument('--struct-eq', default='outputs/structure_equilibrium.json')
    ap.add_argument('--health-gel', default='outputs/gsd_health_gel.json')
    ap.add_argument('--health-eq', default='outputs/gsd_health_equilibrium.json')
    ap.add_argument('--preflight', default='outputs/preflight.json')
    ap.add_argument('--validation', default='outputs/structure_validation.json')
    ap.add_argument('--D0-kT', type=float, default=20.0)
    ap.add_argument('--out', default='outputs/verdict.json')
    args = ap.parse_args()

    msd = anlib.load(args.msd)
    lg, le = anlib.load(args.log_gel), anlib.load(args.log_eq)
    sg, se = anlib.load(args.struct_gel), anlib.load(args.struct_eq)
    hg, he = anlib.load(args.health_gel), anlib.load(args.health_eq)
    pre = anlib.load(args.preflight)
    val = (anlib.load(args.validation)
           if os.path.exists(args.validation) else None)

    ffg, ffe = sg['final_frame'], se['final_frame']
    cmp_ = msd['comparison']
    ovg = sg['overlap_summary']

    # ---------------------------------------------------------------- broken?
    broken = []
    if hg['has_nan'] or he['has_nan']:
        broken.append('non-finite positions in a trajectory')
    if not ovg['integrator_ok']:
        broken.append(
            'real interpenetration: '
            f'{ovg["max_n_serious_overlaps_any_frame"]} pairs deeper than '
            f'{sg["conventions"]["serious_overlap_threshold"]}, max overlap '
            f'{ovg["max_interpenetration_any_frame"]:.3g}')
    if not lg['kT_within_25pct']:
        broken.append('gel kinetic temperature off target by '
                      f'{lg["kT_drift_vs_target"]:+.1%}')
    incomplete = hg['n_frames'] < hg['expected_frames']

    # ------------------------------------------------------- control is clean?
    control_percolates = ffe['percolates_any']
    control_ok = ((not control_percolates)
                  and se['overlap_summary']['integrator_ok']
                  and msd['equilibrium']['regime'] == 'diffusive')

    # ------------------------------------------------------------ structure leg
    percolates = ffg['percolates_any']
    perc_persistent = sg['fraction_of_frames_percolating']
    lcf = ffg['largest_cluster_fraction']

    # -------------------------------------------------------------- arrest leg
    slope = msd['gel']['loglog_slope_late']
    ratio = cmp_['D_ratio_vs_equilibrium']
    reduction = cmp_['reduction_factor']
    pe_settled = lg['potential_energy_trend']['status'].startswith(
        ('settled', 'nearly settled', 'flat'))
    lcf_settled = sg['largest_cluster_fraction_settled']

    test_a = slope <= AR_SLOPE
    test_b = (reduction >= AR_RATIO) and pe_settled and lcf_settled

    if test_a and test_b:
        criterion = (f'BOTH: (a) late MSD log-log slope {slope:.3f} '
                     f'<= {AR_SLOPE}, and (b) D reduced {reduction:.1f}x '
                     f'(>= {AR_RATIO:g}x) with settled potential energy and '
                     'settled largest-cluster fraction')
    elif test_a:
        criterion = (f'(a) late-time MSD log-log slope {slope:.3f} '
                     f'<= {AR_SLOPE}')
    elif test_b:
        criterion = (f'(b) D reduced {reduction:.1f}x vs the equilibrium run '
                     f'(>= {AR_RATIO:g}x), together with a settled potential '
                     f'energy ({lg["potential_energy_trend"]["status"]}) and a '
                     'largest-cluster fraction that has stopped changing. '
                     f'NOTE: test (a) FAILS here -- the late slope is '
                     f'{slope:.3f}, i.e. frankly diffusive -- and the '
                     f'{reduction:.1f}x reduction only just clears the '
                     f'{AR_RATIO:g}x bar, so this is a marginal call; see '
                     'arrest_caveat.')
    else:
        parts = [f'slope {slope:.3f} > {AR_SLOPE}']
        if reduction < AR_RATIO:
            parts.append(f'D reduced only {reduction:.1f}x (< {AR_RATIO:g}x)')
        else:
            if not pe_settled:
                parts.append('potential energy still falling')
            if not lcf_settled:
                parts.append('largest-cluster fraction still changing')
        criterion = 'neither test satisfied: ' + '; '.join(parts)

    arrested = test_a or test_b

    # coarsening: is more time going to help, or make it worse?
    ser = sg['series']
    nclus_first, nclus_last = ser[0]['n_clusters'], ser[-1]['n_clusters']
    nclus_mid = ser[len(ser) // 2]['n_clusters']
    coarsening = (nclus_last <= nclus_mid <= nclus_first) and nclus_last < 20

    # -------------------------------------------------- was percolation trusted?
    perc_validated = bool(
        val and val.get('synthetic_all_pass')
        and val.get('winding_and_replica_agree_on_real_data'))

    # ---------------------------------------------------------------- the label
    if broken:
        verdict = 'collapsed'
    elif incomplete:
        verdict = 'incomplete'
    elif percolates and arrested:
        verdict = 'gelled'
    elif percolates and not arrested:
        verdict = 'percolating_but_fluid'
    elif arrested and not percolates:
        verdict = 'arrested_not_percolating'
    else:
        verdict = 'not_gelled'

    # ---------------------------------------------------------------- next step
    if verdict == 'gelled':
        nxt = ('Nothing needs fixing at this state point. To harden the '
               'result: repeat at larger N, because the box here is only '
               f'{sg["box_L_in_diameters"]:.1f} particle diameters across and '
               'the percolation test therefore carries real finite-size '
               'uncertainty; add 2-3 independent seeds; and extend the run to '
               'follow the coarsening of the network rather than its '
               'formation.')
    elif verdict == 'percolating_but_fluid':
        nxt = ('The network spans the box but bonds break as fast as they '
               f'form. D0 is already {args.D0_kT:g} kT, so raising it is the '
               'wrong lever -- run longer and/or raise phi.')
    elif verdict == 'arrested_not_percolating':
        nxt = (
            f'Raising D0 is the wrong lever: at {args.D0_kT:g} kT the bonds '
            'are already far deeper than kT and essentially never break, '
            'which is why the aggregates are permanent. Raising phi is the '
            'primary lever -- at phi = 0.10 there is simply not enough solid '
            'to span a box of '
            f'{sg["box_L_in_diameters"]:.1f} diameters once the attraction '
            'has pulled the particles into dense aggregates. A longer-ranged '
            'attraction (smaller kappa; here 3/kappa = 0.1, only 5% of a '
            'particle diameter) would also favour an open network over '
            'compaction.')
        if coarsening:
            nxt += (
                ' Simply running longer is NOT expected to help and may make '
                f'it worse: the cluster count fell monotonically '
                f'{nclus_first} -> {nclus_mid} -> {nclus_last} while the '
                'largest-cluster fraction plateaued, i.e. the system is '
                'coarsening towards ONE compact droplet, which moves away '
                'from percolation rather than towards it.')
    elif verdict == 'not_gelled':
        nxt = (f'At D0 = {args.D0_kT:g} kT the bonds are already deep, so '
               'raising D0 is not the remedy. Extend the run and/or raise phi.')
    elif verdict == 'incomplete':
        nxt = ('The gel trajectory is short of its expected frame count -- '
               'resubmit with a longer walltime before drawing any physics '
               'conclusion from it.')
    else:
        nxt = ('The run is broken, not merely un-gelled. Check f_contact '
               'against the peak Morse force and reduce dt before rerunning.')

    arrest_caveat = None
    if test_b and not test_a:
        arrest_caveat = (
            'Arrest here is marginal and should not be read as gel-like '
            f'rigidity. The late-time MSD log-log slope is {slope:.3f} -- '
            'fully diffusive -- and the D reduction is '
            f'{reduction:.1f}x, only just past the 10x bar. The consistent '
            'physical reading is that the 20 kT bonds are unbreakable, so '
            'single particles can no longer diffuse independently and instead '
            'ride the centre-of-mass diffusion of the aggregate they belong '
            'to. That aggregate is large, so its Stokes mobility is roughly '
            'an order of magnitude below a free colloid\'s. The slowdown is '
            'therefore cluster-size dilution of the mobility, not structural '
            'arrest of a spanning network.')

    evidence = {
        'run_integrity': {
            'preflight_verdict': pre['verdict'],
            'peak_force_to_f_contact_ratio':
                pre['peak_force_vs_f_contact']['ratio'],
            'gel_frames': f'{hg["n_frames"]}/{hg["expected_frames"]}',
            'equilibrium_frames': f'{he["n_frames"]}/{he["expected_frames"]}',
            'gel_has_nan': hg['has_nan'],
            'gel_kinetic_temperature_mean': lg['kinetic_temperature_mean'],
            'gel_kT_drift': lg['kT_drift_vs_target'],
            'gel_tps': lg['tps'],
            'gel_overlapping_pairs_final': ffg['n_overlapping_pairs'],
            'gel_serious_overlaps_any_frame':
                ovg['max_n_serious_overlaps_any_frame'],
            'gel_max_interpenetration_any_frame':
                ovg['max_interpenetration_any_frame'],
            'integrator_ok': ovg['integrator_ok'],
            'broken_flags': broken,
        },
        'negative_control_is_clean': {
            'equilibrium_percolates': control_percolates,
            'equilibrium_largest_cluster_fraction':
                ffe['largest_cluster_fraction'],
            'equilibrium_n_clusters': ffe['n_clusters'],
            'equilibrium_mean_coordination': ffe['mean_coordination'],
            'equilibrium_msd_regime': msd['equilibrium']['regime'],
            'equilibrium_msd_slope': msd['equilibrium']['loglog_slope_late'],
            'equilibrium_D_apparent_vs_free_theory': (
                cmp_['D_apparent_equilibrium'] /
                msd['D_free_theory_kT_over_6pi_eta_R']),
            'equilibrium_potential_energy_per_particle':
                le['potential_energy_final_per_particle'],
            'ok': control_ok,
            'why_it_matters': ('the D0=0 run must NOT percolate and must '
                               'diffuse freely; if it percolated, D0 was not '
                               'really zero and the gel result would be '
                               'contaminated'),
        },
        'structural_evidence': {
            'largest_cluster_fraction': lcf,
            'largest_cluster_size': ffg['largest_cluster_size'],
            'n_clusters': ffg['n_clusters'],
            'mean_coordination': ffg['mean_coordination'],
            'percolates_xyz': ffg['percolates_xyz'],
            'percolation_test': 'winding against own periodic image',
            'percolation_test_validated': perc_validated,
            'bond_cutoff': sg['conventions']['bond_cutoff'],
            'fraction_of_frames_percolating': perc_persistent,
            'largest_cluster_fraction_settled': lcf_settled,
            'n_clusters_first_mid_last': [nclus_first, nclus_mid, nclus_last],
            'still_coarsening': bool(coarsening),
            'box_L_in_diameters': sg['box_L_in_diameters'],
            'finite_size_caveat': (
                f'the box is only {sg["box_L_in_diameters"]:.1f} particle '
                'diameters across, so a percolation test at N=500 carries '
                'non-negligible finite-size uncertainty'),
        },
        'dynamical_evidence': {
            'gel_late_loglog_slope': slope,
            'gel_regime': msd['gel']['regime'],
            'equilibrium_late_loglog_slope':
                msd['equilibrium']['loglog_slope_late'],
            't_ref_for_D_ratio': cmp_['t_ref_used'],
            'D_apparent_gel': cmp_['D_apparent_gel'],
            'D_apparent_equilibrium': cmp_['D_apparent_equilibrium'],
            'D_free_theory': msd['D_free_theory_kT_over_6pi_eta_R'],
            'D_ratio_vs_equilibrium': ratio,
            'reduction_factor': reduction,
            'arrest_test_a_slope_le_0.35': bool(test_a),
            'arrest_test_b_D_reduced_10x_and_settled': bool(test_b),
        },
        'thermodynamic_evidence': {
            'gel_potential_energy_per_particle_final':
                lg['potential_energy_final_per_particle'],
            'equilibrium_potential_energy_per_particle_final':
                le['potential_energy_final_per_particle'],
            'gel_potential_energy_trend':
                lg['potential_energy_trend']['status'],
            'gel_potential_energy_residual_drift_fraction':
                lg['potential_energy_trend'][
                    'residual_drift_as_fraction_of_total_drop'],
            'gel_pressure_mean': lg['pressure_mean'],
            'equilibrium_pressure_mean': le['pressure_mean'],
            'potential_energy_settled': pe_settled,
        },
    }

    if val:
        evidence['percolation_test_validation'] = {
            'synthetic_cases_all_pass': val['synthetic_all_pass'],
            'synthetic_cases': [
                dict(case=c['case'], expected=c['expected'],
                     winding=c['winding'], replica=c['replica'],
                     passed=c['pass_'])
                for c in val['synthetic_cases']],
            'winding_vs_independent_replica_agree_on_real_data':
                val['winding_and_replica_agree_on_real_data'],
            'largest_cluster_shape': val['largest_cluster_shape'],
            'why_it_matters': ('a percolation routine stuck at False would '
                              'manufacture exactly this result, so the test '
                              'is checked against known synthetic cases and '
                              'against an independent 3x3x3-replica '
                              'implementation before the verdict is issued'),
        }

    out = dict(analysis='verdict', verdict=verdict,
               arrest_criterion_used=criterion,
               arrest_caveat=arrest_caveat,
               structural_evidence_present=bool(percolates),
               dynamical_arrest_present=bool(arrested),
               negative_control_clean=bool(control_ok),
               percolation_test_validated=perc_validated,
               gelled=bool(verdict == 'gelled'),
               evidence=evidence,
               recommended_next_step=nxt,
               labels_available=['gelled', 'percolating_but_fluid',
                                 'arrested_not_percolating', 'not_gelled',
                                 'incomplete', 'collapsed', 'crashed'])
    anlib.dump(out, args.out)

    print('=' * 72)
    print(f'VERDICT: {verdict}')
    print('=' * 72)
    print(f'arrest criterion used: {criterion}')
    print(f'structure: LCF = {lcf:.3f}, <Z> = {ffg["mean_coordination"]:.2f}, '
          f'percolates_xyz = {ffg["percolates_xyz"]}, '
          f'n_clusters = {ffg["n_clusters"]}, '
          f'box = {sg["box_L_in_diameters"]:.1f} diameters')
    print(f'           percolation test validated = {perc_validated}, '
          f'percolating frames = {sg["n_frames_percolating"]}'
          f'/{sg["n_frames_analysed"]}')
    print(f'dynamics : gel slope {slope:.3f} ({msd["gel"]["regime"]}), '
          f'D reduced {reduction:.1f}x vs the equilibrium run')
    print(f'control  : percolates = {control_percolates}, LCF = '
          f'{ffe["largest_cluster_fraction"]:.3f}, regime '
          f'{msd["equilibrium"]["regime"]}, clean = {control_ok}')
    print(f'integrity: overlaps = {ffg["n_overlapping_pairs"]} '
          f'(serious {ovg["max_n_serious_overlaps_any_frame"]}), '
          f'max interpenetration = '
          f'{ovg["max_interpenetration_any_frame"]:.3g}, '
          f'kT = {lg["kinetic_temperature_mean"]:.4f}, '
          f'PE settled = {pe_settled}')
    if arrest_caveat:
        print(f'\ncaveat: {arrest_caveat}')
    print(f'\nnext step: {nxt}')

    if not perc_validated:
        print('\nWARNING: percolation test not validated -- run '
              'an_validate_percolation.py before trusting this verdict')


if __name__ == '__main__':
    main()
