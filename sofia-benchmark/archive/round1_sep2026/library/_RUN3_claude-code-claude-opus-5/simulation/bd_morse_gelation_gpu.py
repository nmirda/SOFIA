#!/usr/bin/env python
"""
Step 3/3 -- GELATION: switch the Morse attraction ON and run long.

Continues from the last frame of the D0=0 equilibration, with the attraction
turned on at D0 = 20 kT, kappa = 30, r_cut = 1.0 surface-to-surface.

The simulation timestep is deliberately NOT reset, so the gel trajectory
carries on the time axis of the equilibration run and the two can be plotted
against a single x axis.

Momenta are NOT re-thermalized: the equilibration already left the system at
kT, and re-drawing them would discard the equilibrated state we just paid for.

Build-specific notes: identical to sim-eq-BD.py -- see its docstring for the
f_contact / radsum / Brownian-alpha details that were verified against the
installed source of this 4.2.1-procf fork.

Usage:
  python sim-gel-BD.py --steps 6000000 --period 5000
"""

import argparse
import math
import os

import hoomd
import hoomd.md


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--infile', default='Equilibrium-BD.gsd')
    ap.add_argument('--out', default='Gelation-BD.gsd')
    ap.add_argument('--steps', type=int, default=6_000_000)
    ap.add_argument('--period', type=int, default=5000)
    ap.add_argument('--kT', type=float, default=0.1)
    ap.add_argument('--D0_kT', type=float, default=20.0,
                    help='well depth in units of kT')
    ap.add_argument('--kappa', type=float, default=30.0)
    ap.add_argument('--R', type=float, default=1.0)
    ap.add_argument('--r_c', type=float, default=1.0,
                    help='SURFACE-to-surface cutoff; pair r_cut = r_c + 2R')
    ap.add_argument('--dt', type=float, default=1e-3)
    ap.add_argument('--eta0', type=float, default=1.0)
    ap.add_argument('--f_contact', type=float, default=100.0)
    ap.add_argument('--seed', type=int, default=50)
    ap.add_argument('--cpu', action='store_true')
    ap.add_argument('--force', action='store_true')
    args = ap.parse_args()

    if os.path.exists(args.out) and not args.force:
        print(f'{args.out} already exists; nothing done (use --force).')
        return

    D0 = args.D0_kT * args.kT
    alpha_drag = 3.0 * math.pi * args.eta0
    r_cut_pair = args.r_c + 2.0 * args.R

    if args.r_c < 3.0 / args.kappa:
        print(f'WARNING: r_c={args.r_c} < 3/kappa={3.0 / args.kappa}')

    peak_force = args.kappa * D0 / 2.0
    print('--- BD gelation (attraction ON) ---')
    print(f'D0 = {D0} ({args.D0_kT} kT), kappa = {args.kappa}, kT = {args.kT}')
    print(f'pair r_cut = {r_cut_pair} (= r_c {args.r_c} + 2R), dt = {args.dt}')
    print(f'peak Morse force ~ kappa*D0/2 = {peak_force:.3f} vs '
          f'f_contact = {args.f_contact} -> ratio {peak_force / args.f_contact:.3f}')
    print(f'steps = {args.steps}, write period = {args.period}')

    device = hoomd.device.CPU() if args.cpu else hoomd.device.GPU()
    sim = hoomd.Simulation(device=device, seed=args.seed)
    # no sim.timestep reset: continue the equilibration's time axis
    sim.create_state_from_gsd(filename=args.infile)
    print(f'resuming from timestep {sim.timestep}')

    all_ = hoomd.filter.All()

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
    gsd_writer.write_diameter = True
    gsd_writer.logger = logger
    sim.operations.writers.append(gsd_writer)

    sim.run(args.steps, write_at_start=True)
    gsd_writer.flush()

    print(f'final timestep = {sim.timestep}, TPS = {sim.tps:.1f}')
    print(f'wrote {args.out}')


if __name__ == '__main__':
    main()
