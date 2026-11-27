#!/usr/bin/env python
"""Structural / dynamical core for colloid+solvent DPD trajectories.

Adapted from my library entry `colloid_analysis_core` (pair list with periodic
winding, winding percolation test, frame structure, FFT all-origins MSD,
image-flag unwrapping) and extended for this task with g(r), S(q), the
number-density fluctuation, a Torquato pore-size estimate, per-type kinetic
temperature and a per-axis density profile.

Pure numpy: freud is not installed in the hoomd421 environment.

Conventions kept from postprocessing_catalog():
  * bond cutoff is a CONTACT GAP, 2R + 0.1 -- NOT 2R + r_cut
  * percolation is a WINDING test (cluster must reach its own periodic image)
  * overlap = pair separation < 2R - tol
  * g(r) normalised at the COLLOID number density, r in [0, 6R), bin 0.1
"""
import numpy as np


# ---------------------------------------------------------------- pair lists
def pair_list(pos, L, cutoff):
    """All i<j pairs within `cutoff`, with the integer periodic winding.

    Returns (i, j, nij, r); nij[k] is the box-image offset such that
    r_j - r_i - nij*L is the minimum-image separation.  The windings are what
    make a true percolation test possible.
    """
    pos = np.asarray(pos, dtype=np.float64)
    L = np.asarray(L, dtype=np.float64).reshape(3)
    n = len(pos)
    iu, ju = np.triu_indices(n, k=1)
    d = pos[ju] - pos[iu]
    nij = np.round(d / L)
    d -= nij * L
    r = np.sqrt((d * d).sum(axis=1))
    m = r < cutoff
    return iu[m], ju[m], nij[m].astype(np.int64), r[m]


def all_pair_distances(pos, L, chunk=512):
    """Every minimum-image i<j separation, in blocks to bound memory."""
    pos = np.asarray(pos, dtype=np.float64)
    L = np.asarray(L, dtype=np.float64).reshape(3)
    n = len(pos)
    out = []
    for a in range(0, n, chunk):
        hi = min(a + chunk, n)
        d = pos[None, a:hi, :] - pos[:, None, :]          # (n, blk, 3)
        d -= np.round(d / L) * L
        r = np.sqrt((d * d).sum(axis=2))                   # (n, blk)
        ii = np.arange(n)[:, None]
        jj = np.arange(a, hi)[None, :]
        out.append(r[ii < jj])
    return np.concatenate(out) if out else np.zeros(0)


def cross_pair_distances(pos_a, pos_b, L, chunk=256):
    """Minimum-image distances between two disjoint sets (all a x b pairs)."""
    pos_a = np.asarray(pos_a, dtype=np.float64)
    pos_b = np.asarray(pos_b, dtype=np.float64)
    L = np.asarray(L, dtype=np.float64).reshape(3)
    out = []
    for s in range(0, len(pos_a), chunk):
        d = pos_b[None, :, :] - pos_a[s:s + chunk, None, :]
        d -= np.round(d / L) * L
        out.append(np.sqrt((d * d).sum(axis=2)).ravel())
    return np.concatenate(out) if out else np.zeros(0)


# -------------------------------------------- components with winding vectors
def clusters_with_winding(n_particles, i, j, nij):
    """Connected components, each tagged with whether it winds the box.

    BFS carries an integer image offset per particle.  Reaching an already
    labelled particle by a second route gives a winding vector: proof the
    cluster closes on its own periodic image along those axes.
    """
    adj = [[] for _ in range(n_particles)]
    for a, b, n in zip(i, j, nij):
        adj[a].append((b, n))
        adj[b].append((a, -n))

    labels = np.full(n_particles, -1, dtype=np.int64)
    offset = np.zeros((n_particles, 3), dtype=np.int64)
    sizes, perc = [], []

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
            for v, n in adj[u]:
                if labels[v] < 0:
                    labels[v] = cid
                    offset[v] = offset[u] + n
                    stack.append(v)
                    size += 1
                else:
                    wind |= ((offset[u] + n - offset[v]) != 0)
        sizes.append(size)
        perc.append(wind)

    return labels, np.array(sizes, dtype=np.int64), np.array(perc, dtype=bool)


# ------------------------------------------------------- one-frame structure
def frame_structure(pos, L, R=1.0, bond_gap=0.1, overlap_tol=0.01):
    """Structure of one frame: bonds, clusters, percolation, overlap."""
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
        lcc, lcc_perc = 0, np.zeros(3, dtype=bool)
    any_perc = perc.any(axis=0) if len(perc) else np.zeros(3, dtype=bool)

    r_ov = 2.0 * R - overlap_tol
    ov = r < r_ov
    n_ov = int(ov.sum())

    # radius of gyration of the largest cluster, unwrapped by its own windings
    rg = float('nan')
    if len(sizes) and lcc > 1:
        sel = np.where(labels == c_big)[0]
        p = pos[sel]
        ref = p[0]
        d = p - ref
        d -= np.round(d / L) * L
        rg = float(np.sqrt((d - d.mean(axis=0)).__pow__(2).sum(axis=1).mean()))

    return {
        'N': int(N),
        'bond_cutoff': float(r_bond),
        'n_bonds': int(n_bonds),
        'mean_coordination': float(Z),
        'n_clusters': int(len(sizes)),
        'largest_cluster_size': lcc,
        'largest_cluster_fraction': (float(lcc) / N) if N else 0.0,
        'largest_cluster_Rg': rg,
        'cluster_sizes': sizes.tolist(),
        'percolates_xyz': [bool(x) for x in lcc_perc],
        'n_percolating_directions': int(lcc_perc.sum()),
        'percolates_xyz_any_cluster': [bool(x) for x in any_perc],
        'n_overlapping_pairs': n_ov,
        'max_interpenetration': float(2.0 * R - r[ov].min()) if n_ov else 0.0,
        'min_pair_separation': float(r.min()) if len(r) else float('nan'),
    }


