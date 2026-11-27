#!/usr/bin/env python
"""Measure the colloid bond-length distribution, finely, for the gelled files.

Why: files 2, 5, 6 share a byte-identical frame 0 and therefore identical
conservative parameters, and files 2, 5, 10 end with statistically the same
network (coordination 5.8-5.9, one cluster, largest-cluster fraction 1.0,
3-D percolation, S(q) peak 3.6 +/- 0.1 at the same q).  Their potential-energy
drops also agree (-335, -325, and file 10's Morse-only PE).  Yet the pressure
differs enormously: about +1.0 for file 2, +1.2 for file 6, -0.7 for file 10
(which has no solvent repulsion to add), and -8.6 for file 5.

Same geometry and same bonding ENERGY with a much larger stress means a
different FORCE law, and for a Morse bond the discriminator is the well width
alpha.  The thermal spread of the bond length is a direct measurement of it:
for a bond of depth D0 and width alpha held at kT,

    rms(h - r0) = sqrt(kT / (2 D0 alpha^2))

so a narrower first g(r) peak means a stiffer well.  D0 comes independently
from the energy drop per bond, which leaves alpha determined.  Binning at 0.1
(the catalogue's g(r) convention) is far too coarse to see this, so this script
uses 0.004 on the contact peak only -- reported separately from the
convention-compliant g(r), which is unchanged.

Averaged over the last 20 frames to beat down the per-frame noise.
"""
import json

import numpy as np
import gsd.fl

import colloid_core as cc

ROOT = '/projects/props/Narges/agent-benchmark/gsd_analysis'
FILES = list(range(1, 12))
NAVG = 20
DR = 0.004
RLO, RHI = 1.80, 2.60


def main():
    with gsd.fl.open(name=f'{ROOT}/1/Gelation-DPD.gsd', mode='r') as f:
        tid = np.asarray(f.read_chunk(frame=0, name='particles/typeid'),
                         dtype=np.int64).ravel()
        L = np.asarray(f.read_chunk(frame=0, name='configuration/box'),
                       dtype=np.float64).ravel()[:3]
    csel = np.where(tid == 1)[0]
    nC = len(csel)
    V = float(np.prod(L))

    out = {}
    print(f'colloid bond-length distribution, fine binning dr={DR}, '
          f'averaged over the last {NAVG} frames')
    print(f'contact would be r = 2R = 2.0 for the cohort radius R = 1\n')
    hdr = (f"{'file':>4} {'n bonds/fr':>11} {'peak r':>8} {'mean r':>8} "
           f"{'rms(r-peak)':>12} {'FWHM':>8} {'p05':>7} {'p95':>7} "
           f"{'D0 est':>7} {'alpha est':>10} {'PEdrop/bond':>12}")
    print(hdr)

    for n in FILES:
        with gsd.fl.open(name=f'{ROOT}/{n}/Gelation-DPD.gsd', mode='r') as f:
            nf = int(f.nframes)
            pos_dyn = f.chunk_exists(frame=nf - 1, name='particles/position')

            def rd(i, name):
                if f.chunk_exists(frame=i, name=name):
                    return np.asarray(f.read_chunk(frame=i, name=name),
                                      dtype=np.float64)
                return np.asarray(f.read_chunk(frame=0, name=name),
                                  dtype=np.float64)

            pe = np.array([float(rd(i, 'log/md/compute/ThermodynamicQuantities'
                                       '/potential_energy').ravel()[0])
                           for i in range(nf)])
            frames = range(max(0, nf - NAVG), nf) if pos_dyn else [0]
            allr = []
            nb = []
            for i in frames:
                p = rd(i, 'particles/position')[csel]
                r = cc.all_pair_distances(p, L)
                sel = r[(r >= RLO) & (r < RHI)]
                allr.append(sel)
                nb.append(float((r < 2.1).sum()))
            allr = np.concatenate(allr)

        if len(allr) < 50:
            print(f"{n:>4} {np.mean(nb):>11.1f}   (no contact-shell bonds: "
                  f"only {len(allr)} pair separations in [{RLO},{RHI}))")
            out[str(n)] = {'n_bonds_per_frame': float(np.mean(nb)),
                           'n_samples': int(len(allr)), 'bonded_at_contact': False}
            continue

        edges = np.arange(RLO, RHI + DR, DR)
        hist, _ = np.histogram(allr, bins=edges)
        ctr = 0.5 * (edges[1:] + edges[:-1])
        # normalise out the 4 pi r^2 shell growth before locating the peak
        dens = hist / (ctr ** 2)
        pk = int(np.argmax(dens))
        rpk = float(ctr[pk])
        # restrict to the peak itself for the width (the shell beyond 2.3 is
        # second-neighbour material, not bonds)
        core = allr[(allr > rpk - 0.25) & (allr < rpk + 0.25)]
        rms = float(np.sqrt(((core - rpk) ** 2).mean()))
        half = dens[pk] / 2.0
        above = np.where(dens >= half)[0]
        fwhm = float((above[-1] - above[0] + 1) * DR) if len(above) else float('nan')

        nbond = float(np.mean(nb))
        pe_drop = float(pe[0] - pe[-1])
        per_bond = pe_drop / (nbond / 1.0) if nbond else float('nan')
        # D0 from the energy: each bond sits near -D0, bonds counted once
        D0 = abs(per_bond) if np.isfinite(per_bond) else float('nan')
        # rms = sqrt(kT/(2 D0 alpha^2))  ->  alpha = sqrt(kT/(2 D0))/rms
        kT = 0.1
        alpha = float(np.sqrt(kT / (2.0 * D0)) / rms) if D0 > 0 and rms > 0 else float('nan')

        out[str(n)] = {
            'n_bonds_per_frame': nbond, 'peak_r': rpk,
            'mean_r': float(allr[(allr < 2.3)].mean()),
            'rms_about_peak': rms, 'fwhm': fwhm,
            'p05': float(np.percentile(core, 5)),
            'p95': float(np.percentile(core, 95)),
            'pe_drop_total': pe_drop, 'pe_drop_per_bond': per_bond,
            'D0_estimate': D0, 'alpha_estimate': alpha,
            'bonded_at_contact': True,
            'hist_r': ctr.tolist(), 'hist': hist.tolist(),
        }
        print(f"{n:>4} {nbond:>11.1f} {rpk:>8.3f} {out[str(n)]['mean_r']:>8.4f} "
              f"{rms:>12.5f} {fwhm:>8.3f} {out[str(n)]['p05']:>7.3f} "
              f"{out[str(n)]['p95']:>7.3f} {D0:>7.3f} {alpha:>10.2f} "
              f"{per_bond:>12.4f}")

    print()
    print('Reading: the rms column is the thermal spread of the bond length.')
    print('A stiffer (larger alpha) well gives a NARROWER peak at the same depth,')
    print('and a stiffer well at the same depth is exactly the "same energy,')
    print('much larger force" that file 5\'s pressure needs.')
    with open('outputs/bondwidth.json', 'w') as fh:
        json.dump(out, fh)
    print('\nwrote outputs/bondwidth.json')


if __name__ == '__main__':
    main()
