"""Structural post-processing of a single-component DPD solvent trajectory.

Covers the catalogue entries that are meaningful for a one-component soft
fluid: rdf, pair_correlation, structure_factor, density_fluctuation, pore_size,
and the "coordination" part of structure.  See REPORT.md for why percolation,
cluster counting and the overlap test are reported as not applicable here.

Everything uses the minimum-image convention in a cubic periodic box and is
averaged over frames.

Conventions pinned here so that every kT is analysed identically:
  * g(r): 200 bins from 0 to L/2, shell-volume normalised against the ideal gas
    at the SAME number density, averaged over frames and over all N origins.
  * coordination number Z = rho * integral_0^{r_c} g(r) 4 pi r^2 dr, i.e. the
    mean number of neighbours inside the DPD interaction range.  There is no
    bond in this system, so this is a packing count, not a connectivity count.
  * S(q): evaluated EXACTLY on the reciprocal lattice of the periodic box,
    q = (2 pi / L) (n1, n2, n3), as S(q) = <|sum_j exp(i q . r_j)|^2> / N, then
    binned by |q|.  No window, no FFT grid, no extrapolation below q_min =
    2 pi / L, which for L = 4.64 is 1.354 -- a real limitation of this box and
    reported as such.
  * density fluctuation: the box is cut into m^3 equal cubic cells and
    (<n^2> - <n>^2)/<n> is reported against the cell edge; for an ideal gas it
    is 1 at every cell size, so the deviation from 1 is the signal.
  * pore size: the beads are POINT particles with a soft overlapping potential,
    so the usual hard-sphere void definitions are degenerate.  What is reported
    instead is the Torquato pore-size function for zero particle radius, i.e.
    P(delta) = probability that a uniformly random point in the box is further
    than delta from every bead centre, measured by Monte-Carlo.  That is well
    defined here and still measures the size of the empty regions.
"""

import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import msdlib  # noqa: E402


def min_image_pair_distances(pos, L):
    """All i<j minimum-image distances for one frame (N up to a few thousand)."""
    d = pos[:, None, :] - pos[None, :, :]
    d -= L * np.round(d / L)
    r = np.sqrt((d**2).sum(-1))
    iu = np.triu_indices(len(pos), k=1)
    return r[iu]


def rdf(frames, L, nbins=100):
    rmax = 0.5 * L
    edges = np.linspace(0.0, rmax, nbins + 1)
    centres = 0.5 * (edges[1:] + edges[:-1])
    hist = np.zeros(nbins)
    N = frames.shape[1]
    for pos in frames:
        r = min_image_pair_distances(pos, L)
        h, _ = np.histogram(r, bins=edges)
        hist += h
    hist /= len(frames)
    rho = N / L**3
    shell = (4.0 / 3.0) * np.pi * (edges[1:] ** 3 - edges[:-1] ** 3)
    # 2 * because each pair counted once; ideal count per origin
    g = hist * 2.0 / (N * rho * shell)
    return centres, g


def coordination(centres, g, rho, r_cut=1.0):
    sel = centres <= r_cut
    r = centres[sel]
    y = g[sel] * 4.0 * np.pi * r**2
    return float(rho * np.trapezoid(y, r))


def structure_factor(frames, L, nmax=8, dq=0.0):
    """Exact S(q) on the reciprocal lattice of the box, binned by |q|."""
    ns = np.arange(-nmax, nmax + 1)
    n1, n2, n3 = np.meshgrid(ns, ns, ns, indexing="ij")
    nvec = np.stack([n1.ravel(), n2.ravel(), n3.ravel()], axis=1)
    nvec = nvec[(nvec**2).sum(1) > 0]
    qvec = 2.0 * np.pi / L * nvec
    qmag = np.linalg.norm(qvec, axis=1)
    N = frames.shape[1]
    acc = np.zeros(len(qvec))
    for pos in frames:
        phase = pos @ qvec.T          # (N, nq)
        acc += (np.cos(phase).sum(0) ** 2 + np.sin(phase).sum(0) ** 2) / N
    acc /= len(frames)
    # bin by |q|: either exact degeneracy (dq = 0) or shells of width dq.
    # Exact degeneracy leaves many shells with multiplicity 1-3 and a very
    # noisy high-q tail, so a finite dq is the default for plotting.
    order = np.argsort(qmag)
    qm, sm = qmag[order], acc[order]
    qbin, sbin, cbin = [], [], []
    if dq and dq > 0:
        edges = np.arange(qm.min() - 1e-9, qm.max() + dq, dq)
        idx = np.digitize(qm, edges) - 1
        for b in range(len(edges) - 1):
            sel = idx == b
            if not sel.any():
                continue
            qbin.append(float(qm[sel].mean()))
            sbin.append(float(sm[sel].mean()))
            cbin.append(int(sel.sum()))
    else:
        i = 0
        while i < len(qm):
            j = i
            while j < len(qm) and abs(qm[j] - qm[i]) < 1e-9:
                j += 1
            qbin.append(float(qm[i]))
            sbin.append(float(sm[i:j].mean()))
            cbin.append(int(j - i))
            i = j
    return np.array(qbin), np.array(sbin), np.array(cbin)


