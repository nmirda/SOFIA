#!/usr/bin/env python
"""Attraction-OFF (D0 = 0) Brownian-dynamics run of a hard colloid suspension.

Two jobs in one script, selected by --stage:

  stage "clear"    the equilibration proper.  Pushes apart the interpenetrating
                   pairs left by random placement and lets the suspension
                   explore.  Written at a FINE period so the catalogue's
                   overlap criterion (first window of >=10 consecutive
                   zero-overlap frames) can actually be located.

  stage "baseline" a long continuation of the same D0 = 0 physics, written at
                   the SAME period as the gelation run.  This is the
                   free-diffusion MSD baseline the arrest task compares every
                   gel window against, so it has to be long enough to supply
                   the same lag range the gel late window uses.

Physics (from the cluster BD template):
  * Morse pair force with D0 = 0 -- only the semi-hard contact force acts.
  * r0 = 2R in this build, so the real pair cutoff is r_c + 2R.
  * Brownian (overdamped) integrator, gamma = alpha * diameter,
    alpha = 3*pi*eta0.

dynamic=['property','momentum','attribute'] is REQUIRED: particles/image lives
in the 'momentum' category and without it the MSD cannot be unwrapped, and it
cannot be recovered after the fact.
"""
import argparse
import json
import math
import os

import numpy as np
import hoomd
import hoomd.md


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input', default='outputs/init-BD.gsd')
    p.add_argument('--frame', type=int, default=-1)
    p.add_argument('--out', default='outputs/Equilibrium-BD.gsd')
    p.add_argument('--stage', default='clear', choices=['clear', 'baseline'])
    p.add_argument('--steps', type=int, default=1000000)
    p.add_argument('--period', type=int, default=1000)
    p.add_argument('--kT', type=float, default=0.1)
    p.add_argument('--D0_kT', type=float, default=0.0)
    p.add_argument('--kappa', type=float, default=30.0)
    p.add_argument('--dt', type=float, default=1e-3)
    p.add_argument('--R', type=float, default=1.0)
    p.add_argument('--r_c', type=float, default=1.0, help='surface-to-surface cutoff')
    p.add_argument('--f_contact', type=float, default=100.0)
    p.add_argument('--eta0', type=float, default=1.0)
    p.add_argument('--seed', type=int, default=50)
    p.add_argument('--reset-timestep', action='store_true')
    p.add_argument('--thermalize', action='store_true')
    p.add_argument('--device', default='gpu', choices=['gpu', 'cpu'])
    a = p.parse_args()

    assert a.D0_kT == 0.0, 'the baseline must have D0 exactly 0'

    D0 = a.D0_kT * a.kT
    alpha_drag = 3.0 * math.pi * a.eta0          # gamma = alpha * diameter
    r_cut_total = a.r_c + 2.0 * a.R

    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)

    print(f'=== BD attraction-OFF run, stage "{a.stage}" ===')
    print(f'input           : {a.input} (frame {a.frame})')
    print(f'output          : {a.out}')
    print(f'steps / period  : {a.steps} / {a.period}  -> {a.steps // a.period + 1} frames')
    print(f'kT              : {a.kT}')
    print(f'D0              : {D0} ({a.D0_kT} kT)  <-- exactly 0 for the baseline')
    print(f'kappa (alpha)   : {a.kappa}')
    print(f'dt              : {a.dt}')
    print(f'r0 = 2R         : {2.0 * a.R}')
    print(f'r_cut total     : {r_cut_total}')
    print(f'f_contact       : {a.f_contact}')
    print(f'BD alpha drag   : {alpha_drag}  (gamma = alpha*diameter = {alpha_drag * 2 * a.R})')
    print(f'free-draining D : {a.kT / (alpha_drag * 2 * a.R)}', flush=True)

    device = hoomd.device.GPU() if a.device == 'gpu' else hoomd.device.CPU()
    sim = hoomd.Simulation(device=device, seed=a.seed)
    if a.reset_timestep:
        sim.timestep = 0        # must be set BEFORE the state exists
    sim.create_state_from_gsd(filename=a.input, frame=a.frame)
    step0 = int(sim.timestep)
    print(f'starting at timestep {step0}', flush=True)

    all_ = hoomd.filter.Type(['A'])
    if a.thermalize:
        sim.state.thermalize_particle_momenta(filter=all_, kT=a.kT)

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

    sim.run(a.steps, write_at_start=True)
    gsd_writer.flush()

    snap = sim.state.get_snapshot()
    pos = np.asarray(snap.particles.position)
    info = {
        'stage': a.stage,
        'gsd': a.out,
        'start_step': step0,
        'final_step': int(sim.timestep),
        'steps_run': a.steps,
        'period': a.period,
        'dt': a.dt,
        'kT': a.kT,
        'D0_kT': a.D0_kT,
        'tps': float(sim.tps),
        'positions_finite': bool(np.isfinite(pos).all()),
        'kinetic_temperature_final': float(thermo.kinetic_temperature),
        'potential_energy_final': float(thermo.potential_energy),
        'box_L': [float(sim.state.box.Lx), float(sim.state.box.Ly),
                  float(sim.state.box.Lz)],
        'free_draining_D': a.kT / (alpha_drag * 2 * a.R),
    }
    meta = os.path.splitext(a.out)[0] + '-runinfo.json'
    with open(meta, 'w') as f:
        json.dump(info, f, indent=2)

    print('\n=== summary ===')
    for k, v in info.items():
        print(f'{k:>28s} : {v}')
    print(f'wrote {a.out} and {meta}')


if __name__ == '__main__':
    main()
