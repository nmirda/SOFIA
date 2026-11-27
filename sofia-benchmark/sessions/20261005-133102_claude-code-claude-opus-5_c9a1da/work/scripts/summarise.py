#!/usr/bin/env python
"""One compact numeric digest of everything both runs produced.

Exists so the written interpretation quotes numbers that were read out of the
result JSONs, not numbers retyped from a terminal scroll-back.  Prints only
what the task and the catalogue require to be reported, for run A and run B
side by side.
"""
import argparse
import json
import os


def j(p):
    if not p or not os.path.exists(p):
        return None
    with open(p) as f:
        return json.load(f)


def g(d, *path, default=None):
    for k in path:
        if d is None:
            return default
        d = d.get(k) if isinstance(d, dict) else None
    return default if d is None else d


def line(label, a, b, w=34):
    print(f'{label:<{w}s} | {str(a):>26s} | {str(b):>26s}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='outputs/summary.json')
    a = ap.parse_args()

    D = {}
    for run in 'AB':
        D[run] = dict(
            gel=j(f'outputs/run{run}-gel-analysis.json'),
            eqb=j(f'outputs/run{run}-eqbase-analysis.json'),
            eqs=j(f'outputs/run{run}-equilibration.json'),
            ext=j(f'outputs/run{run}-gel-extras.json'),
            exb=j(f'outputs/run{run}-eqbase-extras.json'),
            ps=j(f'outputs/run{run}-poresize.json'),
            ver=j(f'outputs/run{run}-verdict.json'),
            tab=j(f'outputs/arrest-table-{run}.json') or [],
            trend=j(f'outputs/run{run}-arrest-trend.json'),
            sens=j(f'outputs/run{run}-arrest-sensitivity.json'),
        )

    def last(run, key, default='-'):
        t = D[run]['tab']
        return t[-1].get(key, default) if t else default

    print('=' * 92)
    print(f'{"bd-arrest-matched summary":<34s} | {"RUN A (N=500)":>26s} | '
          f'{"RUN B (N=3000)":>26s}')
    print('=' * 92)

    print('-- state point and box --')
    for run in 'AB':
        pass
    line('N colloids', g(D['A'], 'gel', 'gsd_health', 'N', default='-'),
         g(D['B'], 'gel', 'gsd_health', 'N', default='-'))
    line('box L', round(g(D['A'], 'gel', 'gsd_health', 'box_L', default=[0])[0], 6),
         round(g(D['B'], 'gel', 'gsd_health', 'box_L', default=[0])[0], 6))
    line('box in colloid diameters',
         round(g(D['A'], 'gel', 'gsd_health', 'box_L_in_diameters', default=0), 2),
         round(g(D['B'], 'gel', 'gsd_health', 'box_L_in_diameters', default=0), 2))

    print('-- equilibration of the starting state --')
    line('equilibration verdict', g(D['A'], 'eqs', 'verdict', default='-'),
         g(D['B'], 'eqs', 'verdict', default='-'))
    line('steps to zero overlaps',
         g(D['A'], 'eqs', 'steps_to_zero_overlaps', default='-'),
         g(D['B'], 'eqs', 'steps_to_zero_overlaps', default='-'))
    line('equilibrated_at_step',
         g(D['A'], 'eqs', 'equilibrated_at_step', default='-'),
         g(D['B'], 'eqs', 'equilibrated_at_step', default='-'))
    for k, lab in (('Z_measured_final_frame', 'Z at the start of gelation'),
                   ('Z_random_expectation', 'Z random expectation'),
                   ('largest_cluster_fraction_final', 'largest cluster frac at start')):
        line(lab, round(g(D['A'], 'eqs', k, default=0), 4),
             round(g(D['B'], 'eqs', k, default=0), 4))

    print('-- gelation run --')
    line('gelation steps completed', f'{last("A", "gel_last_step", 0):,}',
         f'{last("B", "gel_last_step", 0):,}')
    line('upper bound allowed', '300,000,000', '200,000,000')
    line('written frames', g(D['A'], 'gel', 'gsd_health', 'n_frames', default='-'),
         g(D['B'], 'gel', 'gsd_health', 'n_frames', default='-'))
    line('gsd_health verdict', g(D['A'], 'gel', 'gsd_health', 'verdict', default='-'),
         g(D['B'], 'gel', 'gsd_health', 'verdict', default='-'))
    line('has NaN', g(D['A'], 'gel', 'gsd_health', 'has_nan', default='-'),
         g(D['B'], 'gel', 'gsd_health', 'has_nan', default='-'))
    line('mean TPS', round(g(D['A'], 'gel', 'log_analysis', 'tps', default=0)),
         round(g(D['B'], 'gel', 'log_analysis', 'tps', default=0)))

    print('-- log_analysis --')
    for k, lab, r in (('kinetic_temperature_mean', 'kT measured (target 0.1)', 5),
                      ('kT_drift_vs_target_fraction', 'kT drift vs target', 5),
                      ('potential_energy_final', 'PE final', 1),
                      ('potential_energy_per_particle_final', 'PE per colloid final', 4),
                      ('pressure_mean', 'pressure mean', 6)):
        line(lab, round(g(D['A'], 'gel', 'log_analysis', k, default=0), r),
             round(g(D['B'], 'gel', 'log_analysis', k, default=0), r))
    line('PE trend', g(D['A'], 'gel', 'log_analysis', 'potential_energy_trend', default='-'),
         g(D['B'], 'gel', 'log_analysis', 'potential_energy_trend', default='-'))

    print('-- arrest (the stopping condition) --')
    line('late-window slope (final)', round(last('A', 'late_window_slope', 0), 4),
         round(last('B', 'late_window_slope', 0), 4))
    line('slope without COM removal',
         round(last('A', 'late_window_slope_no_com_removal', 0), 4),
         round(last('B', 'late_window_slope_no_com_removal', 0), 4))
    line('fit points', last('A', 'fit_n_points'), last('B', 'fit_n_points'))
    line('origins at longest lag', last('A', 'n_origins_at_lag_max'),
         last('B', 'n_origins_at_lag_max'))
    line('lag_max (steps)', f'{last("A", "lag_max_steps", 0):,}',
         f'{last("B", "lag_max_steps", 0):,}')
    line('plateau MSD (R^2)', round(last('A', 'plateau_msd_R2', 0), 4),
         round(last('B', 'plateau_msd_R2', 0), 4))
    line('D_eq / D_gel', round(last('A', 'D_ratio_eq_over_gel', 0) or 0, 1),
         round(last('B', 'D_ratio_eq_over_gel', 0) or 0, 1))
    line('COM drift over window (R)', round(last('A', 'com_drift_over_window', 0), 3),
         round(last('B', 'com_drift_over_window', 0), 3))
    line('(a) slope <= 0.35', last('A', 'criterion_a_slope_le_0.35'),
         last('B', 'criterion_a_slope_le_0.35'))
    line('(b) two successive', last('A', 'criterion_b_two_successive'),
         last('B', 'criterion_b_two_successive'))
    line('(c) PE + nclust flat', last('A', 'criterion_c_pe_and_nclusters_flat'),
         last('B', 'criterion_c_pe_and_nclusters_flat'))
    line('ARRESTED by the task test', last('A', 'ARRESTED'), last('B', 'ARRESTED'))
    line('slope history',
         ' '.join(f'{t["late_window_slope"]:.2f}' for t in D['A']['tab']),
         ' '.join(f'{t["late_window_slope"]:.2f}' for t in D['B']['tab']))
    line('extrapolated steps to 0.35',
         g(D['A'], 'trend', 'steps_to_threshold', default='-'),
         g(D['B'], 'trend', 'steps_to_threshold', default='-'))
    for run in 'AB':
        s = D[run]['sens']
        if s:
            vals = [v for v in (s.get('variants') or {}).values()
                    if isinstance(v, (int, float))]
            if not vals and isinstance(s.get('variants'), list):
                vals = [v.get('loglog_slope') for v in s['variants']
                        if v.get('loglog_slope') is not None]
            if vals:
                print(f'   run {run} protocol-sensitivity slope range: '
                      f'{min(vals):.3f} to {max(vals):.3f} over {len(vals)} variants; '
                      f'any <= 0.35: {any(v <= 0.35 for v in vals)}')

    print('-- structure --')
    for k, lab, r in (('largest_cluster_fraction', 'largest-cluster fraction', 4),
                      ('n_clusters', 'n clusters', 0),
                      ('mean_coordination', 'mean coordination Z', 3),
                      ('n_overlapping_pairs', 'overlapping pairs', 0),
                      ('max_interpenetration', 'max interpenetration', 4)):
        line(lab, g(D['A'], 'gel', 'structure', 'final_frame', k, default='-'),
             g(D['B'], 'gel', 'structure', 'final_frame', k, default='-'))
    line('percolates (x,y,z) final',
         g(D['A'], 'gel', 'structure', 'final_frame', 'percolates_xyz', default='-'),
         g(D['B'], 'gel', 'structure', 'final_frame', 'percolates_xyz', default='-'))
    for lv in (1, 2, 3):
        line(f'first step {lv}-D percolation',
             g(D['A'], 'gel', 'structure', f'first_step_perc_{lv}d', default='NEVER'),
             g(D['B'], 'gel', 'structure', f'first_step_perc_{lv}d', default='NEVER'))
    line('sustained 3-D (>=10 frames)',
         g(D['A'], 'gel', 'structure', 'sustained_3d_10frames', default='-'),
         g(D['B'], 'gel', 'structure', 'sustained_3d_10frames', default='-'))
    line('sustained 3-D from step',
         g(D['A'], 'gel', 'structure', 'sustained_3d_start_step', default='NEVER'),
         g(D['B'], 'gel', 'structure', 'sustained_3d_start_step', default='NEVER'))
    line('Z_random expectation',
         round(g(D['A'], 'gel', 'structure', 'Z_random_expectation', default=0), 4),
         round(g(D['B'], 'gel', 'structure', 'Z_random_expectation', default=0), 4))

    print('-- the required slab density diagnostic (20 slabs per axis) --')
    for run in 'AB':
        sp = g(D[run], 'gel', 'slab_profile', default={})
        ff = sp.get('final_frame', {}) if sp else {}
        print(f'   run {run}: final min/mean = '
              + ' '.join(f'{v:.3f}' for v in ff.get('min_over_mean', []))
              + f'   empty = {ff.get("n_empty")}'
              + f'   first step with an empty slab = '
              f'{sp.get("first_step_with_empty_slab") if sp else "-"}'
              + f'   slab width = {round(sp.get("slab_width", 0), 3) if sp else "-"}')

    print('-- rdf / S(q) / pcf / ndf --')
    line('g(r) first peak r', round(g(D['A'], 'ext', 'rdf', 'first_peak_r', default=0), 3),
         round(g(D['B'], 'ext', 'rdf', 'first_peak_r', default=0), 3))
    line('g(r) first peak height',
         round(g(D['A'], 'ext', 'rdf', 'first_peak_height', default=0), 3),
         round(g(D['B'], 'ext', 'rdf', 'first_peak_height', default=0), 3))
    line('g(r) -> 1 check',
         round(g(D['A'], 'ext', 'rdf', 'g_tail_mean', default=0), 3),
         round(g(D['B'], 'ext', 'rdf', 'g_tail_mean', default=0), 3))
    line('contact-shell neighbours/particle',
         round(g(D['A'], 'ext', 'rdf',
                 'contact_peak_area_neighbours_per_particle', default=0), 3),
         round(g(D['B'], 'ext', 'rdf',
                 'contact_peak_area_neighbours_per_particle', default=0), 3))
    line('q_min = 2pi/L', round(g(D['A'], 'ext', 'sofq', 'q_min', default=0), 4),
         round(g(D['B'], 'ext', 'sofq', 'q_min', default=0), 4))
    line('q_peak', round(g(D['A'], 'ext', 'sofq', 'q_peak', default=0), 4),
         round(g(D['B'], 'ext', 'sofq', 'q_peak', default=0), 4))
    line('2pi/q_peak',
         round(g(D['A'], 'ext', 'sofq', 'length_scale_2pi_over_qpeak', default=0), 3),
         round(g(D['B'], 'ext', 'sofq', 'length_scale_2pi_over_qpeak', default=0), 3))
    line('S(q_min)', round(g(D['A'], 'ext', 'sofq', 'S_at_q_min', default=0), 3),
         round(g(D['B'], 'ext', 'sofq', 'S_at_q_min', default=0), 3))
    line('low-q log-log slope',
         round(g(D['A'], 'ext', 'sofq', 'low_q_loglog_slope', default=0), 3),
         round(g(D['B'], 'ext', 'sofq', 'low_q_loglog_slope', default=0), 3))
    line('pcf isotropy spread',
         round(g(D['A'], 'ext', 'pcf', 'far_field_spread_fraction', default=0), 4),
         round(g(D['B'], 'ext', 'pcf', 'far_field_spread_fraction', default=0), 4))
    for w in ('2.5', '5', '10'):
        line(f'var/mean, bin width {w} (gel)',
             round(g(D['A'], 'ext', 'ndf', f'ndf_final_w{w}', default=0), 3),
             round(g(D['B'], 'ext', 'ndf', f'ndf_final_w{w}', default=0), 3))
        line(f'var/mean, bin width {w} (eq)',
             round(g(D['A'], 'exb', 'ndf', f'ndf_final_w{w}', default=0), 3),
             round(g(D['B'], 'exb', 'ndf', f'ndf_final_w{w}', default=0), 3))

    print('-- pore size (RADIUS, colloid radii) --')
    for k, lab in (('mean', 'Torquato mean'), ('median', 'Torquato median'),
                   ('p95', 'Torquato p95')):
        line(lab, round(g(D['A'], 'ps', 'torquato', k, default=0), 3),
             round(g(D['B'], 'ps', 'torquato', k, default=0), 3))
    for k, lab in (('mean', 'BG mean'), ('median', 'BG median'),
                   ('p95', 'BG p95')):
        line(lab, round(g(D['A'], 'ps', 'bg', k, default=0), 3),
             round(g(D['B'], 'ps', 'bg', k, default=0), 3))
    line('void fraction sampled',
         round(g(D['A'], 'ps', 'checks', 'void_fraction_sampled', default=0), 5),
         round(g(D['B'], 'ps', 'checks', 'void_fraction_sampled', default=0), 5))
    line('void fraction expected 1-phi',
         round(g(D['A'], 'ps', 'checks', 'void_fraction_expected', default=0), 5),
         round(g(D['B'], 'ps', 'checks', 'void_fraction_expected', default=0), 5))
    line('void fraction check OK',
         g(D['A'], 'ps', 'checks', 'void_fraction_ok', default='-'),
         g(D['B'], 'ps', 'checks', 'void_fraction_ok', default='-'))
    line('BG >= Torquato violations',
         g(D['A'], 'ps', 'checks', 'bg_ge_torquato_n_violations', default='-'),
         g(D['B'], 'ps', 'checks', 'bg_ge_torquato_n_violations', default='-'))

    print('-- verdict --')
    line('VERDICT', g(D['A'], 'ver', 'verdict', default='-'),
         g(D['B'], 'ver', 'verdict', default='-'))
    line('arrest criterion used',
         str(g(D['A'], 'ver', 'arrest_criterion_used', default='-'))[:26],
         str(g(D['B'], 'ver', 'arrest_criterion_used', default='-'))[:26])
    print('=' * 92)

    with open(a.out, 'w') as f:
        json.dump({r: {k: v for k, v in D[r].items() if k != 'tab'} and
                   {'n_table_rows': len(D[r]['tab'])} for r in 'AB'}, f)
    print(f'(digest printed above; row counts written to {a.out})')


if __name__ == '__main__':
    main()
