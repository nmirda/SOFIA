#!/usr/bin/env python3
"""Reference measurement of dynamical arrest, matched to the bd-gel-arrest protocol.

Same conventions the task prescribed, so the numbers are comparable with the agent's:
  - unwrapped coordinates, colloid centre-of-mass drift removed
  - MSD in a LATE window = last quarter of the run so far, multiple time origins
  - log-log slope over the last decade of lag in that window
  - the same six extension points: 1,2,3,5,7,10 x 1e7 gelation steps
Plus final-frame structure and both pore-size definitions.
"""
import argparse, json, time
import numpy as np, gsd.hoomd
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt


def load(path):
    """Load one trajectory, or several parts given as a comma-separated list.

    Chained runs overlap by one frame -- the continuation writes its starting
    configuration, which is the previous part's last frame -- so drop any frame
    whose timestep is not strictly greater than the one before it. Without that
    the duplicated frame enters the MSD as a zero-displacement pair.
    """
    steps_a, pos_a, img_a = [], [], []
    L = R = None
    for p in path.split(","):
        with gsd.hoomd.open(p.strip(), "r") as t:
            n = len(t)
            if L is None:
                L = float(t[0].configuration.box[0])
                R = float(t[0].particles.diameter[0]) / 2.0
            for i in range(n):
                f = t[i]
                s = int(f.configuration.step)
                if steps_a and s <= steps_a[-1]:
                    continue
                steps_a.append(s)
                pos_a.append(np.array(f.particles.position))
                img_a.append(np.array(f.particles.image))
    return (np.array(steps_a), np.stack(pos_a), np.stack(img_a), L, R)


