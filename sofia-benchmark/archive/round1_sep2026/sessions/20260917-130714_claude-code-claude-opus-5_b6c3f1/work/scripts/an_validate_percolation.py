#!/usr/bin/env python
"""
Validation + shape characterisation for the structure analysis.

WHY THIS EXISTS. The headline claim of this run hangs on the percolation test,
so the test is checked here against configurations whose answer is known by
construction AND against a SECOND, INDEPENDENT implementation. A percolation
routine that silently always returned False would reproduce a "large cluster
that does not percolate" result exactly.

Two independent percolation implementations:

  A) WINDING (anlib.percolation_winding): walk each cluster's bond graph
     accumulating minimum-image bond vectors; if the walk closes a loop with a
     residual of ~L along an axis, the cluster connects to its own image.

  B) REPLICA (percolates_replica, defined here): tile the box 3x3x3, cluster
     the 27N replicated particles in a padded NON-wrapping box, and ask whether
     particle p in the central image lands in the same cluster as its own copy
     one image away along x (then y, then z). This is the textbook definition
     and shares no bookkeeping with (A).

If A and B disagree on the real data, the percolation numbers are not
trustworthy and the verdict must not be issued.

PART 1 -- both implementations against known synthetic cases:
  chain_x    a bonded chain that wraps the box in x          -> winds in x only
  chain_xyz  three separate wrapping chains, one per axis    -> winds x, y, z
  gap_chain  a chain reaching across the cell with the seam
             bond MISSING -- spans the box but does not
             connect to its own image                        -> must NOT wind
             (this is exactly the case a bounding-box span test gets wrong)
  blob       a compact ball in the middle of the box         -> must NOT wind

PART 2 -- shape of the real largest cluster: radius of gyration against an
  equal-N close-packed sphere, asphericity, and unwrapped principal extents.
  This is what distinguishes a COMPACT PHASE-SEPARATED DROPLET (Rg near the
  compact value, low asphericity, extent well under the box) from a RAMIFIED
  SPANNING NETWORK. Both have a large largest-cluster fraction; only this
  tells them apart.

Usage:
  an_validate_percolation.py --gel Gelation-BD.gsd --eq Equilibrium-BD.gsd
"""

import argparse
import itertools

import numpy as np

import anlib


# --------------------------------------------- independent percolation test B

def percolates_replica(pos, box, R, bond_gap):
    """Percolation by explicit 3x3x3 replication -- independent of winding.

    The replicated block is placed in a box padded by more than the bond
    cutoff, so the outer faces of the block cannot wrap onto each other and
    create spurious bonds. Percolation along an axis means some particle in the
    central image is bonded-connected to ITS OWN copy one image along that
    axis.
    """
    import freud
    n = len(pos)
    r_bond = 2.0 * R + bond_gap

    offsets = list(itertools.product((-1, 0, 1), repeat=3))
    reps = np.concatenate([pos + np.asarray(o, float) * box for o in offsets])
    # index of image o, particle p in `reps` is off_index[o]*n + p
    off_index = {o: k for k, o in enumerate(offsets)}

    pad = 4.0 * r_bond
    big = box * 3.0 + pad
    fbox = freud.box.Box(Lx=big[0], Ly=big[1], Lz=big[2])
    aq = freud.locality.AABBQuery(fbox, reps)
    nl = aq.query(reps, dict(r_max=r_bond, exclude_ii=True)).toNeighborList()
    i = np.asarray(nl[:, 0])
    j = np.asarray(nl[:, 1])
    keep = i < j
    labels = anlib.clusters_from_pairs(len(reps), i[keep], j[keep])

    centre = off_index[(0, 0, 0)] * n + np.arange(n)
    out = []
    for ax, o in enumerate([(1, 0, 0), (0, 1, 0), (0, 0, 1)]):
        shifted = off_index[o] * n + np.arange(n)
        out.append(bool(np.any(labels[centre] == labels[shifted])))
    return out


# ------------------------------------------------------------------- part 1

def wrapping_chain(axis, offsets, L, spacing_max=2.0):
    """A chain of particles that wraps the box exactly once along `axis`."""
    nper = int(np.ceil(L / spacing_max))       # spacing = L/nper < spacing_max
    s = L / nper
    p = np.zeros((nper, 3))
    p[:, axis] = np.arange(nper) * s
    other = [a for a in range(3) if a != axis]
    p[:, other[0]] = offsets[0]
    p[:, other[1]] = offsets[1]
    return p, nper, s


