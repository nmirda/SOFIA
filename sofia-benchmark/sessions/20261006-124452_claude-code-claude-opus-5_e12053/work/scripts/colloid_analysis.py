#!/usr/bin/env python
"""Shared structural analysis for BD colloid trajectories.

Pure numpy -- freud is NOT installed in this HOOMD environment, so neighbour
finding, connected-component labelling and the percolation winding test are all
implemented here.  Imported both by the gelation simulation script (for the
live monitoring summary) and by the post-processing driver.

Conventions follow postprocessing_catalog():
  * bond cutoff is a CONTACT GAP, 2R + 0.1 -- NOT 2R + r_cut
  * percolation is a WINDING test: a cluster percolates along a direction only
    if it connects to its own periodic image along that direction.  A bounding
    box that happens to span the cell does not count.
  * overlap = pairs closer than 2R - tol

bd-arrest-matched additions:
  * slab_profile(): the per-axis 20-slab density profile the task requires at
    every extension (min bin count / mean, and the number of empty bins).
  * msd_all_origins()'s per-lag normalisation loop is now vectorised.  It used
    to be a pure-Python loop of n_frames iterations PER PARTICLE, which at
    N = 3000 and 20,001 frames is 60 million interpreted iterations and
    dominated the whole analysis.  Same arithmetic, same result (checked by
    test_analysis.py's ballistic and random-walk cases).
"""
import numpy as np


# ----------------------------------------------------------------------------
# neighbour pairs with minimum image + integer periodic winding per pair
# ----------------------------------------------------------------------------
def pair_list(pos, L, cutoff):
    """All pairs i<j within `cutoff` under the minimum image convention.

    Returns (i, j, nij, r) where nij[k] is the integer box-image offset such
    that  r_j - r_i - nij*L  is the minimum-image separation vector.  The nij
    are what make the winding percolation test possible.
    """
    pos = np.asarray(pos, dtype=np.float64)
    L = np.asarray(L, dtype=np.float64).reshape(3)
    n = len(pos)
    iu, ju = np.triu_indices(n, k=1)
    d = pos[ju] - pos[iu]                      # (npair, 3)
    nij = np.round(d / L)
    d -= nij * L
    r = np.sqrt((d * d).sum(axis=1))
    m = r < cutoff
    return iu[m], ju[m], nij[m].astype(np.int64), r[m]


def min_pair_distance(pos, L):
    """Smallest minimum-image pair separation in the frame."""
    pos = np.asarray(pos, dtype=np.float64)
    L = np.asarray(L, dtype=np.float64).reshape(3)
    iu, ju = np.triu_indices(len(pos), k=1)
    d = pos[ju] - pos[iu]
    d -= np.round(d / L) * L
    return float(np.sqrt((d * d).sum(axis=1)).min())


# ----------------------------------------------------------------------------
# connected components + winding vectors
# ----------------------------------------------------------------------------
def clusters_with_winding(n_particles, i, j, nij):
    """Label connected components and collect each one's periodic winding.

    Breadth-first search carries an integer image offset for every particle.
    When the search reaches an already-labelled particle by a second route, the
    mismatch between the two accumulated offsets is a winding vector: proof
    that the cluster closes on its own periodic image.

    Returns (labels, cluster_sizes, cluster_percolation) where
    cluster_percolation[c] is a length-3 bool array (x, y, z).
    """
    adj_head = [[] for _ in range(n_particles)]
    for a, b, n in zip(i, j, nij):
        adj_head[a].append((b, n))
        adj_head[b].append((a, -n))

    labels = np.full(n_particles, -1, dtype=np.int64)
    offset = np.zeros((n_particles, 3), dtype=np.int64)
    sizes = []
    perc = []

    for s in range(n_particles):
        if labels[s] >= 0:
            continue
        cid = len(sizes)
        labels[s] = cid
        offset[s] = 0
        stack = [s]
        size = 1
        wind = np.zeros(3, dtype=bool)
        while stack:
            u = stack.pop()
            for v, n in adj_head[u]:
                if labels[v] < 0:
                    labels[v] = cid
                    offset[v] = offset[u] + n
                    stack.append(v)
                    size += 1
                else:
                    w = offset[u] + n - offset[v]
                    wind |= (w != 0)
        sizes.append(size)
        perc.append(wind)

    return labels, np.array(sizes, dtype=np.int64), np.array(perc, dtype=bool)


# ----------------------------------------------------------------------------
# one-frame structural summary
# ----------------------------------------------------------------------------
def frame_structure(pos, L, R=1.0, bond_gap=0.1, overlap_tol=0.01):
    """Structural metrics for one frame.

    bond cutoff = 2R + bond_gap  (contact gap convention)
    overlap     = pair separation < 2R - overlap_tol
    """
    pos = np.asarray(pos, dtype=np.float64)
    L = np.asarray(L, dtype=np.float64).reshape(3)
    N = len(pos)
    r_bond = 2.0 * R + bond_gap

    i, j, nij, r = pair_list(pos, L, r_bond)
    labels, sizes, perc = clusters_with_winding(N, i, j, nij)

    n_bonds = len(i)
    Z = 2.0 * n_bonds / N if N else 0.0

    if len(sizes):
        c_big = int(np.argmax(sizes))
        lcc = int(sizes[c_big])
        lcc_perc = perc[c_big]
    else:
        c_big, lcc, lcc_perc = -1, 0, np.zeros(3, dtype=bool)

    any_perc = perc.any(axis=0) if len(perc) else np.zeros(3, dtype=bool)

    r_overlap = 2.0 * R - overlap_tol
    ov = r < r_overlap
    n_overlap = int(ov.sum())
    if n_overlap:
        max_interp = float(2.0 * R - r[ov].min())
        r_min = float(r[ov].min())
    else:
        max_interp = 0.0
        r_min = float(r.min()) if len(r) else float('nan')

    return {
        'N': int(N),
        'bond_cutoff': float(r_bond),
        'n_bonds': int(n_bonds),
        'mean_coordination': float(Z),
        'n_clusters': int(len(sizes)),
        'largest_cluster_size': lcc,
        'largest_cluster_fraction': float(lcc) / N if N else 0.0,
        'cluster_sizes': sizes.tolist(),
        'percolates_xyz': [bool(x) for x in lcc_perc],          # largest cluster
        'n_percolating_directions': int(lcc_perc.sum()),
        'percolates_xyz_any_cluster': [bool(x) for x in any_perc],
        'n_overlapping_pairs': n_overlap,
        'max_interpenetration': max_interp,
        'min_pair_separation_among_overlaps': r_min,
    }


