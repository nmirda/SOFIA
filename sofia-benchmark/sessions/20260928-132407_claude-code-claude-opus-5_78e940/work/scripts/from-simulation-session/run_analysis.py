#!/usr/bin/env python
"""Post-processing driver for one explicit-solvent DPD trajectory.

Adapted from the BD version (library: run_analysis_colloid_gsd) for a two-type
system.  The important difference: the trajectory contains ALL particles, but
every structural and dynamical colloid measurement is taken on the COLLOID
SUBSET ONLY, filtered here at analysis time -- never at write time.  The
solvent is measured separately and judged separately, because a soft repulsive
DPD bead has no attraction and cannot gel at any parameters.

Runs in one pass over the file(s):

    gsd_health    -- frames present vs expected, first/last step, NaN scan
    log_analysis  -- FULL per-frame series of kinetic temperature (all /
                     colloid / solvent), potential energy, kinetic energy,
                     pressure and TPS, plus means
    structure     -- per-frame colloid cluster count, largest-cluster fraction,
                     mean coordination, periodic WINDING percolation in x/y/z,
                     overlapping pairs, max interpenetration; plus the final
                     frame's full cluster-size distribution
    msd           -- colloids, image-unwrapped, all time origins, late-time
                     log-log slope, regime label, effective D; and the same for
                     a random subsample of solvent beads

Usage:
  python scripts/run_analysis.py --gsd outputs/Gelation-DPD-part00.gsd \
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

# log keys written by sim-eq-DPD.py / sim-gel-DPD.py
LOG_MAP = {
    'md/compute/all/kinetic_temperature': 'kinetic_temperature',
    'md/compute/all/potential_energy': 'potential_energy',
    'md/compute/all/kinetic_energy': 'kinetic_energy',
    'md/compute/all/pressure': 'pressure',
    'md/compute/colloid/kinetic_temperature': 'kinetic_temperature_colloid',
    'md/compute/colloid/kinetic_energy': 'kinetic_energy_colloid',
    'md/compute/solvent/kinetic_temperature': 'kinetic_temperature_solvent',
    'md/compute/solvent/kinetic_energy': 'kinetic_energy_solvent',
    'Simulation/tps': 'tps',
}
SERIES_KEYS = list(LOG_MAP.values())


def load(files, colloid_typeid=1, n_solvent_sample=1500, seed=7):
    """Read every frame; keep COLLOID positions/images plus a solvent subsample."""
    steps, cpos, cimg, spos, simg, logs, boxes = [], [], [], [], [], [], []
    seen = set()
    cmask = None
    ssel = None
    ntot = None
    ncol = None
    for fn in files:
        with gsd.hoomd.open(fn, mode='r') as t:
            for fr in t:
                step = int(fr.configuration.step)
                if step in seen:
                    continue
                seen.add(step)
                if cmask is None:
                    tid = np.asarray(fr.particles.typeid)
                    cmask = tid == colloid_typeid
                    ntot = int(len(tid))
                    ncol = int(cmask.sum())
                    sidx = np.flatnonzero(~cmask)
                    rng = np.random.default_rng(seed)
                    ssel = (rng.choice(sidx, size=min(n_solvent_sample, len(sidx)),
                                       replace=False)
                            if len(sidx) else np.array([], dtype=int))
                    ssel.sort()
                pos = np.asarray(fr.particles.position, dtype=np.float64)
                im = fr.particles.image
                im = (np.zeros_like(pos) if im is None
                      else np.asarray(im, dtype=np.float64))
                steps.append(step)
                cpos.append(pos[cmask])
                cimg.append(im[cmask])
                spos.append(pos[ssel])
                simg.append(im[ssel])
                boxes.append(np.asarray(fr.configuration.box[:3], dtype=np.float64))
                d = {}
                if fr.log:
                    for k, v in fr.log.items():
                        if k in LOG_MAP:
                            arr = np.asarray(v).ravel()
                            d[LOG_MAP[k]] = float(arr[0]) if arr.size else float('nan')
                logs.append(d)
    order = np.argsort(steps)
    pick = lambda seq: [seq[i] for i in order]          # noqa: E731
    return (pick(steps), np.array(pick(cpos)), np.array(pick(cimg)),
            np.array(pick(spos)), np.array(pick(simg)), pick(logs),
            np.array(pick(boxes)), ntot, ncol)


def msd_block(pos, img, L, period, dt, label):
    nf = len(pos)
    if nf < 3 or pos.shape[1] == 0:
        return {'note': f'not enough data for {label} msd'}
    unw = np.stack([unwrap(pos[i], img[i], L) for i in range(nf)])
    msd = msd_all_origins(unw)
    frame_dt = period * dt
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
    return {
        'lag_time': lag.tolist(),
        'msd': msd.tolist(),
        'frame_dt': frame_dt,
        'n_particles': int(pos.shape[1]),
        'fit_window_time': [float(t_lo), float(t_hi)],
        'loglog_slope_late': slope_ll,
        'regime': regime,
        'D_effective': D_eff,
        'D_reported': (D_eff if regime == 'diffusive' else None),
        'msd_at_max_common_lag': float(msd[nfit]),
        'max_common_lag_time': float(t_hi),
    }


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
    p.add_argument('--colloid-typeid', type=int, default=1)
    p.add_argument('--expected-steps', type=int, default=0)
    p.add_argument('--stride', type=int, default=1, help='structure stride in frames')
    p.add_argument('--out', required=True)
    a = p.parse_args()

    steps, cpos, cimg, spos, simg, logs, boxes, ntot, ncol = load(
        a.gsd, colloid_typeid=a.colloid_typeid)
    nf = len(steps)
    if nf == 0:
        raise SystemExit('no frames read -- nothing to analyse')
    L = boxes[0]

    # ---------------- gsd_health ----------------
    span = steps[-1] - steps[0]
    expected = (a.expected_steps // a.period + 1) if a.expected_steps else (span // a.period + 1)
    has_nan = bool(not np.isfinite(cpos).all() or not np.isfinite(spos).all())
    dsteps = np.diff(steps) if nf > 1 else np.array([a.period])
    health = {
        'files': a.gsd,
        'n_frames': nf,
        'expected_frames': int(expected),
        'first_step': int(steps[0]),
        'last_step': int(steps[-1]),
        'write_period_nominal': a.period,
        'write_period_observed_unique': sorted(set(int(x) for x in dsteps)),
        'N_total': int(ntot),
        'N_colloid': int(ncol),
        'N_solvent': int(ntot - ncol),
        'box_L': L.tolist(),
        'box_L_in_colloid_diameters': float(L[0] / (2 * a.R)),
        'has_nan': has_nan,
        'frames_missing': int(expected) - nf,
        'verdict': ('OK' if (not has_nan and nf >= expected) else
                    ('NaN_PRESENT' if has_nan else 'FEWER_FRAMES_THAN_EXPECTED')),
    }

    # ---------------- log_analysis ----------------
    series = {k: [logs[i].get(k, float('nan')) for i in range(nf)] for k in SERIES_KEYS}
    arr = {k: np.array(v, dtype=float) for k, v in series.items()}
    kT_arr = arr['kinetic_temperature']
    pe_arr = arr['potential_energy']
    q = max(1, nf // 4)
    pe_late = float(np.nanmean(pe_arr[-q:]))
    pe_mid = float(np.nanmean(pe_arr[nf // 2 - q // 2: nf // 2 + q // 2 + 1]))
    if abs(pe_mid) < 1e-12 and abs(pe_late) < 1e-12:
        pe_trend = 'identically_zero'
    else:
        rel = (pe_late - pe_mid) / max(abs(pe_mid), 1e-12)
        pe_trend = ('still_falling' if rel < -0.01 else
                    'flat' if abs(rel) <= 0.01 else 'rising')
    kT_mean = float(np.nanmean(kT_arr))
    kTc_mean = float(np.nanmean(arr['kinetic_temperature_colloid']))
    kTs_mean = float(np.nanmean(arr['kinetic_temperature_solvent']))
    logan = {
        'steps': [int(s) for s in steps],
        'time': [float(s * a.dt) for s in steps],
        **{k: arr[k].tolist() for k in SERIES_KEYS},
        'kinetic_temperature_mean': kT_mean,
        'kinetic_temperature_std': float(np.nanstd(kT_arr)),
        'kinetic_temperature_colloid_mean': kTc_mean,
        'kinetic_temperature_colloid_std': float(np.nanstd(arr['kinetic_temperature_colloid'])),
        'kinetic_temperature_solvent_mean': kTs_mean,
        'kT_target': a.kT,
        'kT_drift_vs_target_fraction': float((kT_mean - a.kT) / a.kT),
        'kT_colloid_drift_vs_target_fraction': float((kTc_mean - a.kT) / a.kT),
        'potential_energy_mean': float(np.nanmean(pe_arr)),
        'potential_energy_final': float(pe_arr[-1]),
        'potential_energy_late_mean': pe_late,
        'potential_energy_mid_mean': pe_mid,
        'potential_energy_trend': pe_trend,
        'pressure_mean': float(np.nanmean(arr['pressure'])),
        'tps': float(np.nanmean(arr['tps'][1:])) if nf > 1 else float(arr['tps'][0]),
        'verdict': ('OK' if abs((kT_mean - a.kT) / a.kT) < 0.25 else 'THERMOSTAT_SUSPECT'),
    }

    # ---------------- structure (COLLOIDS ONLY) ----------------
    idx = list(range(0, nf, a.stride))
    if idx[-1] != nf - 1:
        idx.append(nf - 1)
    st = {'frame_index': [], 'step': [], 'n_clusters': [],
          'largest_cluster_fraction': [], 'largest_cluster_size': [],
          'mean_coordination': [], 'percolates_x': [], 'percolates_y': [],
          'percolates_z': [], 'n_percolating_directions': [],
          'n_overlapping_pairs': [], 'max_interpenetration': []}
    for i in idx:
        r = frame_structure(cpos[i], L, R=a.R, bond_gap=a.bond_gap,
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
    n_dens_colloid = float(ncol / (L[0] * L[1] * L[2]))
    st['bond_cutoff'] = r_bond
    st['colloid_number_density'] = n_dens_colloid
    st['Z_random_expectation'] = float(n_dens_colloid * (4.0 / 3.0) * np.pi * r_bond ** 3)

    firsts = {}
    for level in (1, 2, 3):
        hit = [s for s, nd in zip(st['step'], st['n_percolating_directions']) if nd >= level]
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
    st['longest_3d_run_start_step'] = int(st['step'][best_start]) if best_start is not None else None
    st['final_3d_run_frames'] = int(cur)
    st['sustained_3d_10frames'] = bool(best_len >= 10)
    st['sustained_3d_start_step'] = (int(st['step'][best_start]) if best_len >= 10 else None)
    qq = max(2, len(idx) // 4)
    lccf = np.array(st['largest_cluster_fraction'])
    ncl = np.array(st['n_clusters'], dtype=float)
    zz = np.array(st['mean_coordination'])
    st['last_quarter_lccf_mean'] = float(lccf[-qq:].mean())
    st['last_quarter_lccf_std'] = float(lccf[-qq:].std())
    st['last_quarter_nclusters_mean'] = float(ncl[-qq:].mean())
    st['last_quarter_nclusters_std'] = float(ncl[-qq:].std())
    st['last_quarter_Z_mean'] = float(zz[-qq:].mean())
    st['last_quarter_Z_std'] = float(zz[-qq:].std())
    st['total_overlapping_pairs_max'] = int(np.max(st['n_overlapping_pairs']))
    st['max_interpenetration_overall'] = float(np.max(st['max_interpenetration']))

    # ---------------- msd ----------------
    msd_col = msd_block(cpos, cimg, L, a.period, a.dt, 'colloid')
    msd_sol = msd_block(spos, simg, L, a.period, a.dt, 'solvent')

    out = {
        'label': a.label,
        'params': {'dt': a.dt, 'period': a.period, 'R': a.R, 'kT': a.kT,
                   'bond_gap': a.bond_gap, 'overlap_tol': a.overlap_tol,
                   'bond_cutoff': r_bond, 'colloid_typeid': a.colloid_typeid},
        'gsd_health': health,
        'log_analysis': logan,
        'structure': st,
        'msd': msd_col,
        'msd_solvent': msd_sol,
    }
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    with open(a.out, 'w') as f:
        json.dump(out, f)

    # ---------------- human-readable report ----------------
    print(f'================ {a.label} ================')
    print('--- gsd_health ---')
    for k in ['n_frames', 'expected_frames', 'first_step', 'last_step', 'has_nan',
              'N_total', 'N_colloid', 'N_solvent', 'box_L_in_colloid_diameters',
              'verdict']:
        print(f'  {k:<32s} {health[k]}')
    print('--- log_analysis ---')
    for k in ['kinetic_temperature_mean', 'kinetic_temperature_std',
              'kinetic_temperature_colloid_mean', 'kinetic_temperature_solvent_mean',
              'kT_target', 'kT_drift_vs_target_fraction',
              'kT_colloid_drift_vs_target_fraction', 'potential_energy_final',
              'potential_energy_trend', 'pressure_mean', 'tps', 'verdict']:
        print(f'  {k:<32s} {logan[k]}')
    print('--- structure, COLLOIDS ONLY (final frame) ---')
    ff = st['final_frame']
    for k in ['largest_cluster_fraction', 'n_clusters', 'mean_coordination',
              'percolates_xyz', 'n_overlapping_pairs', 'max_interpenetration']:
        print(f'  {k:<32s} {ff[k]}')
    print(f'  {"Z_random_expectation":<32s} {st["Z_random_expectation"]:.4f}')
    print(f'  {"bond_cutoff":<32s} {r_bond}')
    print('--- percolation history ---')
    for k in ['first_step_perc_1d', 'first_step_perc_2d', 'first_step_perc_3d',
              'longest_3d_run_frames', 'longest_3d_run_start_step',
              'sustained_3d_10frames', 'sustained_3d_start_step',
              'last_quarter_lccf_mean', 'last_quarter_lccf_std',
              'last_quarter_nclusters_mean', 'last_quarter_nclusters_std',
              'last_quarter_Z_mean', 'max_interpenetration_overall']:
        print(f'  {k:<32s} {st[k]}')
    print('--- msd (colloids) ---')
    for k in ['loglog_slope_late', 'regime', 'D_effective', 'D_reported',
              'fit_window_time', 'msd_at_max_common_lag']:
        print(f'  {k:<32s} {msd_col.get(k)}')
    print('--- msd (solvent subsample) ---')
    for k in ['n_particles', 'loglog_slope_late', 'regime', 'D_effective']:
        print(f'  {k:<32s} {msd_sol.get(k)}')
    print(f'\nwrote {a.out}')


if __name__ == '__main__':
    main()
