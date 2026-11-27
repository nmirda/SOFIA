#!/usr/bin/env python
"""Targeted follow-ups that the cohort table raised. Each has a stated purpose.

A. A0 is a PER-TYPE-PAIR parameter, so split the frame-0 conservative energy
   into its solvent-solvent and solvent-colloid parts.  The cohort shows
   PE_0/PE_ref = 1.1279 for file 9 and 0.1279 for file 11, and those two
   differ by exactly 1.0000.  That is what you would see if the two files
   changed the SAME per-pair term in opposite directions.  If the A-B share of
   S_E is 0.1279, the hypothesis is confirmed quantitatively.

B. rcut and A0 are degenerate in the energy of a single file, but file 7's
   stored diameters give its S_E a DIFFERENT rcut dependence.  If file 7
   differs from the reference only in the diameters -- which is the only
   metadata difference there is -- then the pair (file 1, file 7) is two
   equations in two unknowns and both can be solved for.  Reported as a
   conditional inference, clearly flagged.

C. Files 9 and 11 end with colloid coordination exactly 0.00 at the contact
   bond cutoff, 105 separate clusters, and yet an arrested MSD.  Two readings
   fit that: the colloids never moved, or they bonded at the WRONG distance
   (a Morse well sitting at a surface gap of ~1 instead of ~0 would put bonds
   at r ~ 3, outside the 2.1 contact cutoff).  Distinguish them by measuring
   the displacement from the shared frame 0 directly, and by sweeping the bond
   cutoff.

D. The solvent-solvent g(r) at the final frame, across files, to show what
   each A0 did to the fluid: a frozen glassy shell (file 4), a normal soft
   fluid, or no structure at all (files 7, 10).
"""
import json

import numpy as np
import gsd.fl
from scipy.optimize import brentq

import colloid_core as cc

ROOT = '/projects/props/Narges/agent-benchmark/gsd_analysis'
FILES = list(range(1, 12))


def read(n, frame, name, dtype=np.float64):
    with gsd.fl.open(name=f'{ROOT}/{n}/Gelation-DPD.gsd', mode='r') as f:
        if f.chunk_exists(frame=frame, name=name):
            return np.asarray(f.read_chunk(frame=frame, name=name), dtype=dtype)
        return np.asarray(f.read_chunk(frame=0, name=name), dtype=dtype)


def nframes(n):
    with gsd.fl.open(name=f'{ROOT}/{n}/Gelation-DPD.gsd', mode='r') as f:
        return int(f.nframes)


