#!/usr/bin/env python
"""Cohort reconnaissance: GSD metadata only, no physics.

Reads header-level chunks from all eleven trajectories so the battery that
follows can be designed against what the files actually contain rather than
against an assumption. Deliberately cheap: step/box/N/typeid/diameter/mass
only, plus the logged thermo scalars, which are 1-6 floats per frame.

Prints one block per file plus a cohort comparison of the quantities that
should be identical across a cohort of the same nominal system.
"""
import json
import sys

import numpy as np
import gsd.fl

ROOT = '/projects/props/Narges/agent-benchmark/gsd_analysis'
LOGKEYS = [
    'log/Simulation/tps',
    'log/md/compute/ThermodynamicQuantities/kinetic_temperature',
    'log/md/compute/ThermodynamicQuantities/potential_energy',
    'log/md/compute/ThermodynamicQuantities/pressure_tensor',
    'log/md/compute/ThermodynamicQuantities/virial_ind_tensor',
]


def chunk(f, frame, name):
    if f.chunk_exists(frame=frame, name=name):
        return f.read_chunk(frame=frame, name=name)
    if frame != 0 and f.chunk_exists(frame=0, name=name):
        return f.read_chunk(frame=0, name=name)
    return None


def recon(path):
    out = {}
    with gsd.fl.open(name=path, mode='r') as f:
        nf = int(f.nframes)
        out['nframes'] = nf
        out['schema'] = [f.schema, list(f.schema_version)]
        out['application'] = f.application
        names = sorted(f.find_matching_chunk_names(''))
        out['chunks'] = names

        steps = np.array([int(np.asarray(chunk(f, i, 'configuration/step')).ravel()[0])
                          for i in range(nf)], dtype=np.int64)
        out['first_step'] = int(steps[0])
        out['last_step'] = int(steps[-1])
        d = np.diff(steps)
        out['period_uniform'] = bool(len(d) and np.all(d == d[0]))
        out['period'] = int(d[0]) if len(d) else None
        out['periods_unique'] = sorted(set(int(x) for x in d))[:12]
        out['steps_monotonic'] = bool(np.all(d > 0)) if len(d) else True

        # N and box: are they constant over the trajectory?
        Ns = [int(np.asarray(chunk(f, i, 'particles/N')).ravel()[0]) for i in range(nf)]
        out['N_first'] = Ns[0]
        out['N_last'] = Ns[-1]
        out['N_constant'] = bool(len(set(Ns)) == 1)
        out['N_unique'] = sorted(set(Ns))[:12]

        boxes = np.array([np.asarray(chunk(f, i, 'configuration/box'),
                                     dtype=np.float64).ravel() for i in range(nf)])
        out['box_first'] = boxes[0].tolist()
        out['box_last'] = boxes[-1].tolist()
        out['box_constant'] = bool(np.allclose(boxes, boxes[0]))
        out['dimensions'] = int(np.asarray(chunk(f, 0, 'configuration/dimensions')).ravel()[0])

        traw = chunk(f, 0, 'particles/types')
        types = [bytes(row).split(b'\x00')[0].decode() for row in np.asarray(traw)]
        out['types'] = types

        tid = np.asarray(chunk(f, 0, 'particles/typeid')).ravel()
        tid_last = np.asarray(chunk(f, nf - 1, 'particles/typeid')).ravel()
        out['type_counts_first'] = {types[k]: int((tid == k).sum()) for k in range(len(types))}
        out['type_counts_last'] = {types[k]: int((tid_last == k).sum()) for k in range(len(types))}
        out['typeid_constant'] = bool(len(tid) == len(tid_last) and np.all(tid == tid_last))

        dia = np.asarray(chunk(f, 0, 'particles/diameter')).ravel()
        mas = np.asarray(chunk(f, 0, 'particles/mass')).ravel()
        out['diameter_by_type'] = {}
        out['mass_by_type'] = {}
        for k, t in enumerate(types):
            m = tid == k
            if m.sum():
                out['diameter_by_type'][t] = [float(dia[m].min()), float(dia[m].max())]
                out['mass_by_type'][t] = [float(mas[m].min()), float(mas[m].max())]

        # implied volume fraction of each type from stored diameters
        V = float(boxes[0][0] * boxes[0][1] * boxes[0][2])
        out['box_volume'] = V
        out['phi_by_type'] = {}
        for k, t in enumerate(types):
            m = tid == k
            if m.sum():
                vol = float((np.pi / 6.0 * dia[m] ** 3).sum())
                out['phi_by_type'][t] = vol / V
        out['number_density_total'] = len(tid) / V

        # logged scalars: full series for the cheap ones
        out['log_present'] = {k: bool(f.chunk_exists(frame=0, name=k)) for k in LOGKEYS}
        series = {}
        for k in LOGKEYS:
            if not f.chunk_exists(frame=0, name=k):
                continue
            vals = []
            for i in range(nf):
                a = chunk(f, i, k)
                vals.append(np.asarray(a, dtype=np.float64).ravel().tolist())
            series[k.split('/')[-1]] = vals
        out['log_series'] = series
    return out


def main():
    allout = {}
    for n in range(1, 12):
        path = f'{ROOT}/{n}/Gelation-DPD.gsd'
        try:
            allout[str(n)] = recon(path)
        except Exception as e:  # a corrupt file is itself a finding
            allout[str(n)] = {'error': f'{type(e).__name__}: {e}'}
            print(f'[{n}] READ ERROR {type(e).__name__}: {e}')

    with open(sys.argv[1] if len(sys.argv) > 1 else 'outputs/recon.json', 'w') as fh:
        json.dump(allout, fh, indent=1)

    hdr = (f"{'file':>4} {'nfr':>5} {'first':>8} {'last':>10} {'period':>8} {'unif':>5} "
           f"{'N':>6} {'Nconst':>6} {'types':>12} {'boxL':>9} {'boxconst':>8}")
    print(hdr)
    print('-' * len(hdr))
    for n in range(1, 12):
        o = allout[str(n)]
        if 'error' in o:
            print(f'{n:>4} ERROR {o["error"]}')
            continue
        tc = ','.join(f'{k}:{v}' for k, v in o['type_counts_first'].items())
        print(f"{n:>4} {o['nframes']:>5} {o['first_step']:>8} {o['last_step']:>10} "
              f"{str(o['period']):>8} {str(o['period_uniform']):>5} {o['N_first']:>6} "
              f"{str(o['N_constant']):>6} {tc:>12} {o['box_first'][0]:>9.4f} "
              f"{str(o['box_constant']):>8}")

    print()
    print('--- diameters / masses / phi by type ---')
    for n in range(1, 12):
        o = allout[str(n)]
        if 'error' in o:
            continue
        print(f"[{n}] dia={o['diameter_by_type']} mass={o['mass_by_type']}")
        print(f"     phi={ {k: round(v, 6) for k, v in o['phi_by_type'].items()} } "
              f"rho={o['number_density_total']:.4f} V={o['box_volume']:.2f} "
              f"box={[round(x, 4) for x in o['box_first']]}")

    print()
    print('--- chunk-set differences vs file 1 ---')
    ref = set(allout['1'].get('chunks', []))
    for n in range(1, 12):
        o = allout[str(n)]
        if 'error' in o:
            continue
        s = set(o['chunks'])
        print(f"[{n}] missing={sorted(ref - s)} extra={sorted(s - ref)}")


if __name__ == '__main__':
    main()