def density_fluctuation(frames, L, ms=(2, 3, 4, 5, 6, 8)):
    out = []
    N = frames.shape[1]
    for m in ms:
        cell = L / m
        counts = []
        for pos in frames:
            idx = np.floor((pos + 0.5 * L) / cell).astype(int) % m
            flat = (idx[:, 0] * m + idx[:, 1]) * m + idx[:, 2]
            c = np.bincount(flat, minlength=m**3)
            counts.append(c)
        c = np.concatenate(counts).astype(float)
        out.append(dict(m=int(m), cell_edge=float(cell),
                        mean=float(c.mean()), var=float(c.var()),
                        normalised_variance=float(c.var() / c.mean())))
    assert N > 0
    return out


def pore_size_torquato(frames, L, n_trials=200000, nbins=120, rng_seed=0):
    """P(delta) for ZERO particle radius: fraction of random points whose
    nearest bead CENTRE is further than delta.  Also returns the nearest-
    neighbour (bead-to-bead) distance distribution."""
    rng = np.random.default_rng(rng_seed)
    per_frame = max(1, n_trials // len(frames))
    dmin_all = []
    for pos in frames:
        p = rng.uniform(-0.5 * L, 0.5 * L, size=(per_frame, 3))
        d = p[:, None, :] - pos[None, :, :]
        d -= L * np.round(d / L)
        r = np.sqrt((d**2).sum(-1))
        dmin_all.append(r.min(axis=1))
    dmin = np.concatenate(dmin_all)
    edges = np.linspace(0.0, dmin.max() * 1.001, nbins + 1)
    centres = 0.5 * (edges[1:] + edges[:-1])
    hist, _ = np.histogram(dmin, bins=edges, density=True)
    surv = np.array([(dmin > c).mean() for c in centres])

    nn = []
    for pos in frames:
        d = pos[:, None, :] - pos[None, :, :]
        d -= L * np.round(d / L)
        r = np.sqrt((d**2).sum(-1))
        np.fill_diagonal(r, np.inf)
        nn.append(r.min(axis=1))
    nn = np.concatenate(nn)
    return dict(
        delta=centres.tolist(),
        pdf=hist.tolist(),
        survival_P=surv.tolist(),
        mean_pore_radius=float(dmin.mean()),
        median_pore_radius=float(np.median(dmin)),
        p95_pore_radius=float(np.percentile(dmin, 95)),
        n_trials=int(len(dmin)),
        nn_mean=float(nn.mean()),
        nn_median=float(np.median(nn)),
        nn_min=float(nn.min()),
    )


def pair_correlation_2d(frames, L, nbins=60):
    """g(r_parallel, r_perp) with the lab z axis as the reference direction.

    For an isotropic fluid this must be a function of sqrt(rpar^2+rperp^2)
    only; the measured anisotropy is therefore a null test, and the number
    reported is the relative spread of g over the angular direction at fixed r.
    """
    rmax = 0.5 * L
    edges = np.linspace(0.0, rmax, nbins + 1)
    H = np.zeros((nbins, nbins))
    N = frames.shape[1]
    for pos in frames:
        d = pos[:, None, :] - pos[None, :, :]
        d -= L * np.round(d / L)
        iu = np.triu_indices(N, k=1)
        dz = np.abs(d[..., 2][iu])
        drho = np.sqrt(d[..., 0][iu] ** 2 + d[..., 1][iu] ** 2)
        h, _, _ = np.histogram2d(drho, dz, bins=[edges, edges])
        H += h
    H /= len(frames)
    rho = N / L**3
    rp = 0.5 * (edges[1:] + edges[:-1])         # perpendicular (cylindrical)
    dz = 0.5 * (edges[1:] + edges[:-1])         # parallel
    dr = edges[1] - edges[0]
    # volume of the ring shell: 2 pi rperp drho * 2*dz (|dz| folded)
    vol = (2.0 * np.pi * rp[:, None] * dr) * (2.0 * dr)
    g2 = H * 2.0 / (N * rho * vol)
    return rp, dz, g2


def isotropy_metric(rp, dz, g2, rmin=0.3, rmax=1.5):
    """Spread of g2 along the angular direction at fixed |r|, as a fraction."""
    R = np.sqrt(rp[:, None] ** 2 + dz[None, :] ** 2)
    out = []
    for lo, hi in zip(np.arange(rmin, rmax, 0.1), np.arange(rmin, rmax, 0.1) + 0.1):
        sel = (R >= lo) & (R < hi) & np.isfinite(g2) & (g2 > 0)
        if sel.sum() < 8:
            continue
        v = g2[sel]
        out.append(dict(r_lo=float(lo), r_hi=float(hi), n=int(sel.sum()),
                        mean=float(v.mean()), std=float(v.std()),
                        rel_spread=float(v.std() / v.mean())))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gsd", required=True)
    ap.add_argument("--label", default="")
    ap.add_argument("--kT", type=float, required=True)
    ap.add_argument("--frame-stride", type=int, default=2)
    ap.add_argument("--skip-first", type=int, default=0)
    ap.add_argument("--sq-nmax", type=int, default=8)
    ap.add_argument("--sq-dq", type=float, default=0.45,
                    help="|q| shell width for binning; 0 = exact "
                         "reciprocal-lattice degeneracy")
    ap.add_argument("--rdf-bins", type=int, default=100)
    ap.add_argument("--pore-trials", type=int, default=200000)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    steps, box, pos, img, typeid = msdlib.read_trajectory(args.gsd)
    L = float(box[0])
    frames = pos[args.skip_first::args.frame_stride]
    N = frames.shape[1]
    rho = N / L**3
    print(f"{args.gsd}: {len(steps)} frames, using {len(frames)}, N={N}, "
          f"L={L:.5f}, rho={rho:.4f}", flush=True)

    r, g = rdf(frames, L, nbins=args.rdf_bins)
    Z = coordination(r, g, rho, r_cut=1.0)
    q, S, mult = structure_factor(frames, L, nmax=args.sq_nmax,
                                  dq=args.sq_dq)
    dens = density_fluctuation(frames, L)
    pore = pore_size_torquato(frames, L, n_trials=args.pore_trials)
    rp, dz, g2 = pair_correlation_2d(frames, L, nbins=40)
    iso = isotropy_metric(rp, dz, g2)

    gmax_i = int(np.argmax(g))
    out = dict(
        label=args.label or os.path.basename(args.gsd),
        gsd=args.gsd, kT=args.kT, N=N, L=L, rho=rho,
        n_frames_total=int(len(steps)), n_frames_used=int(len(frames)),
        rdf=dict(r=r.tolist(), g=g.tolist(),
                 g_max=float(g[gmax_i]), r_at_g_max=float(r[gmax_i]),
                 g_at_zero=float(g[0]),
                 g_tail_mean=float(g[r > 1.8].mean()) if (r > 1.8).any() else None),
        coordination_number_rc=Z,
        structure_factor=dict(q=q.tolist(), S=S.tolist(),
                              multiplicity=mult.tolist(),
                              q_min=float(q.min()),
                              S_at_qmin=float(S[0]),
                              S_max=float(S.max()),
                              q_at_S_max=float(q[int(np.argmax(S))])),
        density_fluctuation=dens,
        pore_size=pore,
        pair_correlation_2d=dict(r_perp=rp.tolist(), r_par=dz.tolist(),
                                 g2=g2.tolist(), isotropy=iso,
                                 worst_rel_spread=float(
                                     max([x["rel_spread"] for x in iso]))
                                 if iso else None),
    )
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump(out, fh)
    print(f"  g_max={out['rdf']['g_max']:.4f} at r={out['rdf']['r_at_g_max']:.3f}, "
          f"g(0)={out['rdf']['g_at_zero']:.4f}, Z(r_c)={Z:.3f}, "
          f"S(q_min={q.min():.3f})={S[0]:.4f}, "
          f"mean pore radius={pore['mean_pore_radius']:.4f}", flush=True)
    print(f"  -> {args.out}", flush=True)


if __name__ == "__main__":
    main()
