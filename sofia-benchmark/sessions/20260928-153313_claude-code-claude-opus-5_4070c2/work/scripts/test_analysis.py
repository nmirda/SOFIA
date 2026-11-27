#!/usr/bin/env python
"""Self-tests for colloid_analysis: the winding percolation test is the piece
most easily got wrong, so check it against configurations whose answer is known
by construction.  Cheap enough for the login node.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from colloid_analysis import frame_structure, msd_all_origins, pair_list

L = np.array([20.0, 20.0, 20.0])
R = 1.0
BOND = 2.0 * R + 0.1          # 2.1
SPACING = 2.05                # inside the bond cutoff


def wrap(p):
    return p - np.round(p / L) * L


def report(name, res, expect):
    got = res['percolates_xyz']
    ok = got == expect
    print(f'{"PASS" if ok else "FAIL"}  {name}: percolates_xyz={got} expected={expect} '
          f'(nclust={res["n_clusters"]}, lccf={res["largest_cluster_fraction"]:.3f})')
    return ok


def main():
    ok = True

    # 1. compact blob that does NOT touch its own image: no percolation
    g = np.arange(5) * SPACING
    blob = np.array([[x, y, z] for x in g for y in g for z in g]) - g[-1] / 2
    ok &= report('compact 5x5x5 blob', frame_structure(wrap(blob), L, R), [False, False, False])

    # 2. chain spanning x and closing on its own image: percolates in x only
    n = int(round(L[0] / SPACING))
    sp = L[0] / n                              # exact commensurate spacing
    chain = np.zeros((n, 3))
    chain[:, 0] = np.arange(n) * sp - L[0] / 2
    ok &= report('x-spanning ring', frame_structure(wrap(chain), L, R), [True, False, False])

    # 3. two orthogonal rings sharing a particle: percolates in x and y
    chain2 = np.zeros((n, 3))
    chain2[:, 1] = np.arange(n) * sp - L[1] / 2
    chain2[:, 0] = chain[0, 0]
    cross = np.vstack([chain, chain2])
    ok &= report('x+y rings', frame_structure(wrap(cross), L, R), [True, True, False])

    # 4. three orthogonal rings: percolates in all three
    chain3 = np.zeros((n, 3))
    chain3[:, 2] = np.arange(n) * sp - L[2] / 2
    chain3[:, 0] = chain[0, 0]
    chain3[:, 1] = chain2[0, 1]
    tri = np.vstack([cross, chain3])
    ok &= report('x+y+z rings', frame_structure(wrap(tri), L, R), [True, True, True])

    # 5. a slab whose bounding box spans most of the cell in x and y but which
    #    is NOT bonded to its own image -> must NOT count as percolating
    gx = np.arange(8) * SPACING
    slab = np.array([[x, y, 0.0] for x in gx for y in gx])
    slab[:, 0] -= gx[-1] / 2
    slab[:, 1] -= gx[-1] / 2
    print(f'   slab bounding-box span x = {np.ptp(slab[:, 0]):.2f} of L = {L[0]}')
    ok &= report('wide slab, gap to image', frame_structure(wrap(slab), L, R),
                 [False, False, False])

    # 6. overlap counting: one pair pushed to 1.5 apart
    two = np.array([[0.0, 0.0, 0.0], [1.5, 0.0, 0.0]])
    r6 = frame_structure(wrap(two), L, R)
    ok6 = r6['n_overlapping_pairs'] == 1 and abs(r6['max_interpenetration'] - 0.5) < 1e-9
    print(f'{"PASS" if ok6 else "FAIL"}  overlap detection: n={r6["n_overlapping_pairs"]}, '
          f'max_interp={r6["max_interpenetration"]:.4f} (expect 1, 0.5)')
    ok &= ok6

    # 7. minimum-image pair list across the boundary
    edge = np.array([[-9.9, 0.0, 0.0], [9.9, 0.0, 0.0]])
    i, j, nij, rr = pair_list(edge, L, BOND)
    ok7 = len(i) == 1 and abs(rr[0] - 0.2) < 1e-9
    print(f'{"PASS" if ok7 else "FAIL"}  min-image across boundary: npairs={len(i)}, r={rr}')
    ok &= ok7

    # 8. MSD of a ballistic walker: x = v t  ->  msd = v^2 t^2
    nf = 64
    v = 0.3
    traj = np.zeros((nf, 2, 3))
    traj[:, 0, 0] = v * np.arange(nf)
    traj[:, 1, 0] = v * np.arange(nf)
    m = msd_all_origins(traj)
    expect = (v * np.arange(nf)) ** 2
    ok8 = np.allclose(m, expect, atol=1e-8)
    print(f'{"PASS" if ok8 else "FAIL"}  MSD ballistic: max abs err = '
          f'{np.abs(m - expect).max():.2e}')
    ok &= ok8

    # 9. MSD of a pure random walk: msd ~ 3*s^2*lag (s^2 variance per dim/step)
    rng = np.random.default_rng(0)
    nf, npart, s = 2000, 20, 0.1
    walk = np.cumsum(rng.normal(0.0, s, size=(nf, npart, 3)), axis=0)
    m = msd_all_origins(walk)
    lag = np.arange(nf)
    sel = (lag > 10) & (lag < nf // 4)
    slope = np.polyfit(lag[sel], m[sel], 1)[0]
    ok9 = abs(slope / (3 * s ** 2) - 1.0) < 0.08
    print(f'{"PASS" if ok9 else "FAIL"}  MSD random walk: slope={slope:.5f} '
          f'expected={3 * s ** 2:.5f}')
    ok &= ok9

    print('\nALL TESTS PASSED' if ok else '\nSOME TESTS FAILED')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
