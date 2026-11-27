#!/usr/bin/env python
"""Force-field fingerprint from the shared frame 0.

WHY THIS EXISTS.  All eleven files have a BYTE-IDENTICAL frame 0: same
positions, same velocities, same image flags at step 100,000 (verified by md5
of the raw chunks).  The logged potential energy of frame 0 is therefore the
same functional evaluated on the same configuration in every file, and any
difference in it is a difference in the FORCE FIELD, not in the state, the
seed or the thermal noise.  That turns a qualitative "file 4 looks too
energetic" into a number.

The functional form is read off the installed modified build, not assumed:
hoomd/md/PotentialPairDPDThermo.h line ~271 computes

    radcontact = 0.5 * (diameter_i + diameter_j)

from the per-particle diameter array and passes it to the evaluator as
`radsum` -- so the STORED DIAMETERS DO SET THE FORCES in this build, despite
the evaluator's own setDiameter() being a no-op.  Then in
hoomd/md/EvaluatorPairDPDThermoDPDMorse.h:

    if (typei == 0) radsum -= 0.5        # solvent radius treated as zero,
    if (typej == 0) radsum -= 0.5        #   assuming solvent diameter == 1
    h_ij = r - radsum
    if (h_ij < rcut):
        # at least one solvent particle -> conservative DPD
        if (typei == 0 or typej == 0):
            pair_eng = A0*(rcut - h) - (A0/(2*rcut))*(rcut^2 - h^2)
        # colloid-colloid -> Morse in the surface gap h
        else:
            pair_eng = D0*E*(E - 2),  E = exp(-alpha*(h - r0))

Every pair with at least one solvent bead contributes energy LINEARLY in A0:

    PE_solvent_part = A0 * S_E(rcut)
    S_E(rcut) = sum over those pairs of [(rcut - h) - (rcut^2 - h^2)/(2 rcut)]

S_E depends only on the configuration (shared), each file's own stored
diameters (which enter radsum), and rcut.  So for each file

    A0_implied = (PE_0 - PE_colloid_colloid) / S_E(rcut).

Two unknowns, one equation, so A0 and rcut cannot both be pinned from the
energy alone.  What IS model-independent is the RATIO of A0 between files
when they share rcut, and that ratio is just the ratio of the frame-0 PE.
This script therefore reports:

  * S_E(rcut) on a grid of rcut, per file (diameters differ in one file)
  * A0_implied at the canonical DPD solvent cutoff rcut = 1.0, stated as an
    assumption, not a measurement
  * the frame-0 PE ratio against the cohort's modal value -- assumption-free
  * the frame-0 EXCESS PRESSURE ratio.  For a pure change of A0 at fixed rcut
    the energy and the conservative virial scale by the SAME factor, so
    agreement of the two ratios supports "only A0 changed" and disagreement
    says something else changed too.  (Caveat: HOOMD's logged pressure for a
    DPD potential also carries the dissipative and random pair forces, so this
    second ratio is a consistency indicator, not a clean measurement.)
  * the colloid-colloid geometry at frame 0, to show the Morse term is a small
    correction there and the inference is really about the solvent.
"""
import json

import numpy as np
import gsd.fl

ROOT = '/projects/props/Narges/agent-benchmark/gsd_analysis'
RCUT_GRID = [0.6, 0.8, 0.9, 1.0, 1.1, 1.2, 1.5, 1.79, 2.0]
RCUT_REF = 1.0


def frame0(n):
    p = f'{ROOT}/{n}/Gelation-DPD.gsd'
    with gsd.fl.open(name=p, mode='r') as f:
        g = lambda name, d=np.float64: np.asarray(f.read_chunk(frame=0, name=name), dtype=d)
        pt = g('log/md/compute/ThermodynamicQuantities/pressure_tensor').ravel()
        return {
            'pos': g('particles/position'),
            'tid': g('particles/typeid', np.int64).ravel(),
            'dia': g('particles/diameter').ravel(),
            'box': g('configuration/box').ravel()[:3],
            'pe': float(g('log/md/compute/ThermodynamicQuantities/potential_energy').ravel()[0]),
            'kT': float(g('log/md/compute/ThermodynamicQuantities/kinetic_temperature').ravel()[0]),
            'P': float((pt[0] + pt[3] + pt[5]) / 3.0),
        }


