#!/usr/bin/env python
"""Initial configuration for an explicit-solvent DPD colloid run.

Follows the DPD template (sim-templates/DPD-sims/fixed-box/1-initialize) for
every convention that the force field depends on, but sizes the box from a
FIXED NUMBER OF COLLOIDS (N_C = 500 at phi = 0.10) so the box is identical to
the one the BD task used.

Conventions taken from the template and from the evaluator source
(hoomd/md/EvaluatorPairDPDThermoDPDMorse.h), NOT invented here:

  * two types, ['A', 'B'].  ORDER MATTERS: the evaluator hard-codes typeid 0 as
    the solvent ("if (typei == 0) radsum -= 0.5") so A must be the solvent and
    B the colloid, and the solvent MUST be created with radius 0.5.
  * radsum is read from the stored per-particle DIAMETERS
    (PotentialPairDPDThermo.h: radcontact = 0.5*(d_i + d_j)), so diameters have
    to be written into the initial frame or every distance the potential uses
    is wrong.
  * solvent count  N_S = floor(rho * (1 - phi) * V_total)   with rho = 3.0
  * solvent mass 1; colloid mass = (4/3) pi R^3 * rho, i.e. the colloid has the
    mass of the solvent it displaces.

The only deliberate departure from the template is solvent placement: the
template drops solvent uniformly over the whole box, which puts some beads
essentially on top of a colloid centre, where the soft solvent-colloid force
A0*(1 - h/rcut)/r diverges as r -> 0.  Here solvent centres are rejected inside
r < R_C of a colloid centre (i.e. the solvent-colloid surface gap h starts
positive).  Colloid-colloid overlaps are left alone on purpose -- clearing them
is exactly what the D0 = 0 equilibration stage is for.

Usage:
  python scripts/sim-init-DPD.py --N-colloid 500 --phi 0.10 --out outputs/init-DPD.gsd
"""
import argparse
import json
import math
import os
import sys

import numpy as np
import gsd.hoomd


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--N-colloid', type=int, default=500)
    p.add_argument('--phi', type=float, default=0.10)
    p.add_argument('--R', type=float, default=1.0)
    p.add_argument('--R-solvent', type=float, default=0.5)
    p.add_argument('--rho', type=float, default=3.0)
    p.add_argument('--seed', type=int, default=42)
    p.add_argument('--out', default='outputs/init-DPD.gsd')
    p.add_argument('--json-out', default='outputs/init-DPD.json')
    a = p.parse_args()

    if os.path.exists(a.out):
        print(f'{a.out} already exists -- refusing to overwrite.')
        return 0

    rng = np.random.default_rng(a.seed)

    V_c1 = (4.0 / 3.0) * math.pi * a.R ** 3
    V_total = a.N_colloid * V_c1 / a.phi
    L = V_total ** (1.0 / 3.0)

    N_S = math.floor(a.rho * (1.0 - a.phi) * V_total)
    N_C = a.N_colloid
    N_total = N_S + N_C

    m_S = 1.0
    m_C = V_c1 * a.rho

    # --- colloids: uniform, overlaps allowed (the eq stage clears them) -------
    pos_C = rng.uniform(-0.5 * L, 0.5 * L, size=(N_C, 3))

    # --- solvent: uniform but not inside a colloid ----------------------------
    # rejection sampling with minimum-image distance to every colloid centre,
    # in blocks so the (block, N_C, 3) temporary stays small
    pos_S = np.empty((N_S, 3))
    filled = 0
    tries = 0
    block = 4000
    while filled < N_S:
        want = N_S - filled
        n_try = min(block, int(want * 1.4) + 64)
        cand = rng.uniform(-0.5 * L, 0.5 * L, size=(n_try, 3))
        d = cand[:, None, :] - pos_C[None, :, :]
        d -= np.round(d / L) * L
        dmin = np.sqrt((d * d).sum(axis=2)).min(axis=1)
        good = cand[dmin >= a.R]
        take = min(len(good), want)
        pos_S[filled:filled + take] = good[:take]
        filled += take
        tries += 1
        if tries > 5000:
            raise SystemExit('solvent rejection sampling failed to converge')

    positions = np.concatenate([pos_S, pos_C], axis=0)
    typeid = np.concatenate([np.zeros(N_S, dtype=np.int32),
                             np.ones(N_C, dtype=np.int32)])
    mass = np.concatenate([np.full(N_S, m_S), np.full(N_C, m_C)])
    diameter = np.concatenate([np.full(N_S, 2.0 * a.R_solvent),
                               np.full(N_C, 2.0 * a.R)])

    frame = gsd.hoomd.Frame()
    frame.configuration.box = [L, L, L, 0, 0, 0]
    frame.configuration.step = 0
    frame.particles.N = N_total
    frame.particles.types = ['A', 'B']          # A = solvent (typeid 0), B = colloid
    frame.particles.typeid = typeid
    frame.particles.mass = mass
    frame.particles.diameter = diameter
    frame.particles.position = positions
    frame.particles.velocity = np.zeros((N_total, 3))
    frame.particles.image = np.zeros((N_total, 3), dtype=np.int32)

    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    with gsd.hoomd.open(name=a.out, mode='w') as f:
        f.append(frame)

    # --- report ---------------------------------------------------------------
    # colloid-colloid overlaps present at t = 0 (the eq stage has to clear these)
    d = pos_C[:, None, :] - pos_C[None, :, :]
    d -= np.round(d / L) * L
    r = np.sqrt((d * d).sum(axis=2))
    iu = np.triu_indices(N_C, k=1)
    rp = r[iu]
    n_ov = int((rp < 2.0 * a.R - 0.01).sum())
    deepest = float(2.0 * a.R - rp.min()) if len(rp) else 0.0

    # closest solvent-colloid approach actually produced
    d2 = pos_S[:, None, :] - pos_C[None, :, :]
    # done in blocks to keep memory down
    sc_min = np.inf
    for s in range(0, N_S, 4000):
        dd = pos_S[s:s + 4000, None, :] - pos_C[None, :, :]
        dd -= np.round(dd / L) * L
        sc_min = min(sc_min, float(np.sqrt((dd * dd).sum(axis=2)).min()))
    del d2

    info = {
        'out': a.out,
        'seed': a.seed,
        'box_L': L,
        'box_L_in_colloid_diameters': L / (2.0 * a.R),
        'V_total': V_total,
        'N_colloid': N_C,
        'N_solvent': N_S,
        'N_total': N_total,
        'phi_colloid': N_C * V_c1 / V_total,
        'rho_requested': a.rho,
        'rho_in_free_volume': N_S / ((1.0 - a.phi) * V_total),
        'rho_overall': N_S / V_total,
        'R_colloid': a.R,
        'R_solvent': a.R_solvent,
        'm_colloid': m_C,
        'm_solvent': m_S,
        'types': ['A', 'B'],
        'typeid_meaning': {'0': 'A = solvent', '1': 'B = colloid'},
        'colloid_overlapping_pairs_at_t0': n_ov,
        'deepest_colloid_interpenetration_at_t0': deepest,
        'min_solvent_colloid_centre_distance': sc_min,
    }
    os.makedirs(os.path.dirname(a.json_out) or '.', exist_ok=True)
    with open(a.json_out, 'w') as f:
        json.dump(info, f, indent=2)

    print('================ DPD initialisation ================')
    for k, v in info.items():
        print(f'  {k:<42s} {v}')
    print(f'\nwrote {a.out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
