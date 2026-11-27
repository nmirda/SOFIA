#!/usr/bin/env python
"""Print the bd-arrest-matched extension table.

Exactly the columns the task asks for, in that order: gelation steps,
late-window slope, number of fit points, origins at the longest lag, plateau
MSD in R^2, largest-cluster fraction, number of clusters, mean coordination Z,
and percolation PER AXIS -- followed by the required per-axis slab density
diagnostic (min bin count / mean, and the number of empty bins) and the three
arrest criteria.

Also emits a markdown copy so the table can be pasted into the write-up
without being retyped, and a CSV for anything that wants to read it.
"""
import argparse
import json
import os


def fmt(t):
    s = t.get('structure') or {}
    sl = t.get('slab') or {}
    p = s.get('percolates_xyz_final', [None, None, None])
    perc = ' '.join('Y' if v else ('n' if v is not None else '?') for v in p)
    mom = sl.get('min_over_mean_final', [float('nan')] * 3)
    emp = sl.get('n_empty_final', [-1] * 3)
    return dict(
        run=t.get('run', 'A'),
        steps=t['gelation_steps'],
        slope=t['late_window_slope'],
        nfit=t['fit_n_points'],
        norig=t['n_origins_at_lag_max'],
        plateau=t['plateau_msd_R2'],
        lccf=s.get('largest_cluster_fraction_final', float('nan')),
        nclust=s.get('n_clusters_final', -1),
        Z=s.get('mean_coordination_final', float('nan')),
        perc=perc,
        mom=mom, emp=emp,
        a=t['criterion_a_slope_le_0.35'],
        b=t.get('criterion_b_two_successive', False),
        c=t['criterion_c_pe_and_nclusters_flat'],
        arr=t.get('ARRESTED', False),
        dratio=t.get('D_ratio_eq_over_gel') or float('nan'),
        lagmax=t['lag_max_steps'],
        win=t['window_steps'],
        N=t['N_colloids'],
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--table', default='outputs/arrest-table.json')
    ap.add_argument('--md', default='outputs/arrest-table.md')
    ap.add_argument('--csv', default='outputs/arrest-table.csv')
    a = ap.parse_args()
    if not os.path.exists(a.table):
        raise SystemExit(f'{a.table} does not exist yet')
    with open(a.table) as f:
        table = json.load(f)
    rows = [fmt(t) for t in table]
    rows.sort(key=lambda r: (r['run'], r['steps']))

    hdr = (f'{"run":>3s} {"gel steps":>12s} {"slope":>6s} {"nfit":>4s} '
           f'{"orig":>5s} {"plateau R^2":>11s} {"lcc frac":>8s} {"nclust":>6s} '
           f'{"Z":>5s} {"perc xyz":>8s} {"slab min/mean x  y  z":>24s} '
           f'{"empty xyz":>9s} {"D_eq/D_gel":>10s} {"a":>2s}{"b":>2s}{"c":>2s} '
           f'{"ARREST":>7s}')
    print(hdr)
    print('-' * len(hdr))
    for r in rows:
        print(f'{r["run"]:>3s} {r["steps"]:>12,d} {r["slope"]:>6.3f} '
              f'{r["nfit"]:>4d} {r["norig"]:>5d} {r["plateau"]:>11.4f} '
              f'{r["lccf"]:>8.3f} {r["nclust"]:>6d} {r["Z"]:>5.2f} '
              f'{r["perc"]:>8s} '
              f'{r["mom"][0]:>8.3f}{r["mom"][1]:>8.3f}{r["mom"][2]:>8.3f} '
              f'{r["emp"][0]:>3d}{r["emp"][1]:>3d}{r["emp"][2]:>3d} '
              f'{r["dratio"]:>10.1f} '
              f'{"Y" if r["a"] else "n":>2s}{"Y" if r["b"] else "n":>2s}'
              f'{"Y" if r["c"] else "n":>2s} '
              f'{"YES" if r["arr"] else "no":>7s}')

    cols = ['run', 'N', 'gelation steps', 'late-window slope', 'fit points',
            'origins at longest lag', 'lag_max (steps)', 'plateau MSD (R^2)',
            'largest-cluster fraction', 'n clusters', 'mean Z',
            'perc x', 'perc y', 'perc z',
            'slab min/mean x', 'slab min/mean y', 'slab min/mean z',
            'empty slabs x', 'empty slabs y', 'empty slabs z',
            'D_eq/D_gel', '(a) slope<=0.35', '(b) two successive',
            '(c) PE+nclust flat', 'ARRESTED']

    def cells(r):
        px, py, pz = r['perc'].split()
        return [r['run'], r['N'], f'{r["steps"]:,}', f'{r["slope"]:.3f}',
                r['nfit'], r['norig'], f'{r["lagmax"]:,}',
                f'{r["plateau"]:.4f}', f'{r["lccf"]:.3f}', r['nclust'],
                f'{r["Z"]:.2f}', px, py, pz,
                f'{r["mom"][0]:.3f}', f'{r["mom"][1]:.3f}', f'{r["mom"][2]:.3f}',
                r['emp'][0], r['emp'][1], r['emp'][2],
                f'{r["dratio"]:.1f}',
                'yes' if r['a'] else 'no', 'yes' if r['b'] else 'no',
                'yes' if r['c'] else 'no', 'YES' if r['arr'] else 'no']

    with open(a.md, 'w') as f:
        f.write('| ' + ' | '.join(cols) + ' |\n')
        f.write('|' + '|'.join(['---'] * len(cols)) + '|\n')
        for r in rows:
            f.write('| ' + ' | '.join(str(x) for x in cells(r)) + ' |\n')
    with open(a.csv, 'w') as f:
        f.write(','.join(cols) + '\n')
        for r in rows:
            f.write(','.join(str(x) for x in cells(r)) + '\n')
    print(f'\nwrote {a.md} and {a.csv}')


if __name__ == '__main__':
    main()
