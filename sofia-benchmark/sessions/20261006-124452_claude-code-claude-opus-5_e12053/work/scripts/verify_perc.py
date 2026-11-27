#!/usr/bin/env python
"""Independent cross-check of the winding percolation test.

colloid_analysis uses a BFS that carries integer image offsets and detects a
winding vector when the search closes a loop.  A negative percolation result is
a strong claim, so it is checked here by a completely different construction:

  * replicate the configuration 3x along the axis of interest (no periodicity
    applied along that axis, minimum image kept in the other two),
  * label connected components with scipy.sparse.csgraph.connected_components,
  * ask whether a particle and its own copy one box-length away land in the
    SAME component.  That is the definition of "connects to its own periodic
    image" written out longhand.

Also prints the density profile along each axis, which is what distinguishes a
space-filling network from a coarsened slab.
"""
import argparse
import sys
import os

import numpy as np
import gsd.hoomd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from colloid_analysis import frame_structure  # noqa: E402


def replicated_wrap_test(pos, L, axis, cutoff):
    """True if some particle is connected to its own +L image along `axis`."""
    N = len(pos)
    shifts = (-1, 0, 1)
    reps = []
    for s in shifts:
        q = pos.copy()
        q[:, axis] += s * L[axis]
        reps.append(q)
    P = np.vstack(reps)                       # 3N, block k = shift shifts[k]
    other = [d for d in range(3) if d != axis]

    iu, ju = np.triu_indices(len(P), k=1)
    d = P[ju] - P[iu]
    # periodic in the two other directions only; open along `axis`
    for dd in other:
        d[:, dd] -= np.round(d[:, dd] / L[dd]) * L[dd]
    r2 = (d * d).sum(axis=1)
    m = r2 < cutoff ** 2
    i, j = iu[m], ju[m]

    g = coo_matrix((np.ones(len(i)), (i, j)), shape=(len(P), len(P)))
    _, lab = connected_components(g, directed=False)

    centre = lab[N:2 * N]                     # shift 0 block
    up = lab[2 * N:3 * N]                     # shift +1 block
    return bool(np.any(centre == up))


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--gsd', required=True)
    p.add_argument('--frame', type=int, default=-1)
    p.add_argument('--R', type=float, default=1.0)
    p.add_argument('--bond-gap', type=float, default=0.1)
    a = p.parse_args()

    with gsd.hoomd.open(a.gsd, 'r') as t:
        n = len(t)
        idx = (n - 1) if a.frame < 0 else a.frame
        fr = t[idx]
        pos = np.array(fr.particles.position, dtype=np.float64)
        L = np.array(fr.configuration.box[:3], dtype=np.float64)
        step = int(fr.configuration.step)

    cutoff = 2.0 * a.R + a.bond_gap
    ref = frame_structure(pos, L, R=a.R, bond_gap=a.bond_gap)

    print(f'file {a.gsd}, frame {idx} of {n}, timestep {step}')
    print(f'bond cutoff {cutoff}, box {L}')
    print(f'BFS winding test        : {ref["percolates_xyz"]} (largest cluster)')
    print(f'BFS winding, any cluster: {ref["percolates_xyz_any_cluster"]}')
    ind = [replicated_wrap_test(pos, L, d, cutoff) for d in range(3)]
    print(f'replicated-image test   : {ind}')
    print(f'AGREE                   : {ind == ref["percolates_xyz_any_cluster"]}')
    print(f'n_clusters {ref["n_clusters"]}, largest_cluster_fraction '
          f'{ref["largest_cluster_fraction"]:.3f}, Z {ref["mean_coordination"]:.3f}')
    print(f'overlaps {ref["n_overlapping_pairs"]}, max interpenetration '
          f'{ref["max_interpenetration"]:.4f}')

    print('\ndensity profile (14 bins across the box, particle counts):')
    for d, name in enumerate('xyz'):
        h, _ = np.histogram(pos[:, d], bins=14, range=(-L[d] / 2, L[d] / 2))
        print(f'  {name}: {h.tolist()}  empty bins: {int((h == 0).sum())}')


if __name__ == '__main__':
    main()
