#!/usr/bin/env python
"""
Shared helpers for the post-processing of BD colloid trajectories.

Run everything that imports this with the post-processing venv, which is the
one that has freud and ovito (the HOOMD env has neither):
    /projects/props/Narges/software/postproc-venv/bin/python
"""

import json
import os

import numpy as np
import gsd.hoomd


# ----------------------------------------------------------------- trajectory

def load_traj(path, stride=1, start_step=None):
    """Read a GSD trajectory into plain arrays.

    Returns a dict with:
      pos    (T, N, 3) wrapped positions
      img    (T, N, 3) image flags
      unw    (T, N, 3) UNWRAPPED positions = pos + img * L
      steps  (T,)      timestep of each frame
      box    (3,)      box edge lengths (orthorhombic)
      diam   (N,)      particle diameters
      types  (N,)      typeid

    Unwrapping uses the stored image flags, never frame-to-frame minimum-image
    differencing: over a 5000-step write period a colloid can move further than
    L/2 and minimum-image differencing would silently fold the displacement
    back, flattening the MSD.
    """
    with gsd.hoomd.open(path, mode='r') as f:
        n_all = len(f)
        idx = list(range(0, n_all, stride))
        if idx and idx[-1] != n_all - 1:
            idx.append(n_all - 1)       # always keep the final frame

        pos, img, steps = [], [], []
        box = None
        diam = None
        types = None
        for i in idx:
            fr = f[i]
            step = int(fr.configuration.step)
            if start_step is not None and step < start_step:
                continue
            if box is None:
                box = np.asarray(fr.configuration.box[:3], dtype=np.float64)
                d = fr.particles.diameter
                diam = (np.asarray(d, dtype=np.float64) if d is not None
                        else np.ones(fr.particles.N))
                types = np.asarray(fr.particles.typeid)
            pos.append(np.asarray(fr.particles.position, dtype=np.float64))
            im = fr.particles.image
            img.append(np.zeros_like(pos[-1], dtype=np.float64) if im is None
                       else np.asarray(im, dtype=np.float64))
            steps.append(step)

    pos = np.asarray(pos)
    img = np.asarray(img)
    return dict(pos=pos, img=img, unw=pos + img * box[None, None, :],
                steps=np.asarray(steps, dtype=np.int64), box=box,
                diam=diam, types=types, n_frames_in_file=n_all)


def logged(path, suffix):
    """Pull a logged per-frame quantity out of every frame of a GSD file.

    `suffix` is matched against the end of the log key, so
    'kinetic_temperature' finds
    'md/compute/ThermodynamicQuantities/kinetic_temperature'.
    Returns (steps, values) or (steps, None) if the quantity was never logged.
    """
    steps, vals = [], []
    key = None
    with gsd.hoomd.open(path, mode='r') as f:
        for fr in f:
            if key is None:
                cands = [k for k in fr.log.keys() if k.endswith('/' + suffix)
                         or k == suffix]
                if not cands:
                    return np.array([int(fr.configuration.step)]), None
                key = cands[0]
            steps.append(int(fr.configuration.step))
            v = fr.log[key]
            vals.append(float(np.asarray(v).ravel()[0]))
    return np.asarray(steps, dtype=np.int64), np.asarray(vals, dtype=np.float64)


def log_keys(path):
    with gsd.hoomd.open(path, mode='r') as f:
        return sorted(f[0].log.keys())


# ------------------------------------------------------------------------ msd

def log_lags(n_frames, n_points=60):
    """Logarithmically spaced non-zero frame lags, deduplicated."""
    if n_frames < 3:
        return np.array([], dtype=int)
    lo, hi = 1, n_frames - 1
    lags = np.unique(np.round(
        np.geomspace(lo, hi, num=min(n_points, hi))).astype(int))
    return lags[(lags >= 1) & (lags <= hi)]


def msd_all_origins(unw, lags):
    """MSD averaged over ALL time origins and all particles.

    unw : (T, N, 3) unwrapped positions
    Exact (no FFT approximation), evaluated on the requested frame lags.
    """
    out = np.empty(len(lags), dtype=np.float64)
    for k, m in enumerate(lags):
        d = unw[m:] - unw[:-m]                    # (T-m, N, 3), all origins
        out[k] = np.mean(np.sum(d * d, axis=2))
    return out


def loglog_slope(t, msd, frac=0.1):
    """Log-log slope over the last decade of lag time.

    Fits log(msd) vs log(t) for t >= frac * t_max.
    """
    t = np.asarray(t, dtype=float)
    msd = np.asarray(msd, dtype=float)
    sel = (t >= frac * t.max()) & (msd > 0) & (t > 0)
    if sel.sum() < 3:
        sel = (msd > 0) & (t > 0)
    p = np.polyfit(np.log10(t[sel]), np.log10(msd[sel]), 1)
    return float(p[0]), int(sel.sum())


def classify_regime(slope):
    if slope >= 0.85:
        return 'diffusive'
    if slope <= 0.35:
        return 'arrested'
    return 'sub-diffusive'


# ------------------------------------------------------------------ structure

def minimum_image(d, box):
    return d - box * np.round(d / box)


