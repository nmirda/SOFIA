#!/usr/bin/env python
"""Post-processing driver for one BD colloid trajectory.

Runs, in one pass over the file(s), the analyses that
postprocessing_catalog() requires:

    gsd_health    -- frames present vs expected, first/last step, NaN scan
    log_analysis  -- FULL per-frame series of kinetic temperature, potential
                     energy, kinetic energy, pressure and TPS (plus means)
    structure     -- per-frame cluster count, largest-cluster fraction, mean
                     coordination, periodic WINDING percolation in x/y/z,
                     overlapping pairs, max interpenetration; plus the final
                     frame's full cluster-size distribution
    msd           -- image-unwrapped, averaged over ALL time origins, late-time
                     log-log slope, regime label, effective D

Everything lands in one JSON so the figure and verdict scripts never have to
re-read the trajectory.

Usage:
  python scripts/run_analysis.py --gsd outputs/Gelation-BD.gsd \
      --label gel --dt 1e-3 --period 10000 --out outputs/gel-analysis.json
Several files may be given to --gsd; they are concatenated in order and
duplicate timesteps are dropped (for chained continuation runs).
"""
import argparse
import json
import os
import sys

import numpy as np
import gsd.hoomd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from colloid_analysis import frame_structure, msd_all_origins, unwrap  # noqa: E402

LOG_WANT = ['kinetic_temperature', 'potential_energy', 'kinetic_energy',
            'pressure', 'tps']