def pairs_within(pos, L, rmax, chunk=256):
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
    out = {}
    pos0 = read(1, 0, 'particles/position')
    tid = read(1, 0, 'particles/typeid', np.int64).ravel()
    L = read(1, 0, 'configuration/box').ravel()[:3]
    V = float(np.prod(L))
    csel = np.where(tid == 1)[0]
    ssel = np.where(tid == 0)[0]

    pe0 = {n: float(read(n, 0, 'log/md/compute/ThermodynamicQuantities/potential_energy').ravel()[0])
           for n in FILES}
    pe_ref = pe0[1]

    print('#' * 100)
    print('A. SPLIT OF THE FRAME-0 CONSERVATIVE ENERGY INTO A-A AND A-B')
    print('#' * 100)
    I, J, Rr = pairs_within(pos0, L, 4.2)
    both_sol = (tid[I] == 0) & (tid[J] == 0)
    one_sol = ((tid[I] == 0) ^ (tid[J] == 0))
    dia_ref = read(1, 0, 'particles/diameter').ravel()
    radsum = 0.5 * (dia_ref[I] + dia_ref[J]) - 0.5 * (tid[I] == 0) - 0.5 * (tid[J] == 0)
    h = Rr - radsum

    def SE(mask, rc):
        m = mask & (h < rc)
        hh = h[m]
        return float(((rc - hh) - (rc * rc - hh * hh) / (2.0 * rc)).sum())

    print(f"{'rcut':>6} {'S_E(A-A)':>12} {'S_E(A-B)':>12} {'S_E(tot)':>12} "
          f"{'A-B share':>10}")
    shares = {}
    for rc in [0.6, 0.7, 0.75, 0.8, 0.9, 1.0, 1.1, 1.2, 1.5, 2.0]:
        aa, ab = SE(both_sol, rc), SE(one_sol, rc)
        shares[rc] = ab / (aa + ab)
        print(f"{rc:>6} {aa:>12.5g} {ab:>12.5g} {aa + ab:>12.5g} {ab / (aa + ab):>10.5f}")
    out['AB_share_by_rcut'] = shares
    print()
    print(f"  file 9  PE_0/PE_ref = {pe0[9] / pe_ref:.5f}   (excess {pe0[9] / pe_ref - 1:.5f})")
    print(f"  file 11 PE_0/PE_ref = {pe0[11] / pe_ref:.5f}")
    print('  HYPOTHESIS: if the A-B share equals 0.1279 then file 11 = "A-A term')
    print('  switched off, A-B kept" and file 9 = "A-B term doubled".')
    # which rcut makes the A-B share equal file 11's ratio?
    try:
        rc_star = brentq(lambda rc: shares_interp(shares, rc) - pe0[11] / pe_ref,
                         0.6, 2.0)
    except Exception:
        rc_star = None
    print(f'  A-B share equals 0.1279 at rcut ~ {rc_star}')
    out['rcut_matching_AB_share'] = rc_star

    print()
    print('#' * 100)
    print('B. SOLVING rcut AND A0 FROM THE (file 1, file 7) PAIR')
    print('#' * 100)
    dia7 = read(7, 0, 'particles/diameter').ravel()
    radsum7 = 0.5 * (dia7[I] + dia7[J]) - 0.5 * (tid[I] == 0) - 0.5 * (tid[J] == 0)
    h7 = Rr - radsum7
    sol_any = (tid[I] == 0) | (tid[J] == 0)

    def SE7(rc):
        m = sol_any & (h7 < rc)
        hh = h7[m]
        return float(((rc - hh) - (rc * rc - hh * hh) / (2.0 * rc)).sum())

    def SE1(rc):
        m = sol_any & (h < rc)
        hh = h[m]
        return float(((rc - hh) - (rc * rc - hh * hh) / (2.0 * rc)).sum())

    target = pe0[7] / pe0[1]
    print(f'  PE_0(7)/PE_0(1) = {pe0[7]:.6g} / {pe0[1]:.6g} = {target:.6e}')
    print(f"{'rcut':>6} {'S_E1':>12} {'S_E7':>12} {'ratio':>13} {'A0=PE/S_E1':>12}")
    best = None
    for rc in [0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.5, 1.8, 2.0]:
        s1, s7 = SE1(rc), SE7(rc)
        ratio = s7 / s1 if s1 else float('nan')
        print(f"{rc:>6} {s1:>12.5g} {s7:>12.5g} {ratio:>13.4e} {pe0[1] / s1:>12.4f}")
    try:
        rc_sol = brentq(lambda rc: SE7(rc) / SE1(rc) - target, 0.65, 2.5)
        a0_sol = pe0[1] / SE1(rc_sol)
        print(f'\n  SOLVED (conditional on file 7 differing ONLY in the diameters):')
        print(f'     rcut = {rc_sol:.4f}   A0 = {a0_sol:.4f}')
        out['solved_rcut'] = float(rc_sol)
        out['solved_A0'] = float(a0_sol)
        best = (rc_sol, a0_sol)
    except Exception as e:
        print(f'  no bracketed solution: {e}')
    if best:
        print(f'  Check: at this rcut the A-B share of S_E is '
              f'{SE(one_sol, best[0]) / (SE(both_sol, best[0]) + SE(one_sol, best[0])):.5f}')

    print()
    print('#' * 100)
    print('C. DID THE COLLOIDS MOVE AT ALL?  (displacement from the SHARED frame 0)')
    print('#' * 100)
    print(f"{'file':>4} {'rms disp/R':>11} {'rms disp COMrm':>14} {'max disp/R':>11} "
          f"{'frac moved>1R':>14} {'Z@2.1':>7} {'Z@2.5':>7} {'Z@3.0':>7} "
          f"{'Z@3.2':>7} {'Z@3.5':>7} {'perc@3.2':>9}")
    rows = {}
    for n in FILES:
        nf = nframes(n)
        with gsd.fl.open(name=f'{ROOT}/{n}/Gelation-DPD.gsd', mode='r') as f:
            pos_dyn = f.chunk_exists(frame=nf - 1, name='particles/position')
        pL = read(n, nf - 1, 'particles/position')
        iL = read(n, nf - 1, 'particles/image')
        u0 = cc.unwrap(pos0[csel], read(n, 0, 'particles/image')[csel], L)
        uL = cc.unwrap(pL[csel], iL[csel], L)
        d = uL - u0
        rms = float(np.sqrt((d * d).sum(axis=1).mean()))
        dc = d - d.mean(axis=0)
        rms_c = float(np.sqrt((dc * dc).sum(axis=1).mean()))
        mx = float(np.sqrt((d * d).sum(axis=1)).max())
        frac = float((np.sqrt((d * d).sum(axis=1)) > 1.0).mean())

        zs = {}
        for rc in (2.1, 2.5, 3.0, 3.2, 3.5):
            i2, j2, nij2, r2 = cc.pair_list(pL[csel], L, rc)
            zs[rc] = 2.0 * len(i2) / len(csel)
        i2, j2, nij2, r2 = cc.pair_list(pL[csel], L, 3.2)
        _, sizes, perc = cc.clusters_with_winding(len(csel), i2, j2, nij2)
        cb = int(np.argmax(sizes))
        p32 = ''.join('xyz'[k] if perc[cb][k] else '-' for k in range(3))

        rows[n] = {'rms_disp_in_R': rms, 'rms_disp_com_removed': rms_c,
                   'max_disp_in_R': mx, 'frac_moved_gt_1R': frac,
                   'Z_by_cutoff': zs, 'percolates_at_3.2': p32,
                   'lcc_frac_at_3.2': float(sizes[cb]) / len(csel),
                   'positions_dynamic': bool(pos_dyn)}
        print(f"{n:>4} {rms:>11.3f} {rms_c:>14.3f} {mx:>11.3f} {frac:>14.3f} "
              f"{zs[2.1]:>7.2f} {zs[2.5]:>7.2f} {zs[3.0]:>7.2f} {zs[3.2]:>7.2f} "
              f"{zs[3.5]:>7.2f} {p32:>9}")
    out['colloid_displacement'] = rows
    print('  (file 6 must read 0.000 by construction: its positions are frame 0.)')

    print()
    print('#' * 100
          )
    print('D. SOLVENT-SOLVENT g(r) AT THE FINAL FRAME')
    print('#' * 100)
    print(f"{'file':>4} {'minsep':>8} {'g(0.05)':>9} {'g(0.25)':>9} {'g(0.45)':>9} "
          f"{'g(0.65)':>9} {'g(0.85)':>9} {'g(1.05)':>9} {'peak r':>7} {'peak g':>8}")
    gss = {}
    for n in FILES:
        nf = nframes(n)
        pL = read(n, nf - 1, 'particles/position')
        sub = ssel[::4]
        r = cc.all_pair_distances(pL[sub], L)
        rr, g, _ = cc.gofr(r, len(sub), len(sub), V, 3.0, 0.1, True)
        pick = lambda x: g[np.argmin(np.abs(rr - x))]
        gss[n] = {'r': rr.tolist(), 'g': g.tolist(), 'min_sep': float(r.min())}
        print(f"{n:>4} {r.min():>8.4f} {pick(0.05):>9.3f} {pick(0.25):>9.3f} "
              f"{pick(0.45):>9.3f} {pick(0.65):>9.3f} {pick(0.85):>9.3f} "
              f"{pick(1.05):>9.3f} {rr[int(np.argmax(g))]:>7.2f} {g.max():>8.3f}")
    out['gofr_solvent_solvent_final'] = gss

    with open('outputs/deepdive.json', 'w') as fh:
        json.dump(out, fh)
    print('\nwrote outputs/deepdive.json')


def shares_interp(shares, rc):
    ks = sorted(shares)
    return float(np.interp(rc, ks, [shares[k] for k in ks]))


if __name__ == '__main__':
    main()
