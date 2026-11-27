#!/usr/bin/env python
"""Post-processing driver for one BD colloid trajectory.

Runs, in one pass over the file(s), the analyses postprocessing_catalog()
requires:

    gsd_health    -- frames present vs expected, first/last step, NaN scan
    log_analysis  -- FULL per-frame series of kinetic temperature, potential
                     energy, kinetic energy, pressure and TPS (plus means)
    structure     -- per-frame cluster count, largest-cluster fraction, mean
                     coordination, periodic WINDING percolation in x/y/z,
                     overlapping pairs, max interpenetration; plus the final
                     frame's full cluster-size distribution
    msd           -- image-unwrapped, averaged over ALL time origins, late-time
                     log-log slope, regime label, effective D
    slab profile  -- the bd-arrest-matched per-axis 20-slab density diagnostic,
                     as a per-frame series plus the final frame's full profile

Everything lands in one JSON so the figure and verdict scripts never have to
re-read the trajectory.

Changed from run_analysis_colloid_gsd for bd-arrest-matched:
  * reads through gsdfast (gsd.fl) instead of gsd.hoomd.  gsd.hoomd decodes a
    whole Frame per index; on run B (N = 3000, 20,001 frames, 2.8 GB) that is
    both far too slow and far too much memory.
  * --frame-stride subsamples which frames are LOADED (positions/images), so
    the MSD and structure cost can be bounded.  The thermodynamic series is
    still read for EVERY frame, cheaply, straight from the log chunks.
  * --nslab adds the slab density profile.

Usage:
  python scripts/run_analysis.py --gsd outputs/RunA-Gelation-part01.gsd ... \
      --label runA-gel --dt 1e-3 --period 10000 --out outputs/runA-gel-analysis.json
Several files may be given to --gsd; they are concatenated in step order and
duplicate timesteps are dropped (chained continuation runs share a frame).
"""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from colloid_analysis import (frame_structure, msd_all_origins,  # noqa: E402
                              slab_profile, unwrap)
from gsdfast import Reader  # noqa: E402

LOG_WANT = ['kinetic_temperature', 'potential_energy', 'kinetic_energy',
            'pressure', 'tps']


def index_and_logs(files):
    """(file, frame, step) for every unique frame, plus the full thermo series.

    Both come from log/ and configuration/ chunks only -- no particle arrays
    are touched here.
    """
    entries, seen = [], set()
    logs = {k: [] for k in LOG_WANT}
    for fn in files:
        with Reader(fn) as r:
            series = r.log_series(LOG_WANT)
            for i, s in enumerate(r.steps()):
                s = int(s)
                if s in seen:
                    continue
                seen.add(s)
                entries.append((fn, i, s))
                for k in LOG_WANT:
                    logs[k].append(float(series[k][i]))
    order = sorted(range(len(entries)), key=lambda k: entries[k][2])
    entries = [entries[k] for k in order]
    logs = {k: np.array([v[k2] for k2 in order], dtype=float)
            for k, v in logs.items()}
    return entries, logs


