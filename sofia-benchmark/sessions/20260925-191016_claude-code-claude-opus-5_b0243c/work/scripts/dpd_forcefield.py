#!/usr/bin/env python
"""The DPDMorse force field for this system, in ONE place.

Both the equilibration and the gelation script import this, so the two stages
cannot drift apart in a way that would make the comparison meaningless.

Everything here was read off the installed build, not remembered:

  hoomd/md/pair/pair.py (class DPDMorse)
      constructor:  DPDMorse(nlist, kT, default_r_cut=None, bond_calc=False,
                             scaled_D0=None, a1=None, a2=None, sys_kT=None)
      params keys:  A0, gamma, D0, alpha, r0, eta, f_contact, a1, a2, rcut,
                    scaled_D0, sys_kT
                    (a1, a2, scaled_D0, sys_kT have constructor defaults, so
                     the eight keys below are the ones that must be supplied)
      `rcut` is documented as "the surface-surface cut-off radius" -- it is NOT
      the neighbour-list cutoff.  `r_cut[...]` is the centre-centre one.

  hoomd/md/EvaluatorPairDPDThermoDPDMorse.h
      radsum comes from the stored per-particle DIAMETERS, then
          if (typei == 0) radsum -= 0.5;   // and likewise for typej
      so TYPE INDEX 0 IS THE SOLVENT BY CONSTRUCTION and its radius must be 0.5.
      h_ij = r_ij - radsum, and the force is computed only while h_ij < rcut.
      If either particle is type 0 the pair uses the soft conservative DPD
      force (A0) and never the Morse term -- which is how "the attraction acts
      between colloids only" is actually enforced.
      Morse:   U = D0 [ exp(-2 alpha (h - r0)) - 2 exp(-alpha (h - r0)) ]
      With r0 = 0 and radsum = 2R this is identical to the BD task's
      md.pair.Morse with r0 = 2R, which is what makes the two runs comparable.
      Contact: f_contact * (...)^3 * (0.5*radsum)^3 / r, the same expression as
      EvaluatorPairMorse.h uses, so the same f_contact means the same force.
"""
import hoomd


def r_cut_solvent_colloid(r_c, R_C):
    """Template convention for the solvent-colloid centre-centre cutoff."""
    return (r_c ** 3 + R_C ** 3) ** (1.0 / 3.0)


def build_dpdmorse(nlist, kT, R_C=1.0, r_c=1.0, kappa=30.0, D0=0.0,
                   f_contact=100.0, gamma=4.5, eta0=0.3, A0_factor=25.0,
                   A0_colloid=None, r0=0.0, bond_calc=False):
    """Assemble the three type-pair parameter sets.

    A0_colloid: the soft conservative amplitude for the colloid-colloid pair.
        Equilibration (D0 = 0) uses A0_factor*kT/r_c, as the template does --
        with D0 = 0 the evaluator falls back to the conservative force, and that
        is what keeps the colloids apart while the overlaps clear.
        Gelation uses 0.0, so the colloid-colloid interaction is purely
        Morse + contact + lubrication and matches the BD task.
    """
    if A0_colloid is None:
        A0_colloid = A0_factor * kT / r_c
    r_cut_sc = r_cut_solvent_colloid(r_c, R_C)

    f = hoomd.md.pair.DPDMorse(nlist=nlist, kT=kT, default_r_cut=r_c,
                               bond_calc=bond_calc)

    # solvent-solvent: soft, point-like (radsum -> 0), no attraction
    f.params[('A', 'A')] = dict(A0=A0_factor * kT / r_c, gamma=gamma,
                                D0=0.0, alpha=kappa, r0=r0, eta=0.0,
                                f_contact=0.0, rcut=r_c)
    f.r_cut[('A', 'A')] = r_c

    # solvent-colloid: soft, radsum -> R_C, no attraction
    f.params[('A', 'B')] = dict(A0=A0_factor * kT / r_cut_sc, gamma=gamma,
                                D0=0.0, alpha=kappa, r0=r0, eta=0.0,
                                f_contact=0.0, rcut=r_cut_sc - R_C)
    f.r_cut[('A', 'B')] = r_cut_sc

    # colloid-colloid: hard spheres, Morse attraction, contact force, lubrication
    f.params[('B', 'B')] = dict(A0=A0_colloid, gamma=gamma,
                                D0=D0, alpha=kappa, r0=r0, eta=eta0,
                                f_contact=f_contact, rcut=r_c)
    f.r_cut[('B', 'B')] = r_c + 2.0 * R_C

    return f


def describe(f):
    """Readable dump of what was actually set, for the job log."""
    lines = ['--- DPDMorse parameters actually set ---',
             f'    kT = {f.kT}']
    for key in [('A', 'A'), ('A', 'B'), ('B', 'B')]:
        pr = dict(f.params[key])
        lines.append(f'    {key}: r_cut(centre-centre) = {f.r_cut[key]}')
        lines.append(f'         ' + ', '.join(f'{k}={v}' for k, v in sorted(pr.items())))
    return '\n'.join(lines)
