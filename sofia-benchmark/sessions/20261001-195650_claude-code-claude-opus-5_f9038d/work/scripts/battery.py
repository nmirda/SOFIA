#!/usr/bin/env python
"""The identical diagnostic battery, applied to ONE trajectory directory.

Usage:  python battery.py --dir <n> [--out outputs/file-<n>.json]

One script, one directory argument, run as eleven separate cluster jobs, so
every file is measured by byte-identical code and the numbers are comparable.
Everything here is derived from the GSD files alone.

Battery
  1 gsd_health   frames, step range, write period + uniformity, N, types, box,
                 stored diameters, NaN/inf sweep over EVERY frame, and -- the
                 part a naive reader misses -- whether each per-particle chunk
                 is genuinely written per frame or silently inherited from
                 frame 0 by GSD's default-value fallback.
  2 thermo       logged kT / PE / pressure / TPS series, plus the per-TYPE
                 kinetic temperature recomputed from the stored velocities and
                 masses (the file logs only the total), total momentum, and a
                 Maxwell-Boltzmann kurtosis check on the velocities.
  3 structure    colloids only: coordination, clusters, largest-cluster
                 fraction, winding percolation, overlapping pairs, per frame.
  4 dynamics     colloid MSD, image-flag unwrapped, COM drift removed, late
                 window = last quarter, all origins in window, log-spaced
                 lags, log-log slope over the last decade, plateau in R^2.
  5 g(r)         colloid-colloid and colloid-solvent at the final frame, plus
                 solvent-solvent: the DPD soft repulsion is what sets the
                 solvent structure, so it is a direct read on the conservative
                 amplitude A0.
  6 solvent      per-frame solvent crowding series (closest approach and the
                 number of near-coincident pairs on a fixed subsample). Added
                 because the solvent, not the colloids, is where a conservative
                 force error shows up first, and it needs to be time-resolved
                 to tell "broken from the start" from "went bad later".
  7 extras       S(q), density fluctuation, Torquato pore size, per-axis
                 density profile, largest-cluster Rg.

Conventions (pinned so the eleven are comparable; restated in every report)
  * colloid = type 'B' (minority, 105 of 5377), solvent = type 'A'
  * R = 1.0 for ALL files.  Nine of eleven store colloid diameter 2.0, and in
    EVERY file the colloid mass is 12.566 = (pi/6) d^3 rho with d = 2, rho = 3.
    Using each file's own stored diameter instead would make the structural
    numbers incomparable, which is the one thing a cohort analysis must not
    do.  Where a file stores something else the report says so, and the
    structure is ALSO recomputed at that file's own stored radius.
  * bond cutoff = contact gap 2R + 0.1 = 2.1   (NOT 2R + r_cut)
  * overlap = pair separation < 2R - 0.01 = 1.99
  * percolation = winding test (cluster reaches its own periodic image)
  * g(r): r in [0, 6R), bin 0.1, normalised at the COLLOID number density
  * MSD late window = last quarter (catalogue). Where a file is too short for
    the last quarter to span three log-spaced lags, the last HALF is used and
    the report says which window produced the quoted slope.
"""
import argparse
import json
import os

import numpy as np
import gsd.fl

import colloid_core as cc

ROOT = '/projects/props/Narges/agent-benchmark/gsd_analysis'

PER_PARTICLE = ['particles/position', 'particles/velocity', 'particles/image',
                'particles/typeid', 'particles/diameter', 'particles/mass',
                'particles/N']
LOGS = {
    'kinetic_temperature': 'log/md/compute/ThermodynamicQuantities/kinetic_temperature',
    'potential_energy': 'log/md/compute/ThermodynamicQuantities/potential_energy',
    'pressure_tensor': 'log/md/compute/ThermodynamicQuantities/pressure_tensor',
    'virial_ind_tensor': 'log/md/compute/ThermodynamicQuantities/virial_ind_tensor',
    'tps': 'log/Simulation/tps',
}

R_COLLOID = 1.0
BOND_GAP = 0.1
OVERLAP_TOL = 0.01
GOFR_RMAX = 6.0 * R_COLLOID
GOFR_DR = 0.1
COHORT_FRAMES = 151          # the mode of the cohort, used only to flag "short"


