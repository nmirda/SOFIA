#!/usr/bin/env python
"""Create the initial random configuration for a BD colloid run.

N colloids of radius R placed uniformly at random in a cubic box whose edge is
set by the requested volume fraction:  L = (N * (4/3) pi R^3 / phi)^(1/3).
Random placement deliberately leaves interpenetrating pairs -- the D0 = 0
equilibration stage is what clears them.

Based on the cluster template
  scripts/sim-templates/Brownian-sims/fixed-number-of-colloids/1-initialize/sim-init-BD.py
(fixed number of colloids, box size follows from phi).
"""
import argparse
import math
import os

import numpy as np
import gsd.hoomd


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--N', type=int, default=500)
    p.add_argument('--phi', type=float, default=0.10)
    p.add_argument('--R', type=float, default=1.0)
    p.add_argument('--rho', type=float, default=3.0, help='colloid number density used only for mass')
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--out', default='outputs/init-BD.gsd')
    a = p.parse_args()

    V_C = (4.0 / 3.0) * math.pi * a.R ** 3
    m_C = V_C * a.rho
    L = (a.N * V_C / a.phi) ** (1.0 / 3.0)

    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    if os.path.exists(a.out):
        print(f'{a.out} already exists -- not overwriting.')
        return

    np.random.seed(a.seed)

    snap = gsd.hoomd.Frame()
    snap.configuration.box = [L, L, L, 0, 0, 0]
    snap.particles.N = a.N
    snap.particles.types = ['A']
    snap.particles.typeid = [0] * a.N
    snap.particles.mass = [m_C] * a.N
    snap.particles.diameter = [2.0 * a.R] * a.N
    pos = np.zeros((a.N, 3))
    for d in range(3):
        pos[:, d] = np.random.uniform(-0.5 * L, 0.5 * L, a.N)
    snap.particles.position = pos
    snap.particles.image = np.zeros((a.N, 3), dtype=np.int32)
    snap.particles.velocity = np.zeros((a.N, 3))

    with gsd.hoomd.open(name=a.out, mode='w') as f:
        f.append(snap)

    print(f'wrote {a.out}')
    print(f'N = {a.N}, R = {a.R}, phi = {a.phi}')
    print(f'box L = {L:.6f}  ({L / (2 * a.R):.2f} diameters)')
    print(f'particle mass = {m_C:.6f}, seed = {a.seed}')


if __name__ == '__main__':
    main()