# ------------------------------------------------------------------- g(r)
def gofr(r_all, n_i, n_j, V, rmax, dr, same_species):
    """Histogram separations into g(r), normalised at the i-species density.

    same_species: pairs are i<j within one set (count 2x), else cross pairs.
    """
    nb = int(round(rmax / dr))
    edges = np.linspace(0.0, nb * dr, nb + 1)
    h, _ = np.histogram(r_all, bins=edges)
    shell = (4.0 / 3.0) * np.pi * (edges[1:] ** 3 - edges[:-1] ** 3)
    if same_species:
        norm = (n_i * (n_i - 1) / 2.0) * 2.0 / V
    else:
        norm = (n_i * n_j) / V
    g = h / (shell * norm) if norm > 0 else np.zeros(nb)
    centres = 0.5 * (edges[1:] + edges[:-1])
    return centres, g, h


# ------------------------------------------------------------------- S(q)
def structure_factor(pos, L, nq=60, qmax=None):
    """S(q) of one species by direct summation on the reciprocal lattice.

    Averaged over all integer (nx,ny,nz) shells, which is the right thing for
    a cubic periodic box: only these q are commensurate with the boundaries.
    """
    pos = np.asarray(pos, dtype=np.float64)
    L = np.asarray(L, dtype=np.float64).reshape(3)
    N = len(pos)
    dq = 2.0 * np.pi / L[0]
    if qmax is None:
        qmax = 10.0
    nmax = int(np.ceil(qmax / dq))
    ns = np.arange(-nmax, nmax + 1)
    NX, NY, NZ = np.meshgrid(ns, ns, ns, indexing='ij')
    nvec = np.stack([NX.ravel(), NY.ravel(), NZ.ravel()], axis=1)
    nsq = (nvec ** 2).sum(axis=1)
    keep = (nsq > 0) & (nsq <= nmax ** 2)
    nvec = nvec[keep]
    qvec = nvec * (2.0 * np.pi / L)[None, :]
    qmag = np.sqrt((qvec ** 2).sum(axis=1))

    # |sum exp(i q.r)|^2 / N, blocked over q
    Sq = np.empty(len(qvec))
    blk = 2000
    for a in range(0, len(qvec), blk):
        ph = pos @ qvec[a:a + blk].T                       # (N, blk)
        c = np.cos(ph).sum(axis=0)
        s = np.sin(ph).sum(axis=0)
        Sq[a:a + blk] = (c * c + s * s) / N

    # bin into shells of width dq
    edges = np.arange(0.0, qmag.max() + dq, dq)
    idx = np.digitize(qmag, edges) - 1
    out_q, out_S, out_n = [], [], []
    for b in range(len(edges) - 1):
        m = idx == b
        if m.sum() >= 1:
            out_q.append(float(qmag[m].mean()))
            out_S.append(float(Sq[m].mean()))
            out_n.append(int(m.sum()))
    return np.array(out_q), np.array(out_S), np.array(out_n)


# ----------------------------------------------- number-density fluctuation
def density_fluctuation(pos, L, R=1.0, radii=(2.0, 3.0, 4.0), n_probe=4000, rng=None):
    """<N^2>-<N>^2 / <N> in random probe spheres: one number for heterogeneity.

    A Poisson (ideal, uncorrelated) arrangement gives exactly 1.0; a gel gives
    a value well above 1 because the particles are bunched into strands.
    """
    rng = rng or np.random.default_rng(12345)
    pos = np.asarray(pos, dtype=np.float64)
    L = np.asarray(L, dtype=np.float64).reshape(3)
    out = {}
    for a in radii:
        c = rng.random((n_probe, 3)) * L
        cnt = np.empty(n_probe)
        blk = 200
        for s in range(0, n_probe, blk):
            d = pos[None, :, :] - c[s:s + blk, None, :]
            d -= np.round(d / L) * L
            cnt[s:s + blk] = ((d * d).sum(axis=2) < a * a).sum(axis=1)
        m = cnt.mean()
        out[f'probe_R{a}'] = {
            'mean_count': float(m),
            'variance': float(cnt.var()),
            'normalised_fluctuation': float(cnt.var() / m) if m > 0 else None,
        }
    return out


