#!/usr/bin/env python
"""Attraction-OFF (D0 = 0) Brownian-dynamics equilibration of a hard colloid
suspension.  This trajectory is the baseline for every comparison later.

Physics (from the cluster BD template, adapted):
  * Morse pair force with D0 = 0 -- only the semi-hard contact force acts, so
    the run's job is to push apart the interpenetrating pairs left by random
    placement and then let the suspension explore.
  * r0 = 2R in this build, so the real pair cutoff is r_c + 2R.
  * Brownian (overdamped) integrator, gamma = alpha * diameter with
    alpha = 3*pi*eta0.

Thermodynamic quantities are logged INTO the gsd at write time -- they cannot
be added afterwards.
"""
import argparse
import math
import os

import numpy as np
import hoomd
import hoomd.md


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input', default='outputs/init-BD.gsd')
    p.add_argument('--out', default='outputs/Equilibrium-BD.gsd')
    p.add_argument('--steps', type=int, default=1000000)
    p.add_argument('--period', type=int, default=5000)
    p.add_argument('--kT', type=float, default=0.1)
    p.add_argument('--D0_kT', type=float, default=0.0)
    p.add_argument('--kappa', type=float, default=30.0)
    p.add_argument('--dt', type=float, default=1e-3)
    p.add_argument('--R', type=float, default=1.0)
    p.add_argument('--r_c', type=float, default=1.0, help='surface-to-surface cutoff')
    p.add_argument('--f_contact', type=float, default=100.0)
    p.add_argument('--eta0', type=float, default=1.0)
    p.add_argument('--seed', type=int, default=50)
    p.add_argument('--device', default='gpu', choices=['gpu', 'cpu'])
    a = p.parse_args()

    D0 = a.D0_kT * a.kT
    alpha_drag = 3.0 * math.pi * a.eta0          # gamma = alpha * diameter
    r_cut_total = a.r_c + 2.0 * a.R

    if a.r_c < 3.0 / a.kappa:
        print('WARNING: r_c is smaller than the range of attraction 3/kappa')

    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)

    print('=== BD equilibration (attraction OFF) ===')
    print(f'input           : {a.input}')
    print(f'output          : {a.out}')
    print(f'steps / period  : {a.steps} / {a.period}  -> {a.steps // a.period + 1} frames')
    print(f'kT              : {a.kT}')
    print(f'D0              : {D0} ({a.D0_kT} kT)  <-- must be exactly 0 for the baseline')
    print(f'kappa (alpha)   : {a.kappa}')
    print(f'dt              : {a.dt}')
    print(f'r0 = 2R         : {2.0 * a.R}')
    print(f'r_cut total     : {r_cut_total}')
    print(f'f_contact       : {a.f_contact}')
    print(f'BD alpha drag   : {alpha_drag}  (gamma = alpha*diameter = {alpha_drag * 2 * a.R})')

    device = hoomd.device.GPU() if a.device == 'gpu' else hoomd.device.CPU()
    sim = hoomd.Simulation(device=device, seed=a.seed)
    sim.timestep = 0
    sim.create_state_from_gsd(filename=a.input)

    all_ = hoomd.filter.Type(['A'])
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
    print(f'final timestep  : {sim.timestep}')
    print(f'TPS             : {sim.tps:.1f}')
    print(f'positions finite: {bool(np.isfinite(pos).all())}')
    print(f'kinetic_temperature (final) = {thermo.kinetic_temperature}')
    print(f'potential_energy    (final) = {thermo.potential_energy}')
    print(f'wrote {a.out}')


if __name__ == '__main__':
    main()
