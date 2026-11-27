#!/usr/bin/env python
"""Decompose the logged virial by FORCE CHANNEL across the cohort.

Why: file 5 is structurally and thermally a twin of the sound file 2 -- same
coordination, same cluster count, same percolation, zero overlaps, same
potential-energy drop, identical frame-0 fingerprint -- but its pressure falls
monotonically to about -9.5 while file 2 settles near +1.1.  A force that
changes the virial while leaving the pair ENERGY alone has to be one of the
non-conservative channels, and this build logs exactly that decomposition.

From hoomd/md/compute.py, `virial_ind_tensor` has five components in the order

    (conservative, dissipative, random, squeezing_hydro, contact)

and from hoomd/md/PotentialPairDPDThermo.h lines 371-377 each one is

    virial_ind[k] = 0.5 * dx.x * dx.y * <that channel's force_divr>

so these are the XY (shear) component of each channel's stress, NOT the
isotropic pressure.  That is still exactly what is needed here: it says which
force channel is carrying anomalous stress, even though its magnitude is a
shear component rather than a third of a trace.  Stated explicitly so nobody
reads these as pressures.
"""
import json

import numpy as np
import gsd.fl

ROOT = '/projects/props/Narges/agent-benchmark/gsd_analysis'
FILES = list(range(1, 12))
CHANNELS = ['conservative', 'dissipative', 'random', 'squeezing_hydro', 'contact']
VIND = 'log/md/compute/ThermodynamicQuantities/virial_ind_tensor'
PT = 'log/md/compute/ThermodynamicQuantities/pressure_tensor'
STEP = 'configuration/step'


def series(n):
    with gsd.fl.open(name=f'{ROOT}/{n}/Gelation-DPD.gsd', mode='r') as f:
        nf = int(f.nframes)

        def rd(i, name):
            if f.chunk_exists(frame=i, name=name):
                return np.asarray(f.read_chunk(frame=i, name=name), dtype=np.float64).ravel()
            return np.asarray(f.read_chunk(frame=0, name=name), dtype=np.float64).ravel()

        vi = np.array([rd(i, VIND) for i in range(nf)])
        pt = np.array([rd(i, PT) for i in range(nf)])
        st = np.array([int(rd(i, STEP)[0]) for i in range(nf)])
    return st, vi, pt


def main():
    out = {}
    print('virial_ind channels are the XY SHEAR component of each force channel,')
    print('not a pressure. Order: conservative, dissipative, random, squeezing, contact.')
    print()
    print('=' * 124)
    print('MEAN OVER THE LAST QUARTER OF EACH RUN')
    print('=' * 124)
    hdr = (f"{'file':>4} " + ' '.join(f'{c[:11]:>13}' for c in CHANNELS) +
           f" {'P_trace/3':>10} {'P_xy':>9}")
    print(hdr)
    for n in FILES:
        st, vi, pt = series(n)
        q = max(1, len(st) // 4)
        m = vi[-q:].mean(axis=0)
        P = ((pt[:, 0] + pt[:, 3] + pt[:, 5]) / 3.0)[-q:].mean()
        Pxy = pt[-q:, 1].mean()
        out[str(n)] = {'steps': st.tolist(),
                       'virial_ind': vi.tolist(),
                       'late_quarter_mean': dict(zip(CHANNELS, m.tolist())),
                       'P_trace_over_3_lateQ': float(P), 'P_xy_lateQ': float(Pxy)}
        print(f"{n:>4} " + ' '.join(f'{x:>13.5g}' for x in m) +
              f" {P:>10.4f} {Pxy:>9.5f}")

    print()
    print('=' * 124)
    print('FILE 2 (sound) vs FILE 5 -- per-channel ratio, and is the pressure still moving?')
    print('=' * 124)
    st2, vi2, pt2 = series(2)
    st5, vi5, pt5 = series(5)
    q = len(st2) // 4
    m2, m5 = vi2[-q:].mean(axis=0), vi5[-q:].mean(axis=0)
    for k, c in enumerate(CHANNELS):
        r = m5[k] / m2[k] if abs(m2[k]) > 1e-14 else float('inf')
        print(f"  {c:>16}: file2={m2[k]:>13.5g}  file5={m5[k]:>13.5g}  ratio={r:>10.3f}")

    print()
    for n in (2, 5, 6):
        st, vi, pt = series(n)
        P = (pt[:, 0] + pt[:, 3] + pt[:, 5]) / 3.0
        k = len(P) // 4
        sl = np.polyfit(np.arange(k, dtype=float), P[-k:], 1)[0]
        print(f"  file {n}: P first={P[0]:.4f} mid={P[len(P) // 2]:.4f} "
              f"last={P[-1]:.4f} min={P.min():.4f}  "
              f"slope over last quarter = {sl:+.5f} per frame "
              f"({'still falling' if sl < -1e-3 else 'flat'})")

    print()
    print('Pressure trace, every 15th frame, files 2 / 5 / 6 (same A0, all gelling):')
    print(f"{'step':>9} {'P(2)':>9} {'P(5)':>9} {'P(6)':>9}")
    Ps = {}
    for n in (2, 5, 6):
        st, vi, pt = series(n)
        Ps[n] = (st, (pt[:, 0] + pt[:, 3] + pt[:, 5]) / 3.0)
    for i in range(0, 151, 15):
        print(f"{Ps[2][0][i]:>9} {Ps[2][1][i]:>9.4f} {Ps[5][1][i]:>9.4f} "
              f"{Ps[6][1][i]:>9.4f}")

    with open('outputs/virialind.json', 'w') as fh:
        json.dump(out, fh)
    print('\nwrote outputs/virialind.json')


if __name__ == '__main__':
    main()