# --------------------------------------------------------------- pore size
def pore_size_torquato(pos, L, R=1.0, trials=400000, rng=None):
    """Torquato pore-size function P(delta) by rejection Monte-Carlo.

    delta = distance from a random point in the VOID to the nearest particle
    SURFACE.  Returns the mean / median / p95 of delta plus the measured void
    fraction, which must agree with 1 - phi as a self-check.
    """
    rng = rng or np.random.default_rng(999)
    pos = np.asarray(pos, dtype=np.float64)
    L = np.asarray(L, dtype=np.float64).reshape(3)
    pts = rng.random((trials, 3)) * L
    nearest = np.empty(trials)
    blk = 2000
    for s in range(0, trials, blk):
        d = pos[None, :, :] - pts[s:s + blk, None, :]
        d -= np.round(d / L) * L
        nearest[s:s + blk] = np.sqrt((d * d).sum(axis=2)).min(axis=1)
    delta = nearest - R
    void = delta > 0
    vf = float(void.mean())
    dv = delta[void]
    return {
        'trials': int(trials),
        'void_fraction_measured': vf,
        'void_fraction_expected': float(1.0 - len(pos) * (4.0 / 3.0) * np.pi * R ** 3
                                        / float(L[0] * L[1] * L[2])),
        'mean_delta': float(dv.mean()) if len(dv) else None,
        'median_delta': float(np.median(dv)) if len(dv) else None,
        'p95_delta': float(np.percentile(dv, 95)) if len(dv) else None,
        'max_delta': float(dv.max()) if len(dv) else None,
    }


# ------------------------------------------------------- per-axis profile
def density_profile(pos, L, nbins=26):
    """Particle count per slab along each axis: reveals a coarsened void plane."""
    pos = np.asarray(pos, dtype=np.float64)
    L = np.asarray(L, dtype=np.float64).reshape(3)
    out = {}
    for d, ax in enumerate('xyz'):
        x = pos[:, d] - np.floor(pos[:, d] / L[d] + 0.5) * L[d]  # wrap to [-L/2, L/2)
        h, _ = np.histogram(x, bins=nbins, range=(-L[d] / 2, L[d] / 2))
        out[ax] = {'counts': h.tolist(),
                   'relative_std': float(h.std() / h.mean()) if h.mean() > 0 else None}
    return out


# ------------------------------------------------------------------- MSD
def unwrap(positions, images, L):
    """Unwrap with STORED image flags -- never frame-to-frame differencing."""
    L = np.asarray(L, dtype=np.float64).reshape(3)
    return (np.asarray(positions, dtype=np.float64)
            + np.asarray(images, dtype=np.float64) * L)


def log_lags(nmax, per_decade=24):
    """Log-spaced integer lags in [1, nmax]: an unweighted log-log fit on
    linearly spaced lags is dominated by the top of the decade."""
    if nmax < 1:
        return np.zeros(0, dtype=int)
    n = max(2, int(np.ceil(per_decade * np.log10(max(nmax, 2)))) + 1)
    lags = np.unique(np.round(np.logspace(0, np.log10(nmax), n)).astype(int))
    return lags[(lags >= 1) & (lags <= nmax)]


def msd_window(traj, remove_com=True, per_decade=24, lag_frac=4):
    """MSD over a window, averaged over ALL time origins inside the window.

    traj: (nframes, nparticles, 3) UNWRAPPED positions for the window only.
    remove_com: subtract the species centre-of-mass displacement, which is not
    single-particle motion.  lag_frac: longest lag = (nwin-1)//lag_frac, so
    even the longest lag still averages over ~3/4 of the window as origins.
    """
    traj = np.asarray(traj, dtype=np.float64)
    nw = traj.shape[0]
    if remove_com:
        traj = traj - traj.mean(axis=1, keepdims=True)
    lmax = max(1, (nw - 1) // lag_frac)
    lags = log_lags(lmax, per_decade)
    msd = np.empty(len(lags))
    for k, lag in enumerate(lags):
        d = traj[lag:] - traj[:-lag]
        msd[k] = float((d * d).sum(axis=2).mean())
    return lags, msd


def loglog_slope_last_decade(lags, msd, dt_per_frame=1.0, decades=1.0):
    """Slope of log(msd) vs log(t) over the last `decades` of available lag."""
    t = np.asarray(lags, dtype=np.float64) * dt_per_frame
    m = np.asarray(msd, dtype=np.float64)
    ok = (t > 0) & (m > 0) & np.isfinite(m)
    t, m = t[ok], m[ok]
    if len(t) < 3:
        return None, None, 0
    tmin = t.max() / (10.0 ** decades)
    sel = t >= tmin
    if sel.sum() < 3:
        sel = np.ones(len(t), dtype=bool)
    p = np.polyfit(np.log10(t[sel]), np.log10(m[sel]), 1)
    return float(p[0]), float(p[1]), int(sel.sum())


def classify_slope(s):
    """Catalogue classification: >=0.85 diffusive, <=0.35 arrested, else sub."""
    if s is None:
        return 'unknown'
    if s >= 0.85:
        return 'diffusive'
    if s <= 0.35:
        return 'arrested'
    return 'sub-diffusive'