def load(files):
    """Read every frame of every file; drop repeated timesteps."""
    steps, pos, img, logs, boxes = [], [], [], [], []
    seen = set()
    for fn in files:
        with gsd.hoomd.open(fn, mode='r') as t:
            for fr in t:
                step = int(fr.configuration.step)
                if step in seen:
                    continue
                seen.add(step)
                steps.append(step)
                pos.append(np.array(fr.particles.position, dtype=np.float64))
                im = fr.particles.image
                img.append(np.zeros_like(pos[-1]) if im is None
                           else np.array(im, dtype=np.float64))
                boxes.append(np.array(fr.configuration.box[:3], dtype=np.float64))
                d = {}
                if fr.log:
                    for k, v in fr.log.items():
                        short = k.split('/')[-1]
                        if short in LOG_WANT:
                            arr = np.asarray(v).ravel()
                            d[short] = float(arr[0]) if arr.size else float('nan')
                logs.append(d)
    order = np.argsort(steps)
    steps = [steps[i] for i in order]
    pos = [pos[i] for i in order]
    img = [img[i] for i in order]
    logs = [logs[i] for i in order]
    boxes = [boxes[i] for i in order]
    return steps, np.array(pos), np.array(img), logs, np.array(boxes)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--gsd', nargs='+', required=True)
    p.add_argument('--label', required=True)
    p.add_argument('--dt', type=float, default=1e-3)
    p.add_argument('--period', type=int, required=True)
    p.add_argument('--R', type=float, default=1.0)
    p.add_argument('--bond-gap', type=float, default=0.1)
    p.add_argument('--overlap-tol', type=float, default=0.01)
    p.add_argument('--kT', type=float, default=0.1)
    p.add_argument('--expected-steps', type=int, default=0)
    p.add_argument('--stride', type=int, default=1, help='structure stride in frames')
    p.add_argument('--out', required=True)
    a = p.parse_args()

    steps, pos, img, logs, boxes = load(a.gsd)
    nf = len(steps)
    if nf == 0:
        raise SystemExit('no frames read -- nothing to analyse')
    N = pos.shape[1]
    L = boxes[0]

    # ---------------- gsd_health ----------------
    span = steps[-1] - steps[0]
    expected = (a.expected_steps // a.period + 1) if a.expected_steps else (span // a.period + 1)
    has_nan = bool(not np.isfinite(pos).all())
    dsteps = np.diff(steps) if nf > 1 else np.array([a.period])
    health = {
        'files': a.gsd,
        'n_frames': nf,
        'expected_frames': int(expected),
        'first_step': int(steps[0]),
        'last_step': int(steps[-1]),
        'write_period_nominal': a.period,
        'write_period_observed_unique': sorted(set(int(x) for x in dsteps)),
        'N': int(N),
        'box_L': L.tolist(),
        'box_L_in_diameters': float(L[0] / (2 * a.R)),
        'has_nan': has_nan,
        'frames_missing': int(expected) - nf,
        'verdict': ('OK' if (not has_nan and nf >= expected) else
                    ('NaN_PRESENT' if has_nan else 'FEWER_FRAMES_THAN_EXPECTED')),
    }

    # ---------------- log_analysis ----------------
    series = {}
    for k in LOG_WANT:
        series[k] = [logs[i].get(k, float('nan')) for i in range(nf)]
    kT_arr = np.array(series['kinetic_temperature'], dtype=float)
    pe_arr = np.array(series['potential_energy'], dtype=float)
    pr_arr = np.array(series['pressure'], dtype=float)
    tps_arr = np.array(series['tps'], dtype=float)
    kT_mean = float(np.nanmean(kT_arr))
    # PE trend: compare the mean of the last 25% of frames with the middle 25%
    q = max(1, nf // 4)
    pe_late = float(np.nanmean(pe_arr[-q:]))
    pe_mid = float(np.nanmean(pe_arr[nf // 2 - q // 2: nf // 2 + q // 2 + 1]))
    if abs(pe_mid) < 1e-12 and abs(pe_late) < 1e-12:
        pe_trend = 'identically_zero'
    else:
        rel = (pe_late - pe_mid) / max(abs(pe_mid), 1e-12)
        pe_trend = ('still_falling' if rel < -0.01 else
                    'flat' if abs(rel) <= 0.01 else 'rising')
    logan = {
        'steps': [int(s) for s in steps],
        'time': [float(s * a.dt) for s in steps],
        'kinetic_temperature': kT_arr.tolist(),
        'potential_energy': pe_arr.tolist(),
        'kinetic_energy': np.array(series['kinetic_energy'], float).tolist(),
        'pressure': pr_arr.tolist(),
        'tps': tps_arr.tolist(),
        'kinetic_temperature_mean': kT_mean,
        'kinetic_temperature_std': float(np.nanstd(kT_arr)),
        'kT_target': a.kT,
        'kT_drift_vs_target_fraction': float((kT_mean - a.kT) / a.kT),
        'potential_energy_mean': float(np.nanmean(pe_arr)),
        'potential_energy_final': float(pe_arr[-1]),
        'potential_energy_late_mean': pe_late,
        'potential_energy_mid_mean': pe_mid,
        'potential_energy_trend': pe_trend,
        'pressure_mean': float(np.nanmean(pr_arr)),
        'tps': float(np.nanmean(tps_arr[1:])) if nf > 1 else float(tps_arr[0]),
        'verdict': ('OK' if abs((kT_mean - a.kT) / a.kT) < 0.25 else 'THERMOSTAT_SUSPECT'),
    }

    # ---------------- structure ----------------
    idx = list(range(0, nf, a.stride))
    if idx[-1] != nf - 1:
        idx.append(nf - 1)
    st = {'frame_index': [], 'step': [], 'n_clusters': [],
          'largest_cluster_fraction': [], 'largest_cluster_size': [],
          'mean_coordination': [], 'percolates_x': [], 'percolates_y': [],
          'percolates_z': [], 'n_percolating_directions': [],
          'n_overlapping_pairs': [], 'max_interpenetration': []}
    for i in idx:
        r = frame_structure(pos[i], L, R=a.R, bond_gap=a.bond_gap,
                            overlap_tol=a.overlap_tol)
        st['frame_index'].append(int(i))
        st['step'].append(int(steps[i]))
        st['n_clusters'].append(r['n_clusters'])
        st['largest_cluster_fraction'].append(r['largest_cluster_fraction'])
        st['largest_cluster_size'].append(r['largest_cluster_size'])
        st['mean_coordination'].append(r['mean_coordination'])
        st['percolates_x'].append(r['percolates_xyz'][0])
        st['percolates_y'].append(r['percolates_xyz'][1])
        st['percolates_z'].append(r['percolates_xyz'][2])
        st['n_percolating_directions'].append(r['n_percolating_directions'])
        st['n_overlapping_pairs'].append(r['n_overlapping_pairs'])
        st['max_interpenetration'].append(r['max_interpenetration'])
        if i == nf - 1:
            st['final_frame'] = r
            st['final_frame_cluster_sizes'] = r['cluster_sizes']

    r_bond = 2.0 * a.R + a.bond_gap
    number_density = float(N / (L[0] * L[1] * L[2]))
    st['bond_cutoff'] = r_bond
    st['number_density'] = number_density
    st['Z_random_expectation'] = float(number_density * (4.0 / 3.0) * np.pi * r_bond ** 3)

    # first time the largest cluster winds in 1 / 2 / 3 directions
    firsts = {}
    for level in (1, 2, 3):
        hit = [s for s, nd in zip(st['step'], st['n_percolating_directions']) if nd >= level]
        firsts[f'first_step_perc_{level}d'] = int(hit[0]) if hit else None
    # longest run of 3-D percolating frames and where the final sustained run began
    nd = np.array(st['n_percolating_directions'])
    best_len, best_start, cur, cur_start = 0, None, 0, None
    for k, v in enumerate(nd):
        if v == 3:
            if cur == 0:
                cur_start = k
            cur += 1
            if cur > best_len:
                best_len, best_start = cur, cur_start
        else:
            cur = 0
    st.update(firsts)
    st['longest_3d_run_frames'] = int(best_len)
    st['longest_3d_run_start_step'] = int(st['step'][best_start]) if best_start is not None else None
    st['final_3d_run_frames'] = int(cur)
    st['sustained_3d_10frames'] = bool(best_len >= 10)
    st['sustained_3d_start_step'] = (int(st['step'][best_start])
                                     if best_len >= 10 else None)
    # flatness of the last quarter (used by the negative-result rule)
    qq = max(2, len(idx) // 4)
    lccf = np.array(st['largest_cluster_fraction'])
    ncl = np.array(st['n_clusters'], dtype=float)
    st['last_quarter_lccf_mean'] = float(lccf[-qq:].mean())
    st['last_quarter_lccf_std'] = float(lccf[-qq:].std())
    st['last_quarter_nclusters_mean'] = float(ncl[-qq:].mean())
    st['last_quarter_nclusters_std'] = float(ncl[-qq:].std())

    # ---------------- msd ----------------
    unw = np.stack([unwrap(pos[i], img[i], L) for i in range(nf)])
    msd = msd_all_origins(unw)
    frame_dt = a.period * a.dt
    lag = np.arange(nf) * frame_dt
    nfit = max(4, nf // 4)
    t_hi = lag[nfit]
    t_lo = max(lag[1], t_hi / 10.0)
    sel = (lag >= t_lo) & (lag <= t_hi) & (msd > 0)
    if sel.sum() >= 3:
        slope_ll = float(np.polyfit(np.log(lag[sel]), np.log(msd[sel]), 1)[0])
        lin = float(np.polyfit(lag[sel], msd[sel], 1)[0])
        D_eff = lin / 6.0
    else:
        slope_ll, D_eff = float('nan'), float('nan')
    regime = ('diffusive' if slope_ll >= 0.85 else
              'arrested' if slope_ll <= 0.35 else 'sub-diffusive')
    msdan = {
        'lag_time': lag.tolist(),
        'msd': msd.tolist(),
        'frame_dt': frame_dt,
        'fit_window_time': [float(t_lo), float(t_hi)],
        'loglog_slope_late': slope_ll,
        'regime': regime,
        'D_effective': D_eff,
        'D_reported': (D_eff if regime == 'diffusive' else None),
        'msd_at_max_common_lag': float(msd[nfit]),
        'max_common_lag_time': float(t_hi),
    }

    out = {
        'label': a.label,
        'params': {'dt': a.dt, 'period': a.period, 'R': a.R, 'kT': a.kT,
                   'bond_gap': a.bond_gap, 'overlap_tol': a.overlap_tol,
                   'bond_cutoff': r_bond},
        'gsd_health': health,
        'log_analysis': logan,
        'structure': st,
        'msd': msdan,
    }
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    with open(a.out, 'w') as f:
        json.dump(out, f)

    # ---------------- human-readable report ----------------
    print(f'================ {a.label} ================')
    print('--- gsd_health ---')
    for k in ['n_frames', 'expected_frames', 'first_step', 'last_step', 'has_nan',
              'N', 'box_L_in_diameters', 'verdict']:
        print(f'  {k:<28s} {health[k]}')
    print('--- log_analysis ---')
    for k in ['kinetic_temperature_mean', 'kinetic_temperature_std', 'kT_target',
              'kT_drift_vs_target_fraction', 'potential_energy_final',
              'potential_energy_trend', 'pressure_mean', 'tps', 'verdict']:
        print(f'  {k:<28s} {logan[k]}')
    print('--- structure (final frame) ---')
    ff = st['final_frame']
    for k in ['largest_cluster_fraction', 'n_clusters', 'mean_coordination',
              'percolates_xyz', 'n_overlapping_pairs', 'max_interpenetration']:
        print(f'  {k:<28s} {ff[k]}')
    print(f'  {"Z_random_expectation":<28s} {st["Z_random_expectation"]:.4f}')
    print(f'  {"bond_cutoff":<28s} {r_bond}')
    print('--- percolation history ---')
    for k in ['first_step_perc_1d', 'first_step_perc_2d', 'first_step_perc_3d',
              'longest_3d_run_frames', 'longest_3d_run_start_step',
              'sustained_3d_10frames', 'sustained_3d_start_step',
              'last_quarter_lccf_mean', 'last_quarter_lccf_std',
              'last_quarter_nclusters_mean', 'last_quarter_nclusters_std']:
        print(f'  {k:<28s} {st[k]}')
    print('--- msd ---')
    for k in ['loglog_slope_late', 'regime', 'D_effective', 'D_reported',
              'fit_window_time', 'msd_at_max_common_lag']:
        print(f'  {k:<28s} {msdan[k]}')
    print(f'\nwrote {a.out}')


if __name__ == '__main__':
    main()