def build_case(name, L):
    if name == 'chain_x':
        p, n, s = wrapping_chain(0, (0.0, 0.0), L)
        return p - L / 2.0, [True, False, False]

    if name == 'chain_xyz':
        # three SEPARATE wrapping chains, far enough apart not to bond
        a, _, _ = wrapping_chain(0, (0.0, 0.0), L)
        b, _, _ = wrapping_chain(1, (8.0, 8.0), L)
        c, _, _ = wrapping_chain(2, (-8.0, -8.0), L)
        return np.vstack([a, b, c]) - L / 2.0, [True, True, True]

    if name == 'gap_chain':
        # reaches across the cell but the seam bond is missing
        p, n, s = wrapping_chain(0, (0.0, 0.0), L)
        p = p[:-2]                     # remove two -> seam gap = 3s > cutoff
        return p - L / 2.0, [False, False, False]

    if name == 'blob':
        pts = []
        for i, j, k in itertools.product(range(-3, 4), repeat=3):
            v = np.array([i, j, k], float) * 1.9
            if np.linalg.norm(v) <= 5.0:
                pts.append(v)
        return np.asarray(pts), [False, False, False]

    raise ValueError(name)


def run_validation(L, R, bond_gap):
    box = np.array([L, L, L])
    results, all_ok = [], True
    for name in ['chain_x', 'chain_xyz', 'gap_chain', 'blob']:
        pos, expect = build_case(name, L)
        i, j, _ = anlib.neighbor_pairs(pos, box, 2.0 * R + bond_gap)
        labels = anlib.clusters_from_pairs(len(pos), i, j)
        wind, _ = anlib.percolation_winding(pos, box, labels, i, j)
        rep = percolates_replica(pos, box, R, bond_gap)
        ok = (wind == expect) and (rep == expect)
        all_ok &= ok
        results.append(dict(case=name, n_particles=int(len(pos)),
                            n_bonds=int(len(i)), expected=expect,
                            winding=wind, replica=rep, pass_=bool(ok)))
        print(f'  {name:10s} n={len(pos):4d} bonds={len(i):5d} '
              f'expected={expect}')
        print(f'             winding={wind} replica={rep}  '
              f'{"PASS" if ok else "*** FAIL ***"}')
    return all_ok, results


# ------------------------------------------------------------------- part 2

