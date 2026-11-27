#!/usr/bin/env python
"""Per-frame chunk-presence audit + logged-thermo summary for the cohort.

Written because file 6 has the same frame count, frame range and chunk-name
set as the nine same-sized files but is 9.75 MB smaller, and 9.75 MB is almost
exactly 151 frames x 5377 particles x 3 x 4 bytes -- the size of ONE (N,3)
float32 per-particle chunk over the whole trajectory. find_matching_chunk_names
reports names present anywhere in the file, so it cannot see a chunk that is
written in frame 0 and then omitted. This checks every frame explicitly.
"""
import json
import sys

import numpy as np
import gsd.fl

ROOT = '/projects/props/Narges/agent-benchmark/gsd_analysis'
PER_PARTICLE = ['particles/position', 'particles/velocity', 'particles/image',
                'particles/typeid', 'particles/diameter', 'particles/mass',
                'particles/N']
LOGS = {
    'kT': 'log/md/compute/ThermodynamicQuantities/kinetic_temperature',
    'pe': 'log/md/compute/ThermodynamicQuantities/potential_energy',
    'ptensor': 'log/md/compute/ThermodynamicQuantities/pressure_tensor',
    'virial': 'log/md/compute/ThermodynamicQuantities/virial_ind_tensor',
    'tps': 'log/Simulation/tps',
}


def audit(path):
    out = {}
    with gsd.fl.open(name=path, mode='r') as f:
        nf = int(f.nframes)
        out['nframes'] = nf
        pres = {}
        for name in PER_PARTICLE + list(LOGS.values()):
            flags = [bool(f.chunk_exists(frame=i, name=name)) for i in range(nf)]
            pres[name] = {
                'n_present': int(sum(flags)),
                'frame0': flags[0],
                'all': bool(all(flags)),
                'first_missing': (flags.index(False) if not all(flags) else None),
            }
        out['presence'] = pres

        # logged series (resolving GSD frame-0 default fallback)
        def rd(i, name):
            if f.chunk_exists(frame=i, name=name):
                return np.asarray(f.read_chunk(frame=i, name=name), dtype=np.float64).ravel()
            if f.chunk_exists(frame=0, name=name):
                return np.asarray(f.read_chunk(frame=0, name=name), dtype=np.float64).ravel()
            return None

        ser = {}
        for key, name in LOGS.items():
            rows = [rd(i, name) for i in range(nf)]
            if any(r is None for r in rows):
                ser[key] = None
            else:
                ser[key] = np.array(rows)
        out['series'] = {k: (v.tolist() if v is not None else None) for k, v in ser.items()}
    return out


def summ(a):
    a = np.asarray(a, dtype=np.float64)
    fin = np.isfinite(a)
    return {
        'mean': float(np.nanmean(a[fin])) if fin.any() else None,
        'std': float(np.nanstd(a[fin])) if fin.any() else None,
        'first': float(a[0]), 'last': float(a[-1]),
        'min': float(np.min(a[fin])) if fin.any() else None,
        'max': float(np.max(a[fin])) if fin.any() else None,
        'n_nonfinite': int((~fin).sum()),
    }


def main():
    allout = {}
    for n in range(1, 12):
        allout[str(n)] = audit(f'{ROOT}/{n}/Gelation-DPD.gsd')

    with open(sys.argv[1] if len(sys.argv) > 1 else 'outputs/chunkaudit.json', 'w') as fh:
        json.dump(allout, fh)

    print('=== per-frame chunk presence (n_present / nframes) ===')
    names = PER_PARTICLE + list(LOGS.values())
    print(f"{'chunk':<58}" + ''.join(f'{n:>7}' for n in range(1, 12)))
    for name in names:
        row = f'{name:<58}'
        for n in range(1, 12):
            p = allout[str(n)]['presence'][name]
            row += f"{p['n_present']:>4}/{allout[str(n)]['nframes']:<3}"
        print(row)

    print()
    print('=== logged thermo summary ===')
    for n in range(1, 12):
        o = allout[str(n)]
        s = o['series']
        kT = summ(np.array(s['kT']).ravel())
        pe = summ(np.array(s['pe']).ravel())
        pt = np.array(s['ptensor'])
        # HOOMD pressure_tensor order: xx, xy, xz, yy, yz, zz
        P = (pt[:, 0] + pt[:, 3] + pt[:, 5]) / 3.0
        Ps = summ(P)
        tps = summ(np.array(s['tps']).ravel())
        print(f"[{n:>2}] nfr={o['nframes']:>4}  "
              f"kT mean={kT['mean']:.4f} sd={kT['std']:.4f} "
              f"first={kT['first']:.4f} last={kT['last']:.4f} "
              f"min={kT['min']:.4f} max={kT['max']:.4f} nf={kT['n_nonfinite']}")
        print(f"      PE mean={pe['mean']:.4g} first={pe['first']:.4g} last={pe['last']:.4g} "
              f"min={pe['min']:.4g} max={pe['max']:.4g} nf={pe['n_nonfinite']}")
        print(f"      P  mean={Ps['mean']:.4g} first={Ps['first']:.4g} last={Ps['last']:.4g} "
              f"min={Ps['min']:.4g} max={Ps['max']:.4g} nf={Ps['n_nonfinite']}   "
              f"tps mean={tps['mean']:.1f}")


if __name__ == '__main__':
    main()