def late_slope(steps, pos, img, L, dt=1e-3, frac=0.25):
    """Late-window MSD slope, drift removed, log-log fit over the last decade of lag."""
    n = len(steps)
    i0 = int(n * (1 - frac))
    un = pos[i0:] + img[i0:] * L
    un = un - un.mean(axis=1, keepdims=True)          # remove colloid COM drift
    m = len(un)
    # Cap the lag at a quarter of the window. At lag = m-1 there is exactly ONE
    # time origin, so the MSD there is a single noisy sample and the log-log fit
    # becomes meaningless -- that is what produced slopes of -0.006 and 1.055 in
    # the same run. A quarter-window cap leaves >= 3x window/lag origins at the
    # longest lag (1876 at the production size), matching the agent's protocol.
    max_lag = max(4, m // 4)
    # Put ~24 lag points INSIDE the decade that will be fitted, instead of 24
    # across the whole range (which left only 9-13 in the fit and made the slope
    # scatter: 0.774 -> 0.137 -> 0.353 between neighbouring extensions). The
    # agent's record reports 24 fit points, so this matches its statistics.
    fit_lo = max(1.0, max_lag / 10.0)
    lags_fit = np.logspace(np.log10(fit_lo), np.log10(max_lag), 24)
    lags_low = np.logspace(0, np.log10(max(fit_lo, 2)), 8)
    lags = np.unique(np.round(np.concatenate([lags_low, lags_fit])).astype(int))
    lags = lags[(lags >= 1) & (lags <= max_lag)]
    msd = np.array([((un[k:] - un[:-k]) ** 2).sum(-1).mean() for k in lags])
    tau = lags * (steps[1] - steps[0]) * dt
    keep = tau >= tau.max() / 10.0                     # last decade
    if keep.sum() < 4:
        keep = np.ones_like(tau, bool)
    sl = np.polyfit(np.log10(tau[keep]), np.log10(msd[keep]), 1)[0]
    n_orig = m - int(lags[-1])
    return float(sl), float(msd[-1]), tau.tolist(), msd.tolist(), int(n_orig), int(keep.sum())


def structure(p, L, R, bond=2.1, overlap_tol=0.01):
    q = np.mod(p + L / 2, L)
    tree = cKDTree(q, boxsize=L)
    pairs = tree.query_pairs(bond, output_type="ndarray")
    N = len(p)
    deg = np.bincount(pairs.ravel(), minlength=N) if len(pairs) else np.zeros(N)
    # clusters
    parent = np.arange(N)
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for a, b in pairs:
        ra, rb = find(a), find(b)
        if ra != rb: parent[ra] = rb
    roots = np.array([find(i) for i in range(N)])
    _, sizes = np.unique(roots, return_counts=True)
    # percolation: winding of the largest cluster, via unwrapped BFS displacement
    big = roots == np.bincount(roots).argmax()
    perc = [False, False, False]
    idx = np.where(big)[0]
    if len(idx) > 1:
        pos_u = {idx[0]: np.zeros(3)}
        stack = [idx[0]]
        adj = {i: [] for i in idx}
        iset = set(idx.tolist())
        for a, b in pairs:
            if a in iset and b in iset:
                adj[a].append(b); adj[b].append(a)
        while stack:
            a = stack.pop()
            for b in adj[a]:
                d = q[b] - q[a]; d -= L * np.round(d / L)
                cand = pos_u[a] + d
                if b not in pos_u:
                    pos_u[b] = cand; stack.append(b)
                else:
                    diff = cand - pos_u[b]
                    for ax in range(3):
                        if abs(diff[ax]) > L / 2: perc[ax] = True
    npairs_ov = int((tree.query_pairs(2 * R - overlap_tol, output_type="ndarray").shape[0]))
    return dict(mean_coordination=float(deg.mean()), n_clusters=int(len(sizes)),
                largest_cluster_fraction=float(sizes.max() / N),
                percolates=[bool(x) for x in perc],
                n_percolating=int(sum(perc)), n_overlapping_pairs=npairs_ov)


def pore(p, L, R, n=160, mc=2_000_000, dr=0.05, seed=7):
    q = np.mod(p + L / 2, L); tree = cKDTree(q, boxsize=L)
    rng = np.random.default_rng(seed)
    pts = rng.uniform(0, L, size=(mc, 3))
    d, _ = tree.query(pts, k=1, workers=-1); d -= R
    delta = d[d > 0]
    h = L / n
    ax = (np.arange(n) + 0.5) * h
    gx, gy, gz = np.meshgrid(ax, ax, ax, indexing="ij")
    grid = np.stack([gx.ravel(), gy.ravel(), gz.ravel()], 1); del gx, gy, gz
    dg, _ = tree.query(grid, k=1, workers=-1); dg = (dg - R).reshape(n, n, n).astype(np.float32)
    del grid
    void = dg > 0
    dmax = float(dg.max()); pad = int(np.ceil(dmax / h)) + 2
    bg = np.zeros((n, n, n), np.float32)
    for r in dr * np.arange(int(dmax / dr), 0, -1):
        seeds = dg >= r
        if not seeds.any(): continue
        dist = distance_transform_edt(np.pad(~seeds, pad, mode="wrap"),
                                      sampling=h)[pad:pad+n, pad:pad+n, pad:pad+n]
        new = (dist <= r) & void & (bg == 0)
        bg[new] = r
    b = bg[void & (bg > 0)]
    f = lambda x: dict(mean=float(x.mean()), median=float(np.median(x)),
                       p95=float(np.percentile(x, 95)), max=float(x.max()))
    return dict(void_fraction=float((d > 0).mean()), torquato=f(delta),
                bg=f(b), grid=n, dr=dr)


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--seed-dir", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--gel", default=None,
                   help="comma-separated gelation parts; overrides the default single file")
    a = a.parse_args()
    t0 = time.time()
    gs, gp, gi, L, R = load(a.gel if a.gel else a.seed_dir + "/3-gelation/Gelation-BD.gsd")
    es, ep, ei, _, _ = load(a.seed_dir + "/2-equilibrium/Equilibrium-BD.gsd")
    gel0 = gs[0]
    out = {"seed_dir": a.seed_dir, "L": L, "R": R, "N": gp.shape[1],
           "gel_frames": len(gs), "gel_last_step": int(gs[-1]),
           "eq_frames": len(es), "extensions": []}
    for ext in (1, 2, 3, 5, 7, 10, 12.5, 15, 17.5, 20, 22.5, 25, 27.5, 30):
        target = gel0 + int(ext * 10_000_000)
        k = int(np.searchsorted(gs, target)) + 1
        if k > len(gs): continue
        sl, plateau, _, _, norig, nfit = late_slope(gs[:k], gp[:k], gi[:k], L)
        st = structure(gp[k-1], L, R)
        out["extensions"].append(dict(gelation_steps=int(gs[k-1] - gel0),
                                      late_window_slope=sl, plateau_msd_R2=plateau,
                                      n_origins_at_max_lag=norig, n_fit_points=nfit, **st))
        print(f"  ext {ext}e7: slope {sl:.3f} ({nfit} pts, {norig} origins)  "
              f"Z {st['mean_coordination']:.2f}  perc {st['n_percolating']}  "
              f"{time.time()-t0:.0f}s", flush=True)
    sl_eq, _, _, _, _, _ = late_slope(es, ep, ei, L, frac=1.0)
    # D from the longest lag, secant, for both
    def D_sec(steps, pos, img, frac):
        _, _, tau, msd, _, _ = late_slope(steps, pos, img, L, frac=frac)
        return msd[-1] / (6.0 * tau[-1])
    out["D_eq"] = D_sec(es, ep, ei, 1.0)
    out["D_gel"] = D_sec(gs, gp, gi, 0.25)
    out["D_ratio_eq_over_gel"] = out["D_eq"] / out["D_gel"]
    out["eq_late_slope"] = sl_eq
    out["pore_final"] = pore(gp[-1], L, R)
    out["seconds"] = time.time() - t0
    json.dump(out, open(a.out, "w"), indent=1)
    print(f"  D ratio {out['D_ratio_eq_over_gel']:.1f}  -> {a.out}  ({out['seconds']:.0f}s)")