class Traj:
    """GSD reader that reports whether a chunk was REALLY in the frame.

    GSD omits chunks whose value has not changed since frame 0, and readers
    fall back to frame 0.  That is correct for static data such as typeid and
    catastrophically misleading for position: a writer configured without
    dynamic=['property'] produces a file in which every frame silently returns
    frame 0's coordinates, and a naive analysis then reports a perfectly
    frozen, zero-MSD trajectory instead of an unusable file.
    """

    def __init__(self, path):
        self.path = path
        self.f = gsd.fl.open(name=path, mode='r')
        self.nframes = int(self.f.nframes)

    def close(self):
        self.f.close()

    def present(self, i, name):
        return bool(self.f.chunk_exists(frame=i, name=name))

    def arr(self, i, name, dtype=np.float64):
        if self.f.chunk_exists(frame=i, name=name):
            return np.asarray(self.f.read_chunk(frame=i, name=name), dtype=dtype)
        if i != 0 and self.f.chunk_exists(frame=0, name=name):
            return np.asarray(self.f.read_chunk(frame=0, name=name), dtype=dtype)
        return None

    def step(self, i):
        a = self.arr(i, 'configuration/step', np.int64)
        return int(a.ravel()[0]) if a is not None else 0

    def box(self, i=0):
        return self.arr(i, 'configuration/box').ravel()[:3]


# ------------------------------------------------------------ 1 gsd_health
def gsd_health(t):
    nf = t.nframes
    steps = np.array([t.step(i) for i in range(nf)], dtype=np.int64)
    d = np.diff(steps)

    presence = {}
    for name in PER_PARTICLE + list(LOGS.values()):
        flags = [t.present(i, name) for i in range(nf)]
        presence[name] = {
            'n_frames_present': int(sum(flags)),
            'written_every_frame': bool(all(flags)),
            'in_frame0': bool(flags[0]),
            'inherited_from_frame0': bool(flags[0] and not all(flags)),
        }
    pos_static = not presence['particles/position']['written_every_frame']

    types = [bytes(r).split(b'\x00')[0].decode()
             for r in t.arr(0, 'particles/types', np.uint8)]
    tid = t.arr(0, 'particles/typeid', np.int64).ravel()
    dia = t.arr(0, 'particles/diameter').ravel()
    mas = t.arr(0, 'particles/mass').ravel()
    box = t.box(0)
    V = float(np.prod(box))

    bad_pos, bad_vel, nan_first = [], [], None
    n_equal_f0 = 0
    p0 = t.arr(0, 'particles/position')
    pmax = 0.0
    for i in range(nf):
        p = t.arr(i, 'particles/position')
        v = t.arr(i, 'particles/velocity')
        if p is not None and not np.isfinite(p).all():
            bad_pos.append(i)
            nan_first = nan_first if nan_first is not None else int(steps[i])
        if v is not None and not np.isfinite(v).all():
            bad_vel.append(i)
            nan_first = nan_first if nan_first is not None else int(steps[i])
        if p is not None and i > 0 and np.array_equal(p, p0):
            n_equal_f0 += 1
        if p is not None and np.isfinite(p).all():
            pmax = max(pmax, float(np.abs(p).max()))

    tcount = {types[k]: int((tid == k).sum()) for k in range(len(types))}
    dia_by_type, mass_by_type, phi_by_type, mass_implied_d = {}, {}, {}, {}
    for k, ty in enumerate(types):
        m = tid == k
        if m.sum():
            dia_by_type[ty] = [float(dia[m].min()), float(dia[m].max())]
            mass_by_type[ty] = [float(mas[m].min()), float(mas[m].max())]
            phi_by_type[ty] = float((np.pi / 6.0 * dia[m] ** 3).sum() / V)
            # the diameter implied by the mass at the solvent number density
            # rho = 3 that this cohort uses: m = (pi/6) d^3 rho
            mass_implied_d[ty] = float((6.0 * mas[m][0] / (np.pi * 3.0)) ** (1.0 / 3.0))

    return {
        'n_frames': nf,
        'cohort_mode_frames': COHORT_FRAMES,
        'first_step': int(steps[0]),
        'last_step': int(steps[-1]),
        'write_period': int(d[0]) if len(d) else None,
        'write_period_uniform': bool(len(d) and np.all(d == d[0])),
        'write_periods_seen': sorted(int(x) for x in set(d)),
        'steps_strictly_increasing': bool(len(d) == 0 or np.all(d > 0)),
        'N': int(len(tid)),
        'types': types,
        'type_counts': tcount,
        'box_Lxyz': box.tolist(),
        'box_volume': V,
        'box_L_in_colloid_diameters': float(box[0] / (2.0 * R_COLLOID)),
        'diameter_by_type': dia_by_type,
        'mass_by_type': mass_by_type,
        'diameter_implied_by_mass': mass_implied_d,
        'phi_from_stored_diameters': phi_by_type,
        'chunk_presence': presence,
        'positions_static_frame0_only': bool(pos_static),
        'n_frames_positions_equal_frame0': int(n_equal_f0),
        'has_nan_or_inf': bool(bad_pos or bad_vel),
        'nan_frames_position': bad_pos[:20],
        'nan_frames_velocity': bad_vel[:20],
        'first_nonfinite_step': nan_first,
        'max_abs_position': pmax,
        'positions_inside_box': bool(pmax <= box.max() / 2.0 + 1e-3),
        'verdict': ('nonfinite_values' if (bad_pos or bad_vel) else
                    'positions_not_written_per_frame' if pos_static else
                    'short_stopped_early' if nf < COHORT_FRAMES else 'complete'),
    }