def read_positions(entries):
    """Wrapped positions, image flags and the box for the listed frames."""
    by_file = {}
    for k, (fn, i, s) in enumerate(entries):
        by_file.setdefault(fn, []).append((k, i))
    pos = [None] * len(entries)
    img = [None] * len(entries)
    L = None
    for fn, items in by_file.items():
        with Reader(fn) as r:
            if L is None:
                L = r.box(0)
            for k, i in items:
                pos[k] = r.position(i)
                im = r.image(i)
                img[k] = np.zeros_like(pos[k]) if im is None else im
    return np.stack(pos), np.stack(img), L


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
    p.add_argument('--frame-stride', type=int, default=1,
                   help='load only every Nth frame (positions/images)')
    p.add_argument('--stride', type=int, default=1,
                   help='structure stride, in LOADED frames')
    p.add_argument('--nslab', type=int, default=20)
    p.add_argument('--slab-stride', type=int, default=0,
                   help='slab-profile stride in loaded frames (0 = same as --stride)')
    p.add_argument('--out', required=True)
    a = p.parse_args()

    entries_all, logs_all = index_and_logs(a.gsd)
    nf_all = len(entries_all)
    if nf_all == 0:
        raise SystemExit('no frames read -- nothing to analyse')

    # frames actually loaded (always including the very last one)
    keep = list(range(0, nf_all, a.frame_stride))
    if keep[-1] != nf_all - 1:
        keep.append(nf_all - 1)
    entries = [entries_all[i] for i in keep]
    pos, img, L = read_positions(entries)
    steps = np.array([e[2] for e in entries], dtype=np.int64)
    nf = len(entries)
    N = pos.shape[1]
    steps_all = np.array([e[2] for e in entries_all], dtype=np.int64)

    # ---------------- gsd_health ----------------
    span = int(steps_all[-1] - steps_all[0])
    expected = ((a.expected_steps // a.period + 1) if a.expected_steps
                else (span // a.period + 1))
    has_nan = bool(not np.isfinite(pos).all())
    dsteps = np.diff(steps_all) if nf_all > 1 else np.array([a.period])
    health = {
        'files': a.gsd,
        'n_frames': nf_all,
        'n_frames_loaded': nf,
        'frame_stride': a.frame_stride,
        'expected_frames': int(expected),
        'first_step': int(steps_all[0]),
        'last_step': int(steps_all[-1]),
        'write_period_nominal': a.period,
        'write_period_observed_unique': sorted(set(int(x) for x in dsteps)),
        'N': int(N),
        'box_L': L.tolist(),
        'box_L_in_diameters': float(L[0] / (2 * a.R)),
        'has_nan': has_nan,
        'nan_scan_frames': nf,
        'frames_missing': int(expected) - nf_all,
        'verdict': ('OK' if (not has_nan and nf_all >= expected) else
                    ('NaN_PRESENT' if has_nan else 'FEWER_FRAMES_THAN_EXPECTED')),
    }

    # ---------------- log_analysis (every frame) ----------------
    kT_arr = logs_all['kinetic_temperature']
    pe_arr = logs_all['potential_energy']
    pr_arr = logs_all['pressure']
    tps_arr = logs_all['tps']
    kT_mean = float(np.nanmean(kT_arr))
    q = max(1, nf_all // 4)
    pe_late = float(np.nanmean(pe_arr[-q:]))
    pe_mid = float(np.nanmean(pe_arr[nf_all // 2 - q // 2: nf_all // 2 + q // 2 + 1]))
    if abs(pe_mid) < 1e-12 and abs(pe_late) < 1e-12:
        pe_trend = 'identically_zero'
    else:
        rel = (pe_late - pe_mid) / max(abs(pe_mid), 1e-12)
        pe_trend = ('still_falling' if rel < -0.01 else
                    'flat' if abs(rel) <= 0.01 else 'rising')
    logan = {
        'steps': steps_all.tolist(),
        'time': (steps_all * a.dt).tolist(),
        'kinetic_temperature': kT_arr.tolist(),
        'potential_energy': pe_arr.tolist(),
        'kinetic_energy': logs_all['kinetic_energy'].tolist(),
        'pressure': pr_arr.tolist(),
        'tps_series': tps_arr.tolist(),
        'kinetic_temperature_mean': kT_mean,
        'kinetic_temperature_std': float(np.nanstd(kT_arr)),
        'kT_target': a.kT,
        'kT_drift_vs_target_fraction': float((kT_mean - a.kT) / a.kT),
        'potential_energy_mean': float(np.nanmean(pe_arr)),
        'potential_energy_final': float(pe_arr[-1]),
        'potential_energy_late_mean': pe_late,
        'potential_energy_mid_mean': pe_mid,
        'potential_energy_per_particle_final': float(pe_arr[-1]) / N,
        'potential_energy_trend': pe_trend,
        'pressure_mean': float(np.nanmean(pr_arr)),
        'tps': float(np.nanmean(tps_arr[1:])) if nf_all > 1 else float(tps_arr[0]),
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

    firsts = {}
    for level in (1, 2, 3):
        hit = [s for s, nd in zip(st['step'], st['n_percolating_directions'])
               if nd >= level]
        firsts[f'first_step_perc_{level}d'] = int(hit[0]) if hit else None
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
    st['longest_3d_run_start_step'] = (int(st['step'][best_start])
                                       if best_start is not None else None)
    st['final_3d_run_frames'] = int(cur)
    st['sustained_3d_10frames'] = bool(best_len >= 10)
    st['sustained_3d_start_step'] = (int(st['step'][best_start])
                                     if best_len >= 10 else None)
    qq = max(2, len(idx) // 4)
    lccf = np.array(st['largest_cluster_fraction'])
    ncl = np.array(st['n_clusters'], dtype=float)
    st['last_quarter_lccf_mean'] = float(lccf[-qq:].mean())
    st['last_quarter_lccf_std'] = float(lccf[-qq:].std())
    st['last_quarter_nclusters_mean'] = float(ncl[-qq:].mean())
    st['last_quarter_nclusters_std'] = float(ncl[-qq:].std())

    # ---------------- slab density profile ----------------
    sstride = a.slab_stride or a.stride
    sidx = list(range(0, nf, sstride))
    if sidx[-1] != nf - 1:
        sidx.append(nf - 1)
    slab = {'nslab': a.nslab, 'step': [], 'min_over_mean_x': [],
            'min_over_mean_y': [], 'min_over_mean_z': [],
            'n_empty_x': [], 'n_empty_y': [], 'n_empty_z': []}
    for i in sidx:
        pr = slab_profile(pos[i], L, nslab=a.nslab)
        slab['step'].append(int(steps[i]))
        for k2, ax in enumerate('xyz'):
            slab[f'min_over_mean_{ax}'].append(pr['min_over_mean'][k2])
            slab[f'n_empty_{ax}'].append(pr['n_empty'][k2])
        if i == nf - 1:
            slab['final_frame'] = pr
    # first step at which any axis has a completely empty slab
    firstgap = None
    for k2, s in enumerate(slab['step']):
        if (slab['n_empty_x'][k2] or slab['n_empty_y'][k2]
                or slab['n_empty_z'][k2]):
            firstgap = int(s)
            break
    slab['first_step_with_empty_slab'] = firstgap
    slab['slab_width'] = float(L[0] / a.nslab)

    # ---------------- msd (whole run, all origins) ----------------
    unw = np.stack([unwrap(pos[i], img[i], L) for i in range(nf)])
    msd = msd_all_origins(unw)
    frame_dt = float(np.median(np.diff(steps))) * a.dt if nf > 1 else a.period * a.dt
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
        'note': 'WHOLE-RUN MSD, all time origins. The arrest decision uses the '
                'LAST-QUARTER window measured by arrest_msd.py, not this.',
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
                   'bond_cutoff': r_bond, 'frame_stride': a.frame_stride,
                   'structure_stride': a.stride, 'nslab': a.nslab},
        'gsd_health': health,
        'log_analysis': logan,
        'structure': st,
        'slab_profile': slab,
        'msd': msdan,
    }
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    with open(a.out, 'w') as f:
        json.dump(out, f)

    # ---------------- human-readable report ----------------
    print(f'================ {a.label} ================')
    print('--- gsd_health ---')
    for k in ['n_frames', 'n_frames_loaded', 'expected_frames', 'first_step',
              'last_step', 'has_nan', 'N', 'box_L_in_diameters', 'verdict']:
        print(f'  {k:<30s} {health[k]}')
    print('--- log_analysis ---')
    for k in ['kinetic_temperature_mean', 'kinetic_temperature_std', 'kT_target',
              'kT_drift_vs_target_fraction', 'potential_energy_final',
              'potential_energy_per_particle_final', 'potential_energy_trend',
              'pressure_mean', 'tps', 'verdict']:
        print(f'  {k:<30s} {logan[k]}')
    print('--- structure (final frame) ---')
    ff = st['final_frame']
    for k in ['largest_cluster_fraction', 'n_clusters', 'mean_coordination',
              'percolates_xyz', 'n_overlapping_pairs', 'max_interpenetration']:
        print(f'  {k:<30s} {ff[k]}')
    print(f'  {"Z_random_expectation":<30s} {st["Z_random_expectation"]:.4f}')
    print(f'  {"bond_cutoff":<30s} {r_bond}')
    print('--- percolation history ---')
    for k in ['first_step_perc_1d', 'first_step_perc_2d', 'first_step_perc_3d',
              'longest_3d_run_frames', 'longest_3d_run_start_step',
              'sustained_3d_10frames', 'sustained_3d_start_step',
              'last_quarter_lccf_mean', 'last_quarter_lccf_std',
              'last_quarter_nclusters_mean', 'last_quarter_nclusters_std']:
        print(f'  {k:<30s} {st[k]}')
    print(f'--- slab density profile ({a.nslab} slabs, width '
          f'{slab["slab_width"]:.3f}) ---')
    fp = slab['final_frame']
    print(f'  {"final min/mean (x,y,z)":<30s} '
          f'{fp["min_over_mean"][0]:.4f} {fp["min_over_mean"][1]:.4f} '
          f'{fp["min_over_mean"][2]:.4f}')
    print(f'  {"final n_empty (x,y,z)":<30s} {fp["n_empty"]}')
    print(f'  {"first step with empty slab":<30s} '
          f'{slab["first_step_with_empty_slab"]}')
    print('--- msd (whole run) ---')
    for k in ['loglog_slope_late', 'regime', 'D_effective', 'D_reported',
              'fit_window_time', 'msd_at_max_common_lag']:
        print(f'  {k:<30s} {msdan[k]}')
    print(f'\nwrote {a.out}')


if __name__ == '__main__':
    main()
