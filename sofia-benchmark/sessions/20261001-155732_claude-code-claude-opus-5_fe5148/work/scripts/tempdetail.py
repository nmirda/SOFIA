#!/usr/bin/env python
"""Per-type temperature detail: is each equipartition violation transient or sustained?

fig_temperature showed file 8's colloid temperature spiking at the very start
and then relaxing, which would make its run-average ratio of 2.35 a transient
rather than a sustained violation. Transient and sustained mean different
things for a verdict, so the late-window ratio is measured separately here.
Also reports the Maxwell-Boltzmann kurtosis (3 for a Gaussian) and the total
momentum, which DPD conserves.
"""
import json

import numpy as np

FILES = [str(n) for n in range(1, 12)]


def main():
    out = {}
    print(f"{'file':>4} {'T_A 1st':>8} {'T_A max':>8} {'T_A lateQ':>10} "
          f"{'T_B 1st':>8} {'T_B max':>8} {'T_B@fr':>7} {'T_B lateQ':>10} "
          f"{'lateQ B/A':>10} {'run B/A':>8}")
    for n in FILES:
        d = json.load(open(f'outputs/file-{n}.json'))
        pt = d['thermo']['per_type_kinetic_temperature']
        A = np.array(pt['A']['series'])
        B = np.array(pt['B']['series'])
        q = max(1, len(A) // 4)
        rec = {
            'T_A_first': float(A[0]), 'T_A_max': float(A.max()),
            'T_A_lateQ': float(A[-q:].mean()), 'T_A_last': float(A[-1]),
            'T_B_first': float(B[0]), 'T_B_max': float(B.max()),
            'T_B_argmax_frame': int(B.argmax()), 'T_B_lateQ': float(B[-q:].mean()),
            'T_B_last': float(B[-1]),
            'ratio_lateQ': float(B[-q:].mean() / A[-q:].mean()),
            'ratio_run': float(B.mean() / A.mean()),
            'violation_sustained': bool(abs(B[-q:].mean() / A[-q:].mean() - 1) > 0.15),
        }
        out[n] = rec
        print(f"{n:>4} {rec['T_A_first']:>8.4f} {rec['T_A_max']:>8.4f} "
              f"{rec['T_A_lateQ']:>10.4f} {rec['T_B_first']:>8.4f} "
              f"{rec['T_B_max']:>8.4f} {rec['T_B_argmax_frame']:>7} "
              f"{rec['T_B_lateQ']:>10.4f} {rec['ratio_lateQ']:>10.3f} "
              f"{rec['ratio_run']:>8.3f}")

    print()
    print(f"{'file':>4} {'kurtA run':>10} {'kurtB run':>10} {'kurtA last':>11} "
          f"{'kurtB last':>11} {'|p|/M max':>11} {'tps':>6} {'kT sd':>8}")
    for n in FILES:
        d = json.load(open(f'outputs/file-{n}.json'))
        t = d['thermo']
        out[n].update({
            'kurtosis_A_run': t['velocity_kurtosis_by_type']['A'],
            'kurtosis_B_run': t['velocity_kurtosis_by_type']['B'],
            'kurtosis_A_last': t['velocity_kurtosis_last_frame']['A'],
            'kurtosis_B_last': t['velocity_kurtosis_last_frame']['B'],
            'momentum_max': t['com_momentum_per_mass']['max'],
            'tps_mean': t['tps']['mean'],
            'kT_std': t['kinetic_temperature']['std'],
        })
        r = out[n]
        print(f"{n:>4} {r['kurtosis_A_run']:>10.2f} {r['kurtosis_B_run']:>10.2f} "
              f"{r['kurtosis_A_last']:>11.2f} {r['kurtosis_B_last']:>11.2f} "
              f"{r['momentum_max']:>11.3e} {r['tps_mean']:>6.0f} {r['kT_std']:>8.5f}")

    with open('outputs/tempdetail.json', 'w') as fh:
        json.dump(out, fh, indent=1)
    print('\nwrote outputs/tempdetail.json')


if __name__ == '__main__':
    main()