# ---------------------------------------------------------------- 2 thermo
def _stats(a, tail_frac=0.5):
    a = np.asarray(a, dtype=np.float64).ravel()
    fin = np.isfinite(a)
    s = {'mean': float(a[fin].mean()), 'std': float(a[fin].std()),
         'first': float(a[0]), 'last': float(a[-1]),
         'min': float(a[fin].min()), 'max': float(a[fin].max()),
         'n_nonfinite': int((~fin).sum()), 'series': a.tolist()}
    k = max(2, int(len(a) * tail_frac))
    x = np.arange(len(a), dtype=np.float64)[-k:]
    y = a[-k:]
    if np.isfinite(y).all() and len(x) > 2:
        p = np.polyfit(x, y, 1)
        s['tail_slope_per_frame'] = float(p[0])
        s['tail_relative_drift'] = (float(p[0] * k / abs(y.mean()))
                                    if abs(y.mean()) > 1e-12 else None)
    return s


def thermo(t, health):
    nf = t.nframes
    out = {}
    series = {}
    for key, name in LOGS.items():
        rows = [t.arr(i, name) for i in range(nf)]
        series[key] = np.array([r.ravel() for r in rows])

    kT = series['kinetic_temperature'].ravel()
    out['kinetic_temperature'] = _stats(kT)
    out['kT_target_inferred'] = 0.1
    out['kT_drift_vs_target'] = float(out['kinetic_temperature']['mean'] / 0.1 - 1.0)
    out['kT_last_vs_target'] = float(out['kinetic_temperature']['last'] / 0.1 - 1.0)

    pe = series['potential_energy'].ravel()
    out['potential_energy'] = _stats(pe)
    nB = health['type_counts'].get('B', 1)
    out['potential_energy_per_colloid'] = {
        'first': float(pe[0] / nB), 'last': float(pe[-1] / nB),
        'drop_from_first': float((pe[0] - pe[-1]) / nB),
    }

    pt = series['pressure_tensor']
    P = (pt[:, 0] + pt[:, 3] + pt[:, 5]) / 3.0   # HOOMD order xx,xy,xz,yy,yz,zz
    out['pressure'] = _stats(P)
    rho = health['N'] / health['box_volume']
    out['rho_total'] = float(rho)
    out['pressure_ideal_gas_rho_kT'] = float(rho * out['kinetic_temperature']['mean'])
    # Frame 0 is byte-identical across the whole cohort, so the frame-0 PE and
    # excess pressure are a direct fingerprint of the force-field parameters:
    # same configuration, different energy => different parameters.
    out['frame0_fingerprint'] = {
        'potential_energy': float(pe[0]),
        'pressure': float(P[0]),
        'excess_pressure': float(P[0] - rho * kT[0]),
        'kinetic_temperature': float(kT[0]),
    }
    out['pressure_tensor_offdiag_last'] = [float(pt[-1, 1]), float(pt[-1, 2]),
                                           float(pt[-1, 4])]
    out['tps'] = _stats(series['tps'].ravel())
    out['virial_ind_tensor_last'] = series['virial_ind_tensor'][-1].tolist()

    # ---- per-type kinetic temperature from velocities (file logs only total)
    tid = t.arr(0, 'particles/typeid', np.int64).ravel()
    mas = t.arr(0, 'particles/mass').ravel()
    types = health['types']
    per_type = {ty: [] for ty in types}
    vrms = {ty: [] for ty in types}
    kurt = {ty: [] for ty in types}
    total_T, mom = [], []
    for i in range(nf):
        v = t.arr(i, 'particles/velocity')
        if v is None or not np.isfinite(v).all():
            continue
        ke2 = mas[:, None] * v * v
        for k, ty in enumerate(types):
            m = tid == k
            if m.sum():
                # equipartition: <m v_a^2> = kT per Cartesian component
                per_type[ty].append(float(ke2[m].sum() / (3.0 * m.sum())))
                vrms[ty].append(float(np.sqrt((v[m] ** 2).sum(axis=1).mean())))
                x = (v[m] * np.sqrt(mas[m])[:, None]).ravel()
                kurt[ty].append(float((x ** 4).mean() / (x ** 2).mean() ** 2))
        total_T.append(float(ke2.sum() / (3.0 * len(tid))))
        p = (mas[:, None] * v).sum(axis=0)
        mom.append(float(np.sqrt((p * p).sum()) / mas.sum()))

    out['per_type_kinetic_temperature'] = {}
    for ty in types:
        a = np.array(per_type[ty])
        if len(a):
            out['per_type_kinetic_temperature'][ty] = {
                'mean': float(a.mean()), 'std': float(a.std()),
                'first': float(a[0]), 'last': float(a[-1]),
                'min': float(a.min()), 'max': float(a.max()),
                'series': a.tolist(),
            }
    tt = np.array(total_T)
    out['total_kinetic_temperature_from_velocities'] = {
        'mean': float(tt.mean()), 'last': float(tt[-1]),
        'note': '2KE/3N; HOOMD logs 2KE/(3N-3), hence a ~0.02% offset',
    }
    if len(types) == 2 and all(ty in out['per_type_kinetic_temperature'] for ty in types):
        a = out['per_type_kinetic_temperature'][types[0]]['mean']
        b = out['per_type_kinetic_temperature'][types[1]]['mean']
        out['equipartition_ratio_B_over_A'] = float(b / a) if a else None
        out['equipartition_violated'] = bool(abs(b / a - 1.0) > 0.15) if a else None
    out['velocity_rms_by_type'] = {ty: (float(np.mean(vrms[ty])) if vrms[ty] else None)
                                   for ty in types}
    # Maxwell-Boltzmann: kurtosis of each mass-scaled velocity component is 3
    out['velocity_kurtosis_by_type'] = {ty: (float(np.mean(kurt[ty])) if kurt[ty] else None)
                                        for ty in types}
    out['velocity_kurtosis_last_frame'] = {ty: (float(kurt[ty][-1]) if kurt[ty] else None)
                                           for ty in types}
    out['com_momentum_per_mass'] = {'mean': float(np.mean(mom)),
                                    'max': float(np.max(mom)),
                                    'series': mom}
    return out


