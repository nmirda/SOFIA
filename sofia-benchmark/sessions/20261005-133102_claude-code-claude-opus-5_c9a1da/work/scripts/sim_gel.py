#!/usr/bin/env python
"""Brownian-dynamics gelation of attractive colloids, run for a FIXED number of
steps with restart/chaining support.

Adapted (bd-arrest-matched) from sim_gel_BD_fixed_length_restartable with two
additions the matched-size task needs:

  * --live-every: the live structural summary is an O(N^2) pair list, which at
    N = 3000 costs ~0.4 s a frame.  Over 20,001 written frames that is two
    hours of GPU allocation spent on monitoring, so the summary is computed
    every --live-every written frames instead of every one.  The thermo
    columns are still written every frame.
  * the per-axis SLAB DENSITY PROFILE (20 slabs), reported as min/mean and the
    number of completely empty slabs.  The task requires this at every
    extension because a previous N = 500 run of this state point ended with an
    empty slab normal to one axis and never percolated in that direction; it
    has to be in the record as it happens, not discovered afterwards.

The stopping condition here is NOT percolation: the arrest decision is made
offline from the MSD, so this script's job is to produce a long, clean,
unwrappable trajectory and to die loudly if the integration goes bad.

Divergence guards (any of which abort and are recorded): non-finite positions,
kinetic temperature runaway, serious interpenetration.

The GSD is flushed every --flush-every written frames so the partial
trajectory can be analysed while the job is still running; that is what lets
the extension table be built as the run goes rather than only at the end.

Physics: Morse attraction (this build's Morse takes r0 = 2R and an extra
f_contact semi-hard contact force), overdamped Brownian integrator with
gamma = alpha * diameter, alpha = 3*pi*eta0.

particles/image MUST be in the dynamic list (it lives in the 'momentum'
category) or the MSD cannot be unwrapped afterwards.
"""
import argparse
import csv
import json
import math
import os
import sys

import numpy as np
import hoomd
import hoomd.md

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from colloid_analysis import percolation_directions, slab_profile  # noqa: E402
from gsdflush import safe_flush  # noqa: E402


