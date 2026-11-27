#!/usr/bin/env python
"""Copy one frame out of a trajectory into a single-frame gsd, so the gelation
run can start from the configuration that the equilibration criterion actually
certified (rather than from whatever happened to be the last frame).

The frame is selected by TIMESTEP, and the written frame keeps that timestep.
"""
import argparse

import gsd.hoomd


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--gsd', required=True)
    p.add_argument('--step', type=int, required=True)
    p.add_argument('--out', required=True)
    a = p.parse_args()

    chosen = None
    with gsd.hoomd.open(a.gsd, mode='r') as t:
        for i, fr in enumerate(t):
            if int(fr.configuration.step) == a.step:
                chosen = (i, fr)
                break
        if chosen is None:
            raise SystemExit(f'step {a.step} not present in {a.gsd}')
        i, fr = chosen
        out = gsd.hoomd.Frame()
        out.configuration.step = int(fr.configuration.step)
        out.configuration.box = list(fr.configuration.box)
        out.particles.N = int(fr.particles.N)
        out.particles.types = list(fr.particles.types)
        out.particles.typeid = fr.particles.typeid
        out.particles.position = fr.particles.position
        out.particles.velocity = fr.particles.velocity
        out.particles.image = fr.particles.image
        out.particles.mass = fr.particles.mass
        out.particles.diameter = fr.particles.diameter
        with gsd.hoomd.open(a.out, mode='w') as g:
            g.append(out)

    print(f'extracted frame index {i} (step {a.step}) from {a.gsd} -> {a.out}')


if __name__ == '__main__':
    main()