def percolation_directions(pos, L, R=1.0, bond_gap=0.1):
    """Fast path used by the live monitoring summary in the gelation run.

    Returns (n_directions, percolates_xyz, largest_cluster_fraction,
             n_clusters, min_pair_separation).
    """
    pos = np.asarray(pos, dtype=np.float64)
    L = np.asarray(L, dtype=np.float64).reshape(3)
    N = len(pos)
    i, j, nij, r = pair_list(pos, L, 2.0 * R + bond_gap)
    labels, sizes, perc = clusters_with_winding(N, i, j, nij)
    if len(sizes):
        c_big = int(np.argmax(sizes))
        lccf = float(sizes[c_big]) / N
        pxyz = perc[c_big]
    else:
        lccf, pxyz = 0.0, np.zeros(3, dtype=bool)
    rmin = float(r.min()) if len(r) else float('inf')
    return int(pxyz.sum()), [bool(x) for x in pxyz], lccf, int(len(sizes)), rmin


# ----------------------------------------------------------------------------
# per-axis slab density profile  (bd-arrest-matched required diagnostic)
# ----------------------------------------------------------------------------
def slab_profile(pos, L, nslab=20):
    """Colloid count in `nslab` equal slabs normal to each axis.

    Positions are wrapped into [-L/2, L/2) first, so a HOOMD snapshot (which
    stores wrapped coordinates already) and an unwrapped array give the same
    answer.  Image flags are deliberately NOT used: this is a question about
    where the particles are in the box, not how far they have travelled.

    Returns a dict with, per axis:
      counts        -- the nslab bin counts
      min_over_mean -- min(counts) / mean(counts); the mean is always N/nslab
      n_empty       -- number of completely empty slabs
    """
    pos = np.asarray(pos, dtype=np.float64)
    L = np.asarray(L, dtype=np.float64).reshape(3)
    N = len(pos)
    s = pos / L
    s = s - np.round(s)                  # -> [-0.5, 0.5)
    frac = s + 0.5                        # -> [0, 1)
    counts, mom, nemp = [], [], []
    for ax in range(3):
        idx = np.minimum((frac[:, ax] * nslab).astype(int), nslab - 1)
        c = np.bincount(idx, minlength=nslab)
        counts.append(c.tolist())
        mean = N / float(nslab)
        mom.append(float(c.min()) / mean if mean > 0 else float('nan'))
        nemp.append(int((c == 0).sum()))
    return {'nslab': int(nslab), 'N': int(N), 'counts': counts,
            'min_over_mean': mom, 'n_empty': nemp}


# ----------------------------------------------------------------------------
# MSD: FFT algorithm, averaged over ALL time origins
# ----------------------------------------------------------------------------
def _autocorr_fft(x):
    n = len(x)
    f = np.fft.fft(x, n=2 * n)
    p = f * f.conjugate()
    res = np.fft.ifft(p)[:n].real
    return res / (n - np.arange(n))


def msd_all_origins(traj):
    """MSD averaged over all time origins and all particles.

    traj: (n_frames, n_particles, 3) UNWRAPPED positions.
    Returns array of length n_frames, msd[0] == 0.

    The S1 term is the identity
        S1[m] = ( 2*sum_k sq[k] - sum_{k<m} sq[k] - sum_{k>=nf-m} sq[k] ) / (nf-m)
    which the reference implementation accumulated in a Python loop over lags.
    Written as two cumulative sums it is the same arithmetic in one numpy pass.
    """
    traj = np.asarray(traj, dtype=np.float64)
    nf, npart, _ = traj.shape
    m = np.arange(nf)
    denom = (nf - m).astype(np.float64)
    out = np.zeros(nf)
    for p in range(npart):
        r = traj[:, p, :]
        sq = np.square(r).sum(axis=1)
        s2 = sum(_autocorr_fft(r[:, d]) for d in range(3))
        C = np.concatenate(([0.0], np.cumsum(sq)))              # C[m]    = sum sq[:m]
        Crev = np.concatenate(([0.0], np.cumsum(sq[::-1])))     # Crev[m] = sum sq[nf-m:]
        s1 = (2.0 * sq.sum() - C[m] - Crev[m]) / denom
        out += s1 - 2.0 * s2
    return out / npart


def unwrap(positions, images, L):
    """Unwrap with the stored image flags (never frame-to-frame differencing)."""
    L = np.asarray(L, dtype=np.float64).reshape(3)
    return np.asarray(positions, dtype=np.float64) + np.asarray(images, dtype=np.float64) * L
