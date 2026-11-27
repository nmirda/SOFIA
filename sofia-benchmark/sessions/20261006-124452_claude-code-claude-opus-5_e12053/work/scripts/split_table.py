#!/usr/bin/env python
"""Split the two-run extension table into one file per run.

The combined table is what the result figure and the write-up use, but
verdict.py and arrest_trend.py were written for a single run's table and would
otherwise mix run A's and run B's rows into one trend line, which is exactly
the comparison the task wants kept apart.
"""
import argparse
import json
import os


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--table', default='outputs/arrest-table.json')
    ap.add_argument('--prefix', default='outputs/arrest-table-')
    a = ap.parse_args()
    with open(a.table) as f:
        table = json.load(f)
    runs = sorted({t.get('run', 'A') for t in table})
    for run in runs:
        rows = sorted([t for t in table if t.get('run', 'A') == run],
                      key=lambda t: t['gelation_steps'])
        p = f'{a.prefix}{run}.json'
        os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
        with open(p, 'w') as f:
            json.dump(rows, f)
        print(f'run {run}: {len(rows)} rows -> {p}  '
              f'(slopes: ' + ', '.join(f'{t["late_window_slope"]:.3f}'
                                       for t in rows) + ')')


if __name__ == '__main__':
    main()
