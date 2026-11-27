#!/usr/bin/env python
"""Resolve the bond shell of files 9 and 11, which have NO contact bonds.

Files 9 and 11 end with colloid coordination exactly 0.00 at the contact
cutoff 2.1 and zero pair separations anywhere in [1.8, 2.6), yet their MSD is
arrested (slope 0.11 and 0.33, plateau 0.09 and 0.13 R^2), their colloids moved
only 1.6 and 2.4 R from the shared frame 0, their density fluctuation is 0.13
(far BELOW the Poisson value 1, i.e. more uniform than random), and their
coordination at a 3.2 cutoff is 9.0 and 9.2 with 3-D winding percolation.

That is the signature of a network bonded at the WRONG distance.  To name the
parameter I need the shell position and whether it is sharp (a bond) or broad
(merely the spacing left over from the initial configuration).  The control is
the shared frame 0 itself, measured here as "file 6", whose stored positions
are frame 0 and which therefore IS the initial state.

Mean nearest-neighbour spacing for 105 colloids in a 13^3 box is
(2197/105)^(1/3) = 2.78, so a shell at ~3.0 is close to the initial spacing and
the sharpness is what distinguishes the two readings.
"""
import json

import numpy as np
import gsd.fl

import colloid_core as cc

ROOT = '/projects/props/Narges/agent-benchmark/gsd_analysis'
DR = 0.01
RLO, RHI = 2.0, 4.6
NAVG = 20


def main():
    with gsd.fl.open(name=f'{ROOT}/1/Gelation-DPD.gsd', mode='r') as f:
        tid = np.asarray(f.read_chunk(frame=0, name='particles/typeid'),
                         dtype=np.int64).ravel()
        L = np.asarray(f.read_chunk(frame=0, name='configuration/box'),
                       dtype=np.float64).ravel()[:3]
        pos0 = np.asarray(f.read_chunk(frame=0, name='particles/position'),
                          dtype=np.float64)
    csel = np.where(tid == 1)[0]
    V = float(np.prod(L))
    nC = len(csel)
    print(f'{nC} colloids, box {L[0]}, mean spacing '
          f'{(V / nC) ** (1 / 3):.4f}, contact 2R = 2.0\n')

    out = {}
    edges = np.arange(RLO, RHI + DR, DR)
    ctr = 0.5 * (edges[1:] + edges[:-1])
    shell = (4.0 / 3.0) * np.pi * (edges[1:] ** 3 - edges[:-1] ** 3)
    norm = (nC * (nC - 1) / 2.0) * 2.0 / V

    targets = [('frame0 (shared initial state)', None)] + \
              [(f'file {n} final', n) for n in (1, 9, 11, 2, 6)]

    print(f"{'what':>34} {'peak r':>8} {'peak g':>8} {'g(2.78)':>9} "
          f"{'rms in peak':>12} {'Z(<peak+0.3)':>13} {'min sep':>9}")
    for label, n in targets:
        if n is None:
            p = pos0[csel]
        else:
            with gsd.fl.open(name=f'{ROOT}/{n}/Gelation-DPD.gsd', mode='r') as f:
                nf = int(f.nframes)
                dyn = f.chunk_exists(frame=nf - 1, name='particles/position')
                frames = range(max(0, nf - NAVG), nf) if dyn else [0]
                ps = [np.asarray(f.read_chunk(frame=i, name='particles/position'),
                                 dtype=np.float64)[csel]
                      if f.chunk_exists(frame=i, name='particles/position')
                      else pos0[csel] for i in frames]
            p = None
        if n is None:
            rs = [cc.all_pair_distances(p, L)]
        else:
            rs = [cc.all_pair_distances(q, L) for q in ps]
        hist = np.zeros(len(ctr))
        for r in rs:
            h, _ = np.histogram(r, bins=edges)
            hist += h
        g = hist / (shell * norm * len(rs))
        pk = int(np.argmax(g))
        rpk = float(ctr[pk])
        allr = np.concatenate(rs)
        core = allr[(allr > rpk - 0.35) & (allr < rpk + 0.35)]
        rms = float(np.sqrt(((core - rpk) ** 2).mean())) if len(core) else np.nan
        Z = 2.0 * float((allr < rpk + 0.3).sum()) / (nC * len(rs))
        out[label] = {'peak_r': rpk, 'peak_g': float(g[pk]),
                      'g_at_mean_spacing': float(g[np.argmin(np.abs(ctr - 2.78))]),
                      'rms_in_peak': rms, 'Z_below_peak_plus_0.3': Z,
                      'min_sep': float(allr.min()),
                      'r': ctr.tolist(), 'g': g.tolist()}
        print(f"{label:>34} {rpk:>8.3f} {g[pk]:>8.3f} "
              f"{out[label]['g_at_mean_spacing']:>9.3f} {rms:>12.4f} "
              f"{Z:>13.2f} {allr.min():>9.4f}")

    print()
    print('g(r) profile, dr=0.01 coarse-grained to 0.05, over [2.3, 3.8]:')
    keys = ['frame0 (shared initial state)', 'file 1 final', 'file 9 final',
            'file 11 final', 'file 2 final']
    print(f"{'r':>6} " + ' '.join(f'{k.split()[1][:6]:>8}' for k in keys))
    for rr in np.arange(2.30, 3.85, 0.05):
        i = int(np.argmin(np.abs(np.array(out[keys[0]]['r']) - rr)))
        row = f'{rr:>6.2f} '
        for k in keys:
            gg = np.array(out[k]['g'])
            row += f"{gg[max(0, i - 2):i + 3].mean():>8.3f} "
        print(row)

    with open('outputs/farshell.json', 'w') as fh:
        json.dump(out, fh)
    print('\nwrote outputs/farshell.json')


if __name__ == '__main__':
    main()