def _f(getter):
    """Read a HOOMD loggable safely.

    Before the first step these properties do not return None -- accessing them
    RAISES hoomd.error.DataAccessError -- so the access itself has to happen
    inside the try block, which is why this takes a callable.
    """
    try:
        return float(getter())
    except Exception:
        return float('nan')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input', default='outputs/Equilibrated-frame.gsd')
    p.add_argument('--frame', type=int, default=-1)
    p.add_argument('--out', default='outputs/Gelation-BD-part00.gsd')
    p.add_argument('--live-csv', default='outputs/gel-live-part00.csv')
    p.add_argument('--steps', type=int, default=100000000)
    p.add_argument('--period', type=int, default=10000)
    p.add_argument('--live-every', type=int, default=1,
                   help='compute the O(N^2) structural summary every N written frames')
    p.add_argument('--flush-every', type=int, default=10,
                   help='flush the GSD every N written frames')
    p.add_argument('--nslab', type=int, default=20)
    p.add_argument('--kT', type=float, default=0.1)
    p.add_argument('--D0_kT', type=float, default=20.0)
    p.add_argument('--kappa', type=float, default=30.0)
    p.add_argument('--dt', type=float, default=1e-3)
    p.add_argument('--R', type=float, default=1.0)
    p.add_argument('--r_c', type=float, default=1.0)
    p.add_argument('--f_contact', type=float, default=100.0)
    p.add_argument('--eta0', type=float, default=1.0)
    p.add_argument('--bond-gap', type=float, default=0.1)
    p.add_argument('--interp-abort', type=float, default=0.5)
    p.add_argument('--kT-runaway-factor', type=float, default=5.0)
    p.add_argument('--seed', type=int, default=101)
    p.add_argument('--reset-timestep', action='store_true',
                   help='start the gelation clock at 0 (first chunk only)')
    p.add_argument('--device', default='gpu', choices=['gpu', 'cpu'])
    a = p.parse_args()

    D0 = a.D0_kT * a.kT
    alpha_drag = 3.0 * math.pi * a.eta0
    r_cut_total = a.r_c + 2.0 * a.R
    r_bond = 2.0 * a.R + a.bond_gap

    if a.r_c < 3.0 / a.kappa:
        print('WARNING: r_c is smaller than the range of attraction 3/kappa')

    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)

    print('=== BD gelation (attraction ON), fixed-length chunk ===')
    print(f'input            : {a.input} (frame {a.frame})')
    print(f'output           : {a.out}')
    print(f'live csv         : {a.live_csv}')
    print(f'steps this chunk : {a.steps}, write period {a.period}')
    print(f'live-every       : {a.live_every} written frames')
    print(f'kT               : {a.kT}')
    print(f'D0               : {D0} ({a.D0_kT} kT)')
    print(f'kappa (alpha)    : {a.kappa}')
    print(f'dt               : {a.dt}')
    print(f'r0 = 2R          : {2.0 * a.R}')
    print(f'r_cut total      : {r_cut_total}')
    print(f'f_contact        : {a.f_contact}')
    print(f'peak Morse force : {a.kappa * D0 / 2.0} (vs f_contact {a.f_contact})')
    print(f'bond cutoff      : {r_bond} (contact gap)')
    print(f'seed             : {a.seed}')
    print(flush=True)

    device = hoomd.device.GPU() if a.device == 'gpu' else hoomd.device.CPU()
    sim = hoomd.Simulation(device=device, seed=a.seed)
    if a.reset_timestep:
        sim.timestep = 0        # must be set BEFORE the state exists
    sim.create_state_from_gsd(filename=a.input, frame=a.frame)
    step0 = int(sim.timestep)
    print(f'gelation clock starts at timestep {step0}', flush=True)

    all_ = hoomd.filter.Type(['A'])

    nl = hoomd.md.nlist.Tree(buffer=0.05)
    morse = hoomd.md.pair.Morse(nlist=nl, default_r_cut=r_cut_total)
    morse.params[('A', 'A')] = dict(D0=D0, alpha=a.kappa, r0=(2.0 * a.R),
                                    f_contact=a.f_contact)
    morse.r_cut[('A', 'A')] = r_cut_total

    brownian = hoomd.md.methods.Brownian(filter=all_, kT=a.kT, alpha=alpha_drag)
    integrator = hoomd.md.Integrator(dt=a.dt, forces=[morse], methods=[brownian])
    sim.operations.integrator = integrator

    logger = hoomd.logging.Logger()
    thermo = hoomd.md.compute.ThermodynamicQuantities(filter=all_)
    sim.operations.computes.append(thermo)
    logger.add(thermo, quantities=['kinetic_temperature', 'potential_energy',
                                   'kinetic_energy', 'pressure', 'pressure_tensor'])
    logger.add(sim, quantities=['tps', 'timestep'])

    gsd_writer = hoomd.write.GSD(trigger=hoomd.trigger.Periodic(a.period),
                                 filename=a.out, filter=all_, mode='wb',
                                 dynamic=['property', 'momentum', 'attribute'])
    gsd_writer.write_diameter = True
    gsd_writer.logger = logger
    sim.operations.writers.append(gsd_writer)

    box = sim.state.box
    L = np.array([box.Lx, box.Ly, box.Lz])

    csv_f = open(a.live_csv, 'w', newline='')
    wr = csv.writer(csv_f)
    wr.writerow(['step', 'n_perc_dirs', 'perc_x', 'perc_y', 'perc_z',
                 'largest_cluster_fraction', 'n_clusters', 'mean_coordination',
                 'min_pair_sep', 'kinetic_temperature', 'potential_energy', 'tps',
                 'slab_minovermean_x', 'slab_minovermean_y', 'slab_minovermean_z',
                 'slab_empty_x', 'slab_empty_y', 'slab_empty_z'])

    status = 'completed'
    diverged_at = None
    diverged_what = None
    n_chunks = a.steps // a.period

    # k = 0 inspects the starting state (which the writer emits as this chunk's
    # frame 0 via write_at_start on the first sim.run); each later k advances
    # exactly one write period so live and written frames line up.
    for k in range(n_chunks + 1):
        if k > 0:
            sim.run(a.period, write_at_start=(k == 1))

        want_struct = (k % a.live_every == 0) or (k == n_chunks)
        kTm = _f(lambda: thermo.kinetic_temperature)
        pe = _f(lambda: thermo.potential_energy)
        tps = _f(lambda: sim.tps)
        step = int(sim.timestep)

        if not want_struct:
            wr.writerow([step, '', '', '', '', '', '', '', '',
                         f'{kTm:.6f}', f'{pe:.6f}', f'{tps:.1f}',
                         '', '', '', '', '', ''])
            if a.flush_every and k % a.flush_every == 0:
                safe_flush(gsd_writer)
            continue

        snap = sim.state.get_snapshot()
        pos = np.asarray(snap.particles.position, dtype=np.float64)

        if not np.isfinite(pos).all():
            diverged_what = 'non-finite particle positions'
            diverged_at = step
            status = 'diverged'
            wr.writerow([step, -1, '', '', '', '', '', '', '', kTm, pe, tps,
                         '', '', '', '', '', ''])
            break

        ndir, pxyz, lccf, nclust, rmin = percolation_directions(
            pos, L, R=a.R, bond_gap=a.bond_gap)
        # mean coordination with the same contact-gap cutoff
        iu, ju = np.triu_indices(len(pos), k=1)
        d = pos[ju] - pos[iu]
        d -= np.round(d / L) * L
        rr = np.sqrt((d * d).sum(axis=1))
        Z = 2.0 * float((rr < r_bond).sum()) / len(pos)
        prof = slab_profile(pos, L, nslab=a.nslab)

        wr.writerow([step, ndir, int(pxyz[0]), int(pxyz[1]), int(pxyz[2]),
                     f'{lccf:.6f}', nclust, f'{Z:.6f}', f'{rmin:.6f}',
                     f'{kTm:.6f}', f'{pe:.6f}', f'{tps:.1f}',
                     f'{prof["min_over_mean"][0]:.6f}',
                     f'{prof["min_over_mean"][1]:.6f}',
                     f'{prof["min_over_mean"][2]:.6f}',
                     prof['n_empty'][0], prof['n_empty'][1], prof['n_empty'][2]])
        if k % (10 * a.live_every) == 0:
            csv_f.flush()
        if a.flush_every and k % a.flush_every == 0:
            safe_flush(gsd_writer)

        if k % (100 * a.live_every) == 0:
            print(f'step {step:>10d}  dirs={ndir}  xyz={int(pxyz[0])}{int(pxyz[1])}{int(pxyz[2])}'
                  f'  lccf={lccf:.3f}  nclust={nclust:>5d}  Z={Z:.3f}  rmin={rmin:.3f}'
                  f'  slabmin/mean={prof["min_over_mean"][0]:.2f}/'
                  f'{prof["min_over_mean"][1]:.2f}/{prof["min_over_mean"][2]:.2f}'
                  f'  empty={prof["n_empty"][0]}{prof["n_empty"][1]}{prof["n_empty"][2]}'
                  f'  kT={kTm:.4f}  PE={pe:.2f}  tps={tps:.0f}', flush=True)

        if k > 0:
            if not math.isfinite(kTm) or kTm > a.kT_runaway_factor * a.kT:
                diverged_what = f'kinetic temperature runaway: {kTm} vs target {a.kT}'
                diverged_at = step
                status = 'diverged'
                break
            if rmin < (2.0 * a.R - a.interp_abort):
                diverged_what = (f'serious interpenetration: min pair separation {rmin:.4f} '
                                 f'< 2R - {a.interp_abort} = {2.0 * a.R - a.interp_abort}')
                diverged_at = step
                status = 'diverged'
                break

    safe_flush(gsd_writer)
    csv_f.close()

    result = {
        'status': status,
        'start_step': step0,
        'final_step': int(sim.timestep),
        'gel_steps_this_chunk': int(sim.timestep) - step0,
        'steps_requested': a.steps,
        'diverged_at_step': diverged_at,
        'diverged_what': diverged_what,
        'tps': _f(lambda: sim.tps),
        'period': a.period,
        'live_every': a.live_every,
        'dt': a.dt,
        'D0_kT': a.D0_kT,
        'kT': a.kT,
        'kappa': a.kappa,
        'f_contact': a.f_contact,
        'bond_cutoff': r_bond,
        'box_L': L.tolist(),
        'N': int(len(np.asarray(sim.state.get_snapshot().particles.position))),
        'seed': a.seed,
        'gsd': a.out,
        'live_csv': a.live_csv,
    }
    meta = os.path.splitext(a.out)[0] + '-runinfo.json'
    with open(meta, 'w') as f:
        json.dump(result, f, indent=2)

    print('\n=== gelation chunk summary ===')
    for k2, v in result.items():
        print(f'{k2:>28s} : {v}')
    if status == 'diverged':
        print('\nRUN DIVERGED -- not restarting. See diverged_what above.')
    print(f'wrote {a.out} and {meta}')


if __name__ == '__main__':
    main()
