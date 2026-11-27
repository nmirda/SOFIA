#!/usr/bin/env python
"""Copy a single frame out of a trajectory into a one-frame GSD.

Rendering the 68 MB, 3001-frame gelation trajectory directly gets the OVITO
process OOM-killed on the login node; the renderer only ever needs one frame,
so pull that frame out first and render the small file.
"""
import argparse

import gsd.hoomd


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--gsd', required=True)
    p.add_argument('--frame', type=int, default=-1)
    p.add_argument('--out', required=True)
    a = p.parse_args()

    with gsd.hoomd.open(a.gsd, 'r') as t:
        n = len(t)
        i = (n + a.frame) if a.frame < 0 else a.frame
        snap = t[i]
        step = snap.configuration.step
        with gsd.hoomd.open(a.out, 'w') as o:
            o.append(snap)
    print(f'{a.gsd}: {n} frames -> frame {i} (timestep {step}) -> {a.out}')


if __name__ == '__main__':
    main()
