#!/usr/bin/env python
"""
Step 1/3 -- initialisation for BD colloid gelation.

Creates a random (non-lattice) initial configuration of N monodisperse
colloids of radius R in a cubic periodic box sized to give volume fraction phi.

IMPORTANT (this modified HOOMD 4.2.1-procf build):
  EvaluatorPairMorse.h computes the Morse well from
      radsum = 0.5 * (diameter_i + diameter_j)
  and IGNORES the `r0` parameter entirely. So the position of the attractive
  minimum comes from the per-particle DIAMETER stored in the GSD file, not from
  r0. If diameters are left at the GSD default the well would collapse onto
  r = 0. Therefore we MUST write particles/diameter = 2R here, and every
  downstream writer must keep it (write_diameter=True / dynamic 'attribute').

Overlaps from the random placement are intentional and are resolved by the
contact force (f_contact) during the D0=0 equilibration step.

Usage:
  python sim-init-BD.py --N 500 --R 1.0 --phi 0.10 --out init-BD.gsd
"""

import argparse
import json
import math
import os

import numpy as np
import gsd.hoomd


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--N', type=int, default=500, help='number of colloids')
    ap.add_argument('--R', type=float, default=1.0, help='colloid radius')
    ap.add_argument('--phi', type=float, default=0.10, help='volume fraction')
    ap.add_argument('--rho', type=float, default=3.0,
                    help='colloid mass density (mass = rho * particle volume)')
    ap.add_argument('--seed', type=int, default=42)
    ap.add_argument('--out', default='init-BD.gsd')
    ap.add_argument('--force', action='store_true',
                    help='overwrite an existing output file')
    args = ap.parse_args()

    if os.path.exists(args.out) and not args.force:
        print(f'{args.out} already exists; nothing done (use --force to overwrite).')
        return

    V_p = (4.0 / 3.0) * math.pi * args.R ** 3
    L = (args.N * V_p / args.phi) ** (1.0 / 3.0)
    m_p = V_p * args.rho

    rng = np.random.default_rng(args.seed)

    snap = gsd.hoomd.Frame()
    snap.configuration.box = [L, L, L, 0, 0, 0]
    snap.particles.N = args.N
    snap.particles.types = ['A']
    snap.particles.typeid = np.zeros(args.N, dtype=np.uint32)
    snap.particles.mass = np.full(args.N, m_p, dtype=np.float32)
    # the Morse well position depends on this -- see module docstring
    snap.particles.diameter = np.full(args.N, 2.0 * args.R, dtype=np.float32)
    snap.particles.position = rng.uniform(-0.5 * L, 0.5 * L, size=(args.N, 3))
    snap.particles.image = np.zeros((args.N, 3), dtype=np.int32)
    snap.particles.velocity = np.zeros((args.N, 3), dtype=np.float32)

    with gsd.hoomd.open(name=args.out, mode='w') as f:
        f.append(snap)

    meta = dict(N=args.N, R=args.R, phi=args.phi, rho=args.rho, seed=args.seed,
                box_L=L, particle_volume=V_p, particle_mass=m_p,
                box_L_in_diameters=L / (2.0 * args.R),
                diameter_written=2.0 * args.R, out=args.out)
    print(json.dumps(meta, indent=2))
    with open('outputs/init_meta.json', 'w') as fh:
        json.dump(meta, fh, indent=2)
    print(f'wrote {args.out}: N={args.N}, L={L:.4f} '
          f'({L / (2.0 * args.R):.2f} diameters), phi={args.phi}')


if __name__ == '__main__':
    os.makedirs('outputs', exist_ok=True)
    main()