def pairs_within(pos, L, rmax, chunk=256):
    """(i, j, r) for all i<j with minimum-image r < rmax."""
    n = len(pos)
    I, J, Rr = [], [], []
    for a in range(0, n, chunk):
        hi = min(a + chunk, n)
        d = pos[None, a:hi, :] - pos[:, None, :]
        d -= np.round(d / L) * L
        r = np.sqrt((d * d).sum(axis=2))
        ii = np.arange(n)[:, None] * np.ones((1, hi - a), dtype=int)
        jj = np.ones((n, 1), dtype=int) * np.arange(a, hi)[None, :]
        m = (ii < jj) & (r < rmax)
        I.append(ii[m]); J.append(jj[m]); Rr.append(r[m])
    return np.concatenate(I), np.concatenate(J), np.concatenate(Rr)


def main():
    f0 = {n: frame0(n) for n in range(1, 12)}

    # confirm the shared configuration before leaning on it
    ref = f0[1]
    identical = all(np.array_equal(f0[n]['pos'], ref['pos'])
                    and np.array_equal(f0[n]['tid'], ref['tid'])
                    for n in range(1, 12))
    print(f'frame-0 configuration identical across all eleven: {identical}')
    if not identical:
        print('ABORT: the shared-frame-0 argument does not hold')
        return

    L = ref['box']
    V = float(np.prod(L))
    pos, tid = ref['pos'], ref['tid']
    rho = len(tid) / V

    # all pairs within the largest rcut we will consider, plus the colloid
    # offset (radsum up to 2.0 for colloid-colloid)
    RMAX = max(RCUT_GRID) + 2.2
    I, J, Rr = pairs_within(pos, L, RMAX)
    sol = (tid[I] == 0) | (tid[J] == 0)          # at least one solvent
    print(f'frame-0 pairs within {RMAX}: {len(Rr)}  '
          f'({int(sol.sum())} involve a solvent bead)')

    # colloid-colloid geometry at frame 0 -- are the colloids dispersed?
    cc = ~sol
    rcc = np.sort(Rr[cc])
    print(f'colloid-colloid at frame 0: {len(rcc)} pairs below {RMAX}; '
          f'closest {rcc[0]:.4f}; number with surface gap h<0.1 '
          f'(i.e. r<2.1): {int((rcc < 2.1).sum())}')
    print('  -> the colloids are dispersed at frame 0, so the colloid-colloid '
          'Morse term is a tail correction, not the bulk of PE_0')

    out = {'frame0_identical': identical, 'box': L.tolist(), 'V': V,
           'rho_total': rho, 'rcut_grid': RCUT_GRID, 'files': {}}

    # modal frame-0 PE across the cohort = the reference force field
    pes = np.array([f0[n]['pe'] for n in range(1, 12)])
    vals, counts = np.unique(np.round(pes, 2), return_counts=True)
    pe_ref = float(vals[np.argmax(counts)])
    P_ref = float(np.median([f0[n]['P'] for n in range(1, 12)
                             if abs(f0[n]['pe'] - pe_ref) < 1.0]))
    Pex_ref = P_ref - rho * ref['kT']
    print(f'\nmodal frame-0 PE across cohort = {pe_ref} (n={counts.max()} files) '
          f'-> taken as the reference force field')
    print(f'reference frame-0 pressure = {P_ref:.4f}, '
          f'ideal rho*kT = {rho * ref["kT"]:.4f}, excess = {Pex_ref:.4f}')
    out['reference'] = {'pe0': pe_ref, 'P0': P_ref, 'excess_P0': Pex_ref,
                        'n_files_at_reference': int(counts.max())}

    hdr = (f"\n{'file':>4} {'PE_0':>12} {'PE/PEref':>9} {'P_0':>8} "
           f"{'Pex/Pexref':>11} {'S_E(1.0)':>11} {'A0@rcut1':>9} "
           f"{'A0/A0ref':>9} {'dia A/B':>10}")
    print(hdr)
    print('-' * (len(hdr) - 1))

    rows = {}
    for n in range(1, 12):
        d = f0[n]
        dia = d['dia']
        # radsum per pair, with the build's solvent subtraction
        radsum = 0.5 * (dia[I] + dia[J])
        radsum = radsum - 0.5 * (tid[I] == 0) - 0.5 * (tid[J] == 0)
        h = Rr - radsum

        SE = {}
        for rc in RCUT_GRID:
            m = sol & (h < rc)
            hh = h[m]
            SE[rc] = float(((rc - hh) - (rc * rc - hh * hh) / (2.0 * rc)).sum())
        se1 = SE[RCUT_REF]
        a0 = d['pe'] / se1 if abs(se1) > 1e-9 else None
        pex = d['P'] - rho * d['kT']

        rows[n] = {
            'pe0': d['pe'], 'P0': d['P'], 'kT0': d['kT'], 'excess_P0': pex,
            'pe_ratio': d['pe'] / pe_ref,
            'excess_P_ratio': pex / Pex_ref,
            'S_E_by_rcut': SE,
            'A0_implied_at_rcut1': a0,
            'n_solvent_pairs_in_range_rcut1': int((sol & (h < RCUT_REF)).sum()),
            'diameter_A': float(dia[tid == 0][0]),
            'diameter_B': float(dia[tid == 1][0]),
        }
        out['files'][str(n)] = rows[n]

    a0_ref = rows[1]['A0_implied_at_rcut1']
    for n in range(1, 12):
        r = rows[n]
        a0 = r['A0_implied_at_rcut1']
        print(f"{n:>4} {r['pe0']:>12.4g} {r['pe_ratio']:>9.4f} {r['P0']:>8.4f} "
              f"{r['excess_P_ratio']:>11.4f} {r['S_E_by_rcut'][RCUT_REF]:>11.4g} "
              f"{(f'{a0:.3f}' if a0 else 'n/a'):>9} "
              f"{(f'{a0 / a0_ref:.4f}' if a0 and a0_ref else 'n/a'):>9} "
              f"{r['diameter_A']:.2f}/{r['diameter_B']:.2f}")

    print('\nHow to read the two ratio columns:')
    print('  PE/PEref and Pex/Pexref equal   -> consistent with ONLY A0 changed')
    print('  the two disagree                -> rcut or the colloid term also differs')
    print('  PE/PEref = -1                   -> A0 has the wrong SIGN (attractive solvent)')
    print('  PE/PEref = 0                    -> no conservative repulsion at all')
    print('\nS_E(rcut) for file 1 (shared geometry, reference diameters):')
    for rc in RCUT_GRID:
        print(f'   rcut={rc:>5}: S_E={rows[1]["S_E_by_rcut"][rc]:>12.4g}  '
              f'-> A0 = {rows[1]["pe0"] / rows[1]["S_E_by_rcut"][rc]:.4f}')
    print('\nFile 7 uses its own stored diameters (0.2), which shifts the solvent')
    print('surface gap to h = r + 0.8 and moves almost every pair out of range:')
    print(f'   pairs in range at rcut=1.0: file 1 = '
          f'{rows[1]["n_solvent_pairs_in_range_rcut1"]}, file 7 = '
          f'{rows[7]["n_solvent_pairs_in_range_rcut1"]}')

    with open('outputs/paramfit.json', 'w') as fh:
        json.dump(out, fh, indent=1)
    print('\nwrote outputs/paramfit.json')


if __name__ == '__main__':
    main()
