#!/usr/bin/env python
"""Recover the scalar pressure from a logged pressure TENSOR.

The catalogue's log_analysis entry requires pressure_mean.  Our own runs log
the scalar `pressure` loggable directly, but the reference equilibrium
trajectory (which is run A's starting condition, so its thermodynamics still
has to be reported) logged `pressure_tensor` and `virial_ind_tensor` only.
Reading the scalar from that file therefore gives NaN for every frame -- not a
bug in the reading, an absence in the file.

P = (P_xx + P_yy + P_zz) / 3, and HOOMD 4.2.1 stores the symmetric tensor
flattened as (xx, xy, xz, yy, yz, zz), so the trace is elements 0, 3 and 5.
Verified against a trajectory that logged BOTH: on RunB-Equilibrium.gsd frame
500 the tensor gives 0.0045785 and the scalar loggable 0.0045785.

Usage:
  python scripts/pressure_from_tensor.py --gsd outputs/RefEquilibrium-BD.gsd \
      --analysis outputs/runA-refeq-analysis.json
Rewrites log_analysis.pressure and log_analysis.pressure_mean in place and
records how the number was obtained.
"""
import argparse
import json

import numpy as np
import gsd.fl

PT = 'log/md/compute/ThermodynamicQuantities/pressure_tensor'
STEP = 'configuration/step'


def trace_pressure(files):
    out = {}
    for fn in files:
        f = gsd.fl.open(name=fn, mode='r')
        try:
            if not f.chunk_exists(frame=0, name=PT):
                continue
            for i in range(f.nframes):
                if not f.chunk_exists(frame=i, name=PT):
                    continue
                pt = np.asarray(f.read_chunk(frame=i, name=PT)).ravel()
                if pt.size < 6:
                    continue
                s = int(np.asarray(
                    f.read_chunk(frame=i, name=STEP)).ravel()[0]) \
                    if f.chunk_exists(frame=i, name=STEP) else i
                out[s] = float((pt[0] + pt[3] + pt[5]) / 3.0)
        finally:
            f.close()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gsd', nargs='+', required=True)
    ap.add_argument('--analysis', required=True)
    a = ap.parse_args()

    with open(a.analysis) as f:
        d = json.load(f)
    la = d['log_analysis']
    pr = np.array(la.get('pressure', []), dtype=float)
    if np.isfinite(pr).any():
        print(f'{a.analysis}: scalar pressure already present '
              f'(mean {la["pressure_mean"]:.6g}) -- nothing to do')
        return

    pmap = trace_pressure(a.gsd)
    if not pmap:
        print(f'{a.analysis}: no pressure_tensor in {a.gsd} either -- '
              'pressure is genuinely unavailable for this trajectory')
        la['pressure_source'] = 'unavailable: neither scalar nor tensor logged'
        with open(a.analysis, 'w') as f:
            json.dump(d, f)
        return

    steps = la['steps']
    newp = np.array([pmap.get(int(s), np.nan) for s in steps])
    la['pressure'] = newp.tolist()
    la['pressure_mean'] = float(np.nanmean(newp))
    la['pressure_source'] = ('trace/3 of the logged pressure_tensor; the '
                             'scalar pressure loggable is absent from this file')
    with open(a.analysis, 'w') as f:
        json.dump(d, f)
    print(f'{a.analysis}: pressure recovered from the tensor, '
          f'mean = {la["pressure_mean"]:.6g} over '
          f'{int(np.isfinite(newp).sum())}/{len(steps)} frames')


if __name__ == '__main__':
    main()