def neighbor_pairs(pos, box, r_max):
    """All unique pairs within r_max under periodic boundaries, via freud."""
    import freud
    fbox = freud.box.Box(Lx=box[0], Ly=box[1], Lz=box[2])
    aq = freud.locality.AABBQuery(fbox, pos)
    nl = aq.query(pos, dict(r_max=r_max, exclude_ii=True)).toNeighborList()
    i = np.asarray(nl[:, 0])
    j = np.asarray(nl[:, 1])
    keep = i < j
    return i[keep], j[keep], np.asarray(nl.distances)[keep]


def clusters_from_pairs(n, i, j):
    """Connected components by union-find. Returns labels (n,)."""
    parent = np.arange(n)

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a, b in zip(i, j):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    roots = np.array([find(a) for a in range(n)])
    _, labels = np.unique(roots, return_inverse=True)
    return labels


def percolation_winding(pos, box, labels, i, j):
    """Winding test for percolation, per the catalog convention.

    A cluster percolates along an axis only if it connects to its OWN periodic
    image along that axis. We walk each cluster's bond graph depth-first,
    accumulating unwrapped coordinates from minimum-image bond vectors. When
    the walk closes a loop, the mismatch between the two unwrapped coordinates
    of the same particle is the winding vector: a mismatch of ~L along an axis
    means the cluster wraps around the box in that axis.

    This is deliberately NOT a bounding-box span test. A compact blob can span
    the cell without percolating, and a winding cluster can measure
    fractionally under -- the span test is wrong in both directions.

    Returns (percolates_xyz: [bool, bool, bool], per_cluster: dict).
    """
    n = len(pos)
    adj = [[] for _ in range(n)]
    for a, b in zip(i, j):
        d = minimum_image(pos[b] - pos[a], box)
        adj[a].append((b, d))
        adj[b].append((a, -d))

    perc = np.zeros(3, dtype=bool)
    per_cluster = {}
    tol = 0.5 * box.min()          # a winding must be ~L, never a small gap

    for c in np.unique(labels):
        members = np.where(labels == c)[0]
        if len(members) < 2:
            per_cluster[int(c)] = dict(size=int(len(members)),
                                       winds=[False, False, False])
            continue
        unw = {}
        root = int(members[0])
        unw[root] = np.zeros(3)
        stack = [root]
        winds = np.zeros(3, dtype=bool)
        while stack:
            a = stack.pop()
            for b, d in adj[a]:
                cand = unw[a] + d
                if b not in unw:
                    unw[b] = cand
                    stack.append(b)
                else:
                    resid = cand - unw[b]
                    winds |= np.abs(resid) > tol
        perc |= winds
        per_cluster[int(c)] = dict(size=int(len(members)),
                                   winds=[bool(x) for x in winds])

    return [bool(x) for x in perc], per_cluster


# Overlap thresholds.
#   In THIS build the Morse minimum sits exactly at r = radsum = 2R, so bonded
#   pairs sit right at contact and thermal fluctuation puts a few of them a
#   hair inside 2R. That is the equilibrium of the potential, not a failure.
#   So we report two numbers:
#     n_overlapping_pairs  -- the catalog's convention, 2R minus a small
#                             tolerance (0.01 = 0.5% of a diameter)
#     n_serious_overlaps   -- interpenetration deeper than 5% of a diameter,
#                             which is what an actually-failed integrator does
OVERLAP_TOL = 0.01
SERIOUS_OVERLAP = 0.1


def frame_structure(pos, box, R, bond_gap):
    """All the structure numbers for a single frame."""
    n = len(pos)
    r_bond = 2.0 * R + bond_gap
    i, j, dist = neighbor_pairs(pos, box, r_bond)
    labels = clusters_from_pairs(n, i, j)
    sizes = np.bincount(labels)
    perc, _ = percolation_winding(pos, box, labels, i, j)

    # coordination = bonded neighbours within the CONTACT GAP
    coord = np.bincount(np.concatenate([i, j]) if len(i) else
                        np.array([], dtype=int), minlength=n)

    depth = 2.0 * R - dist
    n_overlap = int(np.sum(dist < (2.0 * R - OVERLAP_TOL)))
    n_serious = int(np.sum(dist < (2.0 * R - SERIOUS_OVERLAP)))
    max_inter = float(max(depth.max(), 0.0)) if len(depth) else 0.0

    return dict(
        n_clusters=int(len(sizes)),
        largest_cluster_size=int(sizes.max()) if len(sizes) else 0,
        largest_cluster_fraction=float(sizes.max() / n) if len(sizes) else 0.0,
        mean_coordination=float(coord.mean()),
        percolates_xyz=perc,
        percolates_any=bool(any(perc)),
        n_overlapping_pairs=n_overlap,
        n_serious_overlaps=n_serious,
        max_interpenetration=max_inter,
        n_bonds=int(len(i)),
        cluster_sizes=sizes.tolist(),
    )


# ----------------------------------------------------------------------- misc

def dump(obj, path):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w') as fh:
        json.dump(obj, fh, indent=2)
    print(f'-> {path}')


def load(path):
    with open(path) as fh:
        return json.load(fh)