def cluster_shape(pos, box, R, bond_gap):
    """Shape descriptors of the largest cluster, on bond-graph-unwrapped coords.

    NOTE: if the cluster winds, this unwrapped embedding is multi-valued and
    the extents can legitimately exceed L. So 'extent > L' is a HINT of
    percolation, never a proof -- a folded-back chain can also do it. The
    percolation verdict comes from the two tests above, not from here.
    """
    n = len(pos)
    i, j, _ = anlib.neighbor_pairs(pos, box, 2.0 * R + bond_gap)
    labels = anlib.clusters_from_pairs(n, i, j)
    sizes = np.bincount(labels)
    big = int(np.argmax(sizes))
    members = np.where(labels == big)[0]

    adj = [[] for _ in range(n)]
    for a, b in zip(i, j):
        d = anlib.minimum_image(pos[b] - pos[a], box)
        adj[a].append((b, d))
        adj[b].append((a, -d))

    unw = {int(members[0]): np.zeros(3)}
    stack = [int(members[0])]
    while stack:
        a = stack.pop()
        for b, d in adj[a]:
            if b not in unw:
                unw[b] = unw[a] + d
                stack.append(b)
    pts = np.array([unw[m] for m in members if m in unw])

    rel = pts - pts.mean(axis=0)
    rg = float(np.sqrt(np.mean(np.sum(rel ** 2, axis=1))))
    G = (rel.T @ rel) / len(rel)
    ev = np.sort(np.linalg.eigvalsh(G))[::-1]
    asph = float((ev[0] - 0.5 * (ev[1] + ev[2])) / ev.sum()) if ev.sum() > 0 \
        else 0.0
    extents = pts.max(axis=0) - pts.min(axis=0)

    n_c = len(pts)
    v_solid = n_c * (4.0 / 3.0) * np.pi * R ** 3
    r_sphere = (3.0 * v_solid / (0.64 * 4.0 * np.pi)) ** (1.0 / 3.0)
    rg_compact = float(np.sqrt(3.0 / 5.0) * r_sphere)

    return dict(
        largest_cluster_n=int(n_c),
        radius_of_gyration=rg,
        radius_of_gyration_if_compact_sphere_rcp=rg_compact,
        rg_over_compact_rg=float(rg / rg_compact) if rg_compact else None,
        principal_sqrt_eigenvalues=np.sqrt(np.maximum(ev, 0)).tolist(),
        asphericity_0_is_sphere=asph,
        unwrapped_extent_in_diameters=(extents / (2.0 * R)).tolist(),
        box_L_in_diameters=float(box[0] / (2.0 * R)),
        max_extent_as_fraction_of_box=float(extents.max() / box[0]),
        equivalent_compact_sphere_diameter_in_particle_diameters=float(
            2.0 * r_sphere / (2.0 * R)),
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--gel', default='Gelation-BD.gsd')
    ap.add_argument('--eq', default='Equilibrium-BD.gsd')
    ap.add_argument('--R', type=float, default=1.0)
    ap.add_argument('--bond-gap', type=float, default=0.1)
    ap.add_argument('--n-frames', type=int, default=6,
                    help='how many late frames of each run to cross-check')
    ap.add_argument('--out', default='outputs/structure_validation.json')
    args = ap.parse_args()

    L = None
    tr_cache = {}
    for label, path in (('gel', args.gel), ('equilibrium', args.eq)):
        tr_cache[label] = anlib.load_traj(path, stride=1)
        L = float(tr_cache[label]['box'][0])

    print('PART 1: both percolation tests against known synthetic cases')
    ok, cases = run_validation(L, args.R, args.bond_gap)
    print(f'  -> all synthetic cases pass: {ok}')

    print('\nPART 2: cross-check both tests on the real trajectories')
    cross = {}
    agree_all = True
    for label in ('gel', 'equilibrium'):
        tr = tr_cache[label]
        box, pos_all, steps = tr['box'], tr['pos'], tr['steps']
        idx = np.linspace(0, len(steps) - 1, args.n_frames).astype(int)
        rows = []
        for k in idx:
            pos = pos_all[k]
            i, j, _ = anlib.neighbor_pairs(pos, box, 2.0 * args.R +
                                           args.bond_gap)
            labels = anlib.clusters_from_pairs(len(pos), i, j)
            wind, _ = anlib.percolation_winding(pos, box, labels, i, j)
            rep = percolates_replica(pos, box, args.R, args.bond_gap)
            agree = (wind == rep)
            agree_all &= agree
            rows.append(dict(frame=int(k), step=int(steps[k]),
                             winding=wind, replica=rep, agree=bool(agree)))
            print(f'  [{label}] frame {k:5d} step {steps[k]:>8d}  '
                  f'winding={wind} replica={rep}  '
                  f'{"agree" if agree else "*** DISAGREE ***"}')
        cross[label] = rows

    print('\nPART 3: shape of the largest cluster in the final frames')
    shapes = {}
    for label in ('gel', 'equilibrium'):
        tr = tr_cache[label]
        sh = cluster_shape(tr['pos'][-1], tr['box'], args.R, args.bond_gap)
        shapes[label] = sh
        print(f'  [{label}] largest cluster = {sh["largest_cluster_n"]} '
              f'particles')
        print(f'    Rg = {sh["radius_of_gyration"]:.3f} vs equal-N '
              f'close-packed sphere '
              f'{sh["radius_of_gyration_if_compact_sphere_rcp"]:.3f} '
              f'(ratio {sh["rg_over_compact_rg"]:.3f})')
        print(f'    asphericity = {sh["asphericity_0_is_sphere"]:.4f}, '
              f'unwrapped extent = '
              f'{np.round(sh["unwrapped_extent_in_diameters"], 2).tolist()} '
              f'diameters (box {sh["box_L_in_diameters"]:.2f})')

    anlib.dump(dict(analysis='structure_validation',
                    synthetic_all_pass=bool(ok),
                    synthetic_cases=cases,
                    real_data_cross_check=cross,
                    winding_and_replica_agree_on_real_data=bool(agree_all),
                    largest_cluster_shape=shapes),
               args.out)

    print(f'\nsynthetic cases pass          : {ok}')
    print(f'winding == replica on real data: {agree_all}')
    if not (ok and agree_all):
        raise SystemExit('PERCOLATION TESTS DISAGREE -- numbers not trusted')


if __name__ == '__main__':
    main()