# ------------------------------------------------------------- 3 structure
def structure(t, health, R=R_COLLOID, colloid_type='B'):
    types = health['types']
    k = types.index(colloid_type)
    tid = t.arr(0, 'particles/typeid', np.int64).ravel()
    sel = np.where(tid == k)[0]
    L = t.box(0)
    nf = t.nframes

    frames = list(range(nf)) if not health['positions_static_frame0_only'] else [0]
    rows = []
    for i in frames:
        p = t.arr(i, 'particles/position')
        s = cc.frame_structure(p[sel], L, R=R, bond_gap=BOND_GAP,
                               overlap_tol=OVERLAP_TOL)
        s['frame'], s['step'] = int(i), int(t.step(i))
        rows.append(s)

    def col(name):
        return [r[name] for r in rows]

    nper = [r['n_percolating_directions'] for r in rows]
    sustained_start, run = None, 0
    for idx, r in enumerate(rows):
        if r['n_percolating_directions'] == 3:
            run += 1
            if run >= 10 and sustained_start is None:
                sustained_start = int(rows[idx - 9]['step'])
        else:
            run = 0

    last = rows[-1]
    q = max(1, len(rows) // 4)
    return {
        'colloid_type': colloid_type,
        'n_colloids': int(len(sel)),
        'R_used': float(R),
        'bond_cutoff': float(2 * R + BOND_GAP),
        'overlap_threshold': float(2 * R - OVERLAP_TOL),
        'frames_analysed': len(rows),
        'only_frame0_real': bool(health['positions_static_frame0_only']),
        'series': {
            'frame': col('frame'), 'step': col('step'),
            'mean_coordination': col('mean_coordination'),
            'n_clusters': col('n_clusters'),
            'largest_cluster_fraction': col('largest_cluster_fraction'),
            'largest_cluster_Rg': col('largest_cluster_Rg'),
            'n_percolating_directions': nper,
            'n_overlapping_pairs': col('n_overlapping_pairs'),
            'max_interpenetration': col('max_interpenetration'),
            'min_pair_separation': col('min_pair_separation'),
        },
        'final': {kk: last[kk] for kk in
                  ('mean_coordination', 'n_clusters', 'largest_cluster_fraction',
                   'largest_cluster_Rg', 'percolates_xyz', 'n_percolating_directions',
                   'n_overlapping_pairs', 'max_interpenetration',
                   'min_pair_separation', 'cluster_sizes')},
        'late_quarter_means': {
            'mean_coordination': float(np.mean(col('mean_coordination')[-q:])),
            'n_clusters': float(np.mean(col('n_clusters')[-q:])),
            'largest_cluster_fraction': float(np.mean(col('largest_cluster_fraction')[-q:])),
            'n_overlapping_pairs': float(np.mean(col('n_overlapping_pairs')[-q:])),
        },
        'overlap_total_pairs_all_frames': int(np.sum(col('n_overlapping_pairs'))),
        'overlap_ever': bool(np.sum(col('n_overlapping_pairs')) > 0),
        'max_interpenetration_any_frame': float(np.max(col('max_interpenetration'))),
        'min_pair_separation_any_frame': float(np.nanmin(col('min_pair_separation'))),
        'sustained_3d_percolation_start_step': sustained_start,
        'ever_percolated_3d': bool(any(n == 3 for n in nper)),
        'max_percolating_directions': int(max(nper)),
    }


# -------------------------------------------------------------- 4 dynamics
def _msd_block(win, period, min_points=4):
    """MSD of one window, with the lag budget relaxed if the window is short.

    lag_frac 4 is the convention (longest lag still averages over ~3/4 of the
    window as origins). A 51-frame file leaves only 12 frames in its last
    quarter, which yields 2 lags and no fittable slope, so the budget is
    relaxed and the actual choice is recorded.
    """
    for lag_frac in (4, 2):
        lags, msd = cc.msd_window(win, remove_com=True, lag_frac=lag_frac)
        if len(lags) >= min_points or lag_frac == 2:
            slope, _, nfit = cc.loglog_slope_last_decade(lags, msd, dt_per_frame=period)
            lags_n, msd_n = cc.msd_window(win, remove_com=False, lag_frac=lag_frac)
            slope_n, _, _ = cc.loglog_slope_last_decade(lags_n, msd_n, dt_per_frame=period)
            return {
                'lag_frac_used': lag_frac,
                'lags_frames': lags.tolist(), 'lag_steps': (lags * period).tolist(),
                'msd': msd.tolist(), 'msd_in_R2': (msd / R_COLLOID ** 2).tolist(),
                'loglog_slope_late': slope, 'n_points_in_fit': nfit,
                'n_lags': int(len(lags)),
                'regime': cc.classify_slope(slope),
                'plateau_msd_in_R2': float(msd[-1] / R_COLLOID ** 2),
                'rms_displacement_in_R_at_longest_lag': float(np.sqrt(msd[-1]) / R_COLLOID),
                'loglog_slope_no_com_removal': slope_n,
            }


def dynamics(t, health, colloid_type='B'):
    types = health['types']
    k = types.index(colloid_type)
    tid = t.arr(0, 'particles/typeid', np.int64).ravel()
    sel = np.where(tid == k)[0]
    L = t.box(0)
    nf = t.nframes
    period = health['write_period'] or 1

    img_ok = health['chunk_presence']['particles/image']['written_every_frame']
    pos_ok = health['chunk_presence']['particles/position']['written_every_frame']
    out = {'colloid_type': colloid_type, 'n_colloids': int(len(sel)),
           'image_flags_per_frame': bool(img_ok),
           'positions_per_frame': bool(pos_ok)}

    # Image-flag excursion still works when positions are frozen: it counts box
    # crossings. A crude transport proxy, NOT an MSD.
    if img_ok:
        im0 = t.arr(0, 'particles/image')[sel]
        imL = t.arr(nf - 1, 'particles/image')[sel]
        dim = np.abs(imL - im0)
        out['image_flag_excursion'] = {
            'mean_abs_delta_per_axis': dim.mean(axis=0).tolist(),
            'max_abs_delta': float(dim.max()),
            'n_colloids_that_never_crossed': int((dim.sum(axis=1) == 0).sum()),
            'implied_min_net_displacement_in_R':
                float((dim.sum(axis=1) > 0).mean() * L[0] / R_COLLOID),
        }

    if not (img_ok and pos_ok):
        out['msd_available'] = False
        out['reason'] = ('particles/position is written only in frame 0, so no '
                         'single-particle displacement can be measured from '
                         'this file' if not pos_ok else
                         'particles/image missing, cannot unwrap')
        return out

    traj = np.empty((nf, len(sel), 3))
    for i in range(nf):
        traj[i] = cc.unwrap(t.arr(i, 'particles/position')[sel],
                            t.arr(i, 'particles/image')[sel], L)
    out['msd_available'] = True

    windows = {}
    for tag, frac in (('last_quarter', 4), ('last_half', 2), ('whole_run', 1)):
        i0 = 0 if frac == 1 else nf - max(4, nf // frac)
        blk = _msd_block(traj[i0:], period)
        blk['first_frame'], blk['last_frame'] = int(i0), int(nf - 1)
        blk['first_step'], blk['last_step'] = int(t.step(i0)), int(t.step(nf - 1))
        blk['n_frames'] = int(nf - i0)
        windows[tag] = blk
    out['msd_windows'] = windows
    primary = ('last_quarter' if windows['last_quarter']['n_points_in_fit'] >= 3
               else 'last_half')
    out['primary_window'] = primary
    out['loglog_slope_late'] = windows[primary]['loglog_slope_late']
    out['regime'] = windows[primary]['regime']
    out['plateau_msd_in_R2'] = windows[primary]['plateau_msd_in_R2']

    com = traj.mean(axis=1)
    out['com_drift'] = {
        'total_displacement_in_R': float(np.sqrt(((com[-1] - com[0]) ** 2).sum())
                                         / R_COLLOID),
    }

    # solvent MSD, judged separately (catalogue)
    ksol = 0 if types[0] != colloid_type else 1
    sub = np.where(tid == ksol)[0][::10]
    straj = np.empty((nf, len(sub), 3))
    for i in range(nf):
        straj[i] = cc.unwrap(t.arr(i, 'particles/position')[sub],
                             t.arr(i, 'particles/image')[sub], L)
    i0 = nf - max(4, nf // 4)
    sblk = _msd_block(straj[i0:], period)
    sblk['type'] = types[ksol]
    sblk['n_sampled'] = int(len(sub))
    sblk['D_from_longest_lag'] = float(sblk['msd'][-1] /
                                       (6.0 * sblk['lag_steps'][-1]))
    out['solvent_late_window_msd'] = sblk
    return out


# -------------------------------------------------------- 6 solvent health
def solvent_health(t, health, colloid_type='B', nsub=700):
    """Time-resolved solvent crowding on a FIXED subsample.

    The conservative DPD force acts on the solvent, which outnumbers the
    colloids 50:1, so a conservative-force error shows up in the solvent long
    before it shows in the colloid network. Tracking the closest approach per
    frame separates "pathological from the first written frame" from "went bad
    at step X", which is exactly the distinction the per-file verdicts need.
    """
    types = health['types']
    kc = types.index(colloid_type)
    tid = t.arr(0, 'particles/typeid', np.int64).ravel()
    ssel = np.where(tid != kc)[0]
    rng = np.random.default_rng(7)
    sub = np.sort(rng.choice(ssel, size=min(nsub, len(ssel)), replace=False))
    L = t.box(0)
    nf = t.nframes
    frames = list(range(nf)) if not health['positions_static_frame0_only'] else [0]

    steps, minsep, n_close, n_vclose, rgs = [], [], [], [], []
    for i in frames:
        p = t.arr(i, 'particles/position')[sub]
        r = cc.all_pair_distances(p, L)
        steps.append(int(t.step(i)))
        minsep.append(float(r.min()))
        n_close.append(int((r < 0.3).sum()))
        n_vclose.append(int((r < 0.05).sum()))
        d = p - p.mean(axis=0)
        rgs.append(float(np.sqrt((d * d).sum(axis=1).mean())))

    npair = len(sub) * (len(sub) - 1) / 2.0
    return {
        'n_sampled': int(len(sub)), 'n_pairs': int(npair),
        'steps': steps,
        'min_separation': minsep,
        'n_pairs_below_0.3': n_close,
        'n_pairs_below_0.05': n_vclose,
        'frac_pairs_below_0.3': [c / npair for c in n_close],
        'radius_of_gyration': rgs,
        'min_separation_first': minsep[0], 'min_separation_last': minsep[-1],
        'frac_below_0.3_first': n_close[0] / npair,
        'frac_below_0.3_last': n_close[-1] / npair,
        'rg_first': rgs[0], 'rg_last': rgs[-1],
        # a uniformly filled cube of side L has Rg = L*sqrt(3/12) = L*0.5
        'rg_uniform_reference': float(L[0] * np.sqrt(3.0 / 12.0)),
        'collapsed': bool(rgs[-1] < 0.8 * float(L[0] * np.sqrt(3.0 / 12.0))),
    }


# ------------------------------------------------------- 5 g(r)  7 extras
def final_frame_analyses(t, health, colloid_type='B', R=R_COLLOID):
    types = health['types']
    kc = types.index(colloid_type)
    tid = t.arr(0, 'particles/typeid', np.int64).ravel()
    csel = np.where(tid == kc)[0]
    ssel = np.where(tid != kc)[0]
    L = t.box(0)
    V = float(np.prod(L))
    i = t.nframes - 1 if not health['positions_static_frame0_only'] else 0
    pos = t.arr(i, 'particles/position')
    cpos, spos = pos[csel], pos[ssel]
    out = {'frame': int(i), 'step': int(t.step(i)),
           'half_box': float(L.min() / 2.0),
           'gofr_valid_to': float(min(GOFR_RMAX, L.min() / 2.0))}

    rcc = cc.all_pair_distances(cpos, L)
    r, g, h = cc.gofr(rcc, len(cpos), len(cpos), V, GOFR_RMAX, GOFR_DR, True)
    pk = int(np.argmax(g)) if len(g) else 0
    contact = (r >= 2 * R - 0.15) & (r <= 2 * R + 0.35)
    out['gofr_colloid_colloid'] = {
        'r': r.tolist(), 'g': g.tolist(), 'counts': h.tolist(),
        'rmax': GOFR_RMAX, 'dr': GOFR_DR,
        'first_peak_r': float(r[pk]), 'first_peak_height': float(g[pk]),
        'contact_peak_coordination': float((g[contact] * 4 * np.pi * r[contact] ** 2
                                            * GOFR_DR).sum() * len(cpos) / V),
        'g_at_large_r': float(g[(r > 4.0) & (r < 6.0)].mean()),
        'n_pairs_below_2R': int((rcc < 2 * R).sum()),
        'min_separation': float(rcc.min()) if len(rcc) else None,
    }

    # colloid-solvent: a depleted or piled-up shell at the colloid surface means
    # the soft repulsion is mis-set. Physics check, not decoration.
    rcs = cc.cross_pair_distances(cpos, spos, L)
    r2, g2, _ = cc.gofr(rcs, len(cpos), len(spos), V, GOFR_RMAX, GOFR_DR, False)
    out['gofr_colloid_solvent'] = {
        'r': r2.tolist(), 'g': g2.tolist(),
        'first_peak_r': float(r2[int(np.argmax(g2))]),
        'first_peak_height': float(g2.max()),
        'g_inside_colloid_radius': float(g2[r2 < R].mean()),
        'n_pairs_inside_colloid_radius': int((rcs < R).sum()),
        'g_at_large_r': float(g2[(r2 > 4.0) & (r2 < 6.0)].mean()),
    }

    sub = ssel[::4]
    rss = cc.all_pair_distances(pos[sub], L)
    r3, g3, _ = cc.gofr(rss, len(sub), len(sub), V, 4.0, GOFR_DR, True)
    out['gofr_solvent_solvent'] = {
        'r': r3.tolist(), 'g': g3.tolist(), 'n_sampled': int(len(sub)),
        'g_at_r_0.05': float(g3[0]),
        'g_at_r_0.55': float(g3[np.argmin(np.abs(r3 - 0.55))]),
        'first_peak_r': float(r3[int(np.argmax(g3))]),
        'first_peak_height': float(g3.max()),
        'min_separation': float(rss.min()) if len(rss) else None,
        'frac_pairs_below_0.3': float((rss < 0.3).mean()),
    }

    q, S, nsh = cc.structure_factor(cpos, L, qmax=10.0)
    lo = (q > 0) & (q < 3.0)
    out['structure_factor_colloid'] = {
        'q': q.tolist(), 'S': S.tolist(), 'n_in_shell': nsh.tolist(),
        'q_min': float(q.min()), 'dq': float(2 * np.pi / L[0]),
        'S_peak_q': float(q[lo][int(np.argmax(S[lo]))]) if lo.any() else None,
        'S_peak_value': float(S[lo].max()) if lo.any() else None,
        'S_at_qmin': float(S[int(np.argmin(q))]),
    }

    out['density_fluctuation_colloid'] = cc.density_fluctuation(cpos, L, R=R)
    out['pore_size_colloid'] = cc.pore_size_torquato(cpos, L, R=R, trials=300000)
    out['density_profile_colloid'] = cc.density_profile(cpos, L)
    out['density_profile_solvent'] = cc.density_profile(spos, L)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', required=True, help='trajectory directory, e.g. 7')
    ap.add_argument('--root', default=ROOT)
    ap.add_argument('--out', default='')
    a = ap.parse_args()

    path = os.path.join(a.root, str(a.dir), 'Gelation-DPD.gsd')
    out = {'file': str(a.dir), 'path': path,
           'conventions': {
               'R_colloid': R_COLLOID, 'bond_cutoff': 2 * R_COLLOID + BOND_GAP,
               'overlap_threshold': 2 * R_COLLOID - OVERLAP_TOL,
               'gofr_rmax': GOFR_RMAX, 'gofr_dr': GOFR_DR,
               'percolation': 'winding test',
               'msd_window': 'last quarter (fallback last half), all origins, '
                             'COM removed, log-spaced lags, slope over last decade',
           }}
    t = Traj(path)
    try:
        print(f'[{a.dir}] gsd_health ...', flush=True)
        out['gsd_health'] = gsd_health(t)
        h = out['gsd_health']
        print(f"[{a.dir}]   {h['n_frames']} frames, verdict={h['verdict']}", flush=True)

        print(f'[{a.dir}] thermo ...', flush=True)
        out['thermo'] = thermo(t, h)

        colloid = 'B' if 'B' in h['types'] else h['types'][-1]
        print(f'[{a.dir}] structure ...', flush=True)
        out['structure'] = structure(t, h, R=R_COLLOID, colloid_type=colloid)

        own_d = h['diameter_by_type'].get(colloid, [2.0, 2.0])[0]
        if abs(own_d - 2.0 * R_COLLOID) > 1e-6:
            print(f'[{a.dir}] structure at own stored R={own_d / 2} ...', flush=True)
            out['structure_at_stored_radius'] = structure(
                t, h, R=own_d / 2.0, colloid_type=colloid)

        print(f'[{a.dir}] dynamics ...', flush=True)
        out['dynamics'] = dynamics(t, h, colloid_type=colloid)

        print(f'[{a.dir}] solvent health ...', flush=True)
        out['solvent_health'] = solvent_health(t, h, colloid_type=colloid)

        print(f'[{a.dir}] final-frame g(r), S(q), pores ...', flush=True)
        out['final_frame'] = final_frame_analyses(t, h, colloid_type=colloid)
    finally:
        t.close()

    dest = a.out or f'outputs/file-{a.dir}.json'
    os.makedirs(os.path.dirname(dest) or '.', exist_ok=True)
    with open(dest, 'w') as fh:
        json.dump(out, fh)
    print(f'[{a.dir}] wrote {dest}', flush=True)


if __name__ == '__main__':
    main()
