#!/usr/bin/env python
"""
Step 2/3 -- EQUILIBRATION with the attraction switched OFF (D0 = 0).

This is the NEGATIVE CONTROL for the whole analysis. With D0 = 0 the modified
Morse potential contributes no attraction at all; the only interaction left is
the contact force f_contact, which acts for r < radsum (and within Del_max of
contact). So this run is a purely repulsive near-hard-sphere Brownian
suspension at the same phi, kT, box and drag as the gel run. It must NOT
percolate and it must diffuse freely -- that is what makes it a control.

It also resolves the overlaps left by the random initialisation.

Build-specific notes (verified against the installed source, not from memory):
  * hoomd.md.pair.Morse.params = dict(D0, alpha, r0, f_contact, scaled_D0)
    -- f_contact and scaled_D0 are additions in this 4.2.1-procf fork.
  * EvaluatorPairMorse.h uses radsum = 0.5*(diameter_i+diameter_j) as the well
    position and IGNORES r0. r0 is passed only to satisfy the type parameter.
  * hoomd.md.methods.Brownian keeps the fork's `alpha` argument (gamma =
    alpha * diameter), which stock HOOMD v4 removed. With alpha = 3*pi*eta0 and
    diameter = 2R this reproduces Stokes drag gamma = 6*pi*eta0*R.
  * r_cut is specified SURFACE-TO-SURFACE in the task, so the pair r_cut passed
    to HOOMD is r_c + 2R.

Usage:
  python sim-eq-BD.py --steps 2000000 --period 5000
"""

import argparse
import math
import os

import numpy as np
import hoomd
import hoomd.md


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--infile', default='init-BD.gsd')
    ap.add_argument('--out', default='Equilibrium-BD.gsd')
    ap.add_argument('--steps', type=int, default=2_000_000)
    ap.add_argument('--period', type=int, default=5000)
    ap.add_argument('--kT', type=float, default=0.1)
    ap.add_argument('--D0_kT', type=float, default=0.0,
                    help='well depth in units of kT (0 = attraction OFF)')
    ap.add_argument('--kappa', type=float, default=30.0)
    ap.add_argument('--R', type=float, default=1.0)
    ap.add_argument('--r_c', type=float, default=1.0,
                    help='SURFACE-to-surface cutoff; pair r_cut = r_c + 2R')
    ap.add_argument('--dt', type=float, default=1e-3)
    ap.add_argument('--eta0', type=float, default=1.0)
    ap.add_argument('--f_contact', type=float, default=100.0)
    ap.add_argument('--seed', type=int, default=50)
    ap.add_argument('--cpu', action='store_true', help='run on CPU instead of GPU')
    ap.add_argument('--force', action='store_true')
    args = ap.parse_args()

    if os.path.exists(args.out) and not args.force:
        print(f'{args.out} already exists; nothing done (use --force).')
        return

    D0 = args.D0_kT * args.kT
    alpha_drag = 3.0 * math.pi * args.eta0          # gamma = alpha * diameter
    r_cut_pair = args.r_c + 2.0 * args.R

    if args.r_c < 3.0 / args.kappa:
        print(f'WARNING: r_c={args.r_c} < 3/kappa={3.0 / args.kappa}')

    print(f'--- BD equilibration (attraction {"OFF" if D0 == 0 else "ON"}) ---')
    print(f'D0 = {D0} ({args.D0_kT} kT), kappa = {args.kappa}, kT = {args.kT}')
    print(f'pair r_cut = {r_cut_pair} (= r_c {args.r_c} + 2R), dt = {args.dt}')
    print(f'gamma = alpha*diameter = {alpha_drag * 2.0 * args.R:.6f} '
          f'(Stokes 6*pi*eta0*R = {6.0 * math.pi * args.eta0 * args.R:.6f})')
    print(f'steps = {args.steps}, write period = {args.period}')

    device = hoomd.device.CPU() if args.cpu else hoomd.device.GPU()
    sim = hoomd.Simulation(device=device, seed=args.seed)
    sim.timestep = 0                 # start the clock at zero for the control
    sim.create_state_from_gsd(filename=args.infile)

    all_ = hoomd.filter.All()
    sim.state.thermalize_particle_momenta(filter=all_, kT=args.kT)

    nl = hoomd.md.nlist.Tree(buffer=0.05)
    morse = hoomd.md.pair.Morse(nlist=nl, default_r_cut=r_cut_pair)
    morse.params[('A', 'A')] = dict(D0=D0, alpha=args.kappa,
                                    r0=2.0 * args.R,      # unused by this build
                                    f_contact=args.f_contact,
                                    scaled_D0=False)
    morse.r_cut[('A', 'A')] = r_cut_pair

    brownian = hoomd.md.methods.Brownian(filter=all_, kT=args.kT, alpha=alpha_drag)
    sim.operations.integrator = hoomd.md.Integrator(
        dt=args.dt, forces=[morse], methods=[brownian])

    # Everything log_analysis() needs must be logged HERE -- it cannot be added
    # to the trajectory afterwards.
    thermo = hoomd.md.compute.ThermodynamicQuantities(filter=all_)
    sim.operations.computes.append(thermo)
    logger = hoomd.logging.Logger()
    logger.add(thermo, quantities=['kinetic_temperature', 'potential_energy',
                                   'kinetic_energy', 'pressure',
                                   'pressure_tensor'])
    logger.add(sim, quantities=['tps', 'timestep'])

    gsd_writer = hoomd.write.GSD(trigger=hoomd.trigger.Periodic(args.period),
                                 filename=args.out, filter=all_, mode='wb',
                                 dynamic=['property', 'momentum', 'attribute'])
    gsd_writer.write_diameter = True      # the Morse well position needs this
    gsd_writer.logger = logger
    sim.operations.writers.append(gsd_writer)

    sim.run(args.steps, write_at_start=True)
    gsd_writer.flush()

    print(f'final timestep = {sim.timestep}, TPS = {sim.tps:.1f}')
    print(f'wrote {args.out}')


if __name__ == '__main__':
    main()
