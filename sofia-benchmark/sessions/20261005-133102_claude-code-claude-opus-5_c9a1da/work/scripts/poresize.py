#!/usr/bin/env python
"""Pore-size analysis of the FINAL gelation frame, colloids only, periodic.

Two definitions, both on the void phase, both reported as RADII (a
surface-to-point distance), in units where the colloid radius R = 1:

  Torquato pore-size function P(delta)
      delta(x) = min_i |x - r_i|_pbc - R  for x drawn uniformly in the void,
      i.e. the distance from a random void point to the nearest colloid
      SURFACE.  P is its probability density and
      F(delta) = P(pore size >= delta) the complementary cumulative.
      Estimated by Monte-Carlo with rejection: uniform trial points in the
      periodic box, keep those with min_i |x - r_i| > R.  The acceptance rate
      is the void fraction and must equal 1 - phi_colloid.

  Bhattacharya-Gubbins r_BG(x)
      r_BG(x) = max_c { d(c) : |x - c|_pbc <= d(c) },  d(c) = min_i |c-r_i|-R,
      the radius of the largest entirely-void sphere that contains x.  This is
      non-local: a point pressed against a strand still inherits the radius of
      the cavity it sits in.

      The maximisation runs over a candidate set of sphere centres c:
        * the point x itself (always feasible, |x-x| = 0 <= delta(x)), which
          makes r_BG(x) >= delta(x) true BY CONSTRUCTION -- the required
          inequality can then only be broken by a coding error, and it is
          checked pointwise anyway;
        * every vertex of the periodic Voronoi diagram of the colloid centres
          (the exact local maxima of d, i.e. the maximal inscribed spheres);
        * the void cells of a uniform cubic grid of spacing h = L/n.
      The optimal centre lies on the medial axis but generally NOT at a
      Voronoi vertex: it can sit inside a Voronoi edge or face, where the
      containment constraint |x-c| <= d(c) binds.  The vertex set alone
      therefore underestimates r_BG, which is why the grid is needed and why h
      is the numerical resolution of the method.

      h is controlled two-sidedly.  With rho = h*sqrt(3)/2 the largest distance
      from any point to the nearest grid node:
        lower bound  paint each candidate with its own radius d(c)  -- every
                     sphere used is genuinely void, so this can only
                     underestimate, and it increases monotonically as h -> 0;
        upper bound  paint radius d(c) + 2 rho and assign that value -- for the
                     true optimum c* the nearest node c_g has d(c_g) >= d(c*)-rho
                     and |x - c_g| <= d(c*) + rho <= d(c_g) + 2 rho, so the
                     inflated sweep cannot miss it.
      The two brackets the exact answer; their gap is the discretisation error.

  Everything uses the minimum-image convention on the cubic periodic box
  (scipy cKDTree with boxsize=L), on the colloids only -- the DPD solvent is
  filtered out at analysis time.

Run:  python scripts/poresize.py --gsd outputs/Gelation-DPD-part00.gsd
"""
import argparse
import json
import time

import numpy as np
import gsd.hoomd
from scipy.spatial import Voronoi, cKDTree

T0 = time.time()


def log(msg):
    print(f"[poresize {time.time()-T0:7.1f}s] {msg}", flush=True)


def load_final_colloids(path, colloid_type="B", expect_n=0):
    with gsd.hoomd.open(path, mode="r") as traj:
        n_frames = len(traj)
        frame = traj[-1]
        step = int(frame.configuration.step)
        types = list(frame.particles.types)
        typeid = np.asarray(frame.particles.typeid)
        pos = np.asarray(frame.particles.position, dtype=np.float64)
        box = np.asarray(frame.configuration.box, dtype=np.float64)
    counts = np.bincount(typeid, minlength=len(types))
    cid = types.index(colloid_type) if colloid_type in types else int(np.argmin(counts))
    if expect_n and counts[cid] != expect_n:
        raise SystemExit(f"expected {expect_n} colloids, type {types[cid]} has {counts[cid]}")
    return dict(n_frames=n_frames, step=step, types=types, colloid_typeid=cid,
                n_total=int(pos.shape[0]), pos=pos[typeid == cid], box=box)


def wrap01(pos, L):
    """HOOMD stores positions in [-L/2, L/2); cKDTree(boxsize=) wants [0, L)."""
    return np.clip(np.mod(pos + L / 2.0, L), 0.0, np.nextafter(L, 0.0))


def voronoi_vertices_pbc(pos01, L):
    """Vertices of the periodic Voronoi diagram, wrapped into [0, L)."""
    shifts = np.array([[i, j, k] for i in (-1, 0, 1) for j in (-1, 0, 1)
                       for k in (-1, 0, 1)], dtype=np.float64) * L
    rep = (pos01[None, :, :] + shifts[:, None, :]).reshape(-1, 3)
    v = Voronoi(rep).vertices
    v = v[np.all(np.isfinite(v), axis=1)]
    v = v[np.all((v >= 0.0) & (v < L), axis=1)]
    _, uniq = np.unique(np.round(v / 1e-6).astype(np.int64), axis=0,
                        return_index=True)
    return v[np.sort(uniq)]


def grid_candidates(n, L, tree, R, margin, chunk=2_000_000):
    """Cell centres of an n^3 cubic grid with d(c) > -margin, and their d(c)."""
    h = L / n
    ax = (np.arange(n) + 0.5) * h
    gx, gy, gz = np.meshgrid(ax, ax, ax, indexing="ij")
    pts = np.stack([gx.ravel(), gy.ravel(), gz.ravel()], axis=1)
    d = np.empty(pts.shape[0])
    for s in range(0, pts.shape[0], chunk):
        d[s:s + chunk] = tree.query(pts[s:s + chunk], k=1, workers=-1)[0]
    d -= R
    keep = d > -margin
    return pts[keep], d[keep], h


def sample_void(tree, L, R, n_trials, rng, chunk=1_000_000):
    """Uniform trial points; keep the void ones and their surface distance."""
    pts, dists, n_tot = [], [], 0
    while n_tot < n_trials:
        m = min(chunk, n_trials - n_tot)
        x = rng.random((m, 3)) * L
        d = tree.query(x, k=1, workers=-1)[0]
        keep = d > R
        pts.append(x[keep])
        dists.append(d[keep] - R)
        n_tot += m
    return np.concatenate(pts), np.concatenate(dists), n_tot


def bg_sweep(sample_pts, delta, cand, cand_d, L, block=4096, verbose=True):
    """r_BG at every sample point: candidates painted in descending d(c).

    Exact for the given candidate set.  Two loss-free prunings:
      * a sample point whose current r_BG already exceeds the largest d(c) left
        in the sweep can never be improved again -> retired from the tree;
      * a candidate with no live sample point inside its own ball paints
        nothing -> skipped (one vectorised nearest-neighbour query per block).
    """
    n = sample_pts.shape[0]
    keep = cand_d > 0.0
    cand, cand_d = cand[keep], cand_d[keep]
    order = np.argsort(cand_d)[::-1]
    cand, cand_d = cand[order], cand_d[order]
    bg = delta.copy()
    done = np.zeros(n, dtype=bool)          # value is final
    live = np.arange(n)                     # indices currently in the tree
    tree = cKDTree(sample_pts, boxsize=L)
    tree_live = live.size
    for s in range(0, cand.shape[0], block):
        e = min(s + block, cand.shape[0])
        rmax = cand_d[s]
        newly = live[(~done[live]) & (bg[live] >= rmax)]
        if newly.size:
            done[newly] = True
        n_live = int((~done[live]).sum())
        if n_live == 0:
            break
        if n_live < 0.5 * tree_live:        # rebuild on a shrunken live set
            live = live[~done[live]]
            tree = cKDTree(sample_pts[live], boxsize=L)
            tree_live = live.size
            if verbose:
                log(f"    rebuild: {tree_live} live, d={rmax:.3f}, "
                    f"candidate {s}/{cand.shape[0]}")
        nnd = tree.query(cand[s:e], k=1, workers=-1)[0]
        surv = np.nonzero(nnd <= cand_d[s:e])[0]
        if surv.size == 0:
            continue
        lists = tree.query_ball_point(cand[s:e][surv], cand_d[s:e][surv],
                                      workers=-1, return_sorted=False)
        for k, idx in zip(surv, lists):
            if not len(idx):
                continue
            gi = live[np.asarray(idx, dtype=np.int64)]
            gi = gi[~done[gi]]
            if gi.size:
                bg[gi] = cand_d[s + k]
                done[gi] = True
    np.maximum(bg, delta, out=bg)           # c = x is always a valid centre
    return bg


def stats(a):
    return dict(mean=float(np.mean(a)), median=float(np.median(a)),
                p95=float(np.percentile(a, 95)), max=float(np.max(a)),
                min=float(np.min(a)), n=int(a.size))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gsd", default="outputs/Gelation-DPD-part00.gsd")
    ap.add_argument("--R", type=float, default=1.0)
    ap.add_argument("--trials", type=int, default=8_000_000,
                    help="uniform trial points for the Torquato / void-fraction MC")
    ap.add_argument("--bg-samples", type=int, default=400_000,
                    help="void points at which r_BG is evaluated")
    ap.add_argument("--grids", type=int, nargs="+", default=[64, 96, 128, 176],
                    help="candidate-grid sizes n (h = L/n); the last is the answer")
    ap.add_argument("--xcheck-candidates", type=int, default=2_000_000,
                    help="random trial points for the independent candidate set")
    ap.add_argument("--xcheck-points", type=int, default=50_000)
    ap.add_argument("--seed", type=int, default=20260928)
    ap.add_argument("--out", default="outputs/poresize.json")
    ap.add_argument("--colloid-type", default="B",
                    help="type name of the colloids; a single-type BD run has "
                         "only \"A\", which the minority-species fallback picks")
    ap.add_argument("--expect-n", type=int, default=0,
                    help="assert this many colloids (0 = no assertion)")
    ap.add_argument("--npz", default="outputs/poresize-samples.npz")
    args = ap.parse_args()

    info = load_final_colloids(args.gsd, args.colloid_type, args.expect_n)
    L = float(info["box"][0])
    assert np.allclose(info["box"][:3], L), "non-cubic box"
    assert np.allclose(info["box"][3:], 0.0), "tilted box"
    R = args.R
    pos = wrap01(info["pos"], L)
    N, V = pos.shape[0], L ** 3
    phi = N * (4.0 / 3.0) * np.pi * R ** 3 / V
    log(f"frame {info['n_frames']-1} step {info['step']}: {N} colloids of "
        f"{info['n_total']} particles, L={L:.6f}, phi_colloid={phi:.6f}")

    tree = cKDTree(pos, boxsize=L)
    nn = tree.query(pos, k=2, workers=-1)[0][:, 1]
    log(f"closest colloid-colloid centre distance {nn.min():.6f} (2R = {2*R})")

    # ---------- Torquato + void fraction ------------------------------------
    rng = np.random.default_rng(args.seed)
    pts, delta, n_trials = sample_void(tree, L, R, args.trials, rng)
    vf = pts.shape[0] / n_trials
    vf_se = float(np.sqrt(vf * (1 - vf) / n_trials))
    log(f"void fraction {vf:.6f} +- {vf_se:.6f}  (1 - phi = {1-phi:.6f}, "
        f"{abs(vf-(1-phi))/vf_se:.2f} sigma)")

    # ---------- exact maximal-inscribed-sphere centres ----------------------
    vv = voronoi_vertices_pbc(pos, L)
    dvv = tree.query(vv, k=1, workers=-1)[0] - R
    vv, dvv = vv[dvv > 0], dvv[dvv > 0]
    log(f"{vv.shape[0]} periodic Voronoi vertices in the void; largest "
        f"inscribed sphere radius {dvv.max():.4f}")

    # ---------- Bhattacharya-Gubbins, convergence in the grid spacing h -----
    nb = min(args.bg_samples, pts.shape[0])
    xs, ds = pts[:nb], delta[:nb]
    conv, bg = [], None
    for n in args.grids:
        rho = np.sqrt(3.0) * L / n / 2.0
        gp, gd, h = grid_candidates(n, L, tree, R, margin=2 * rho)
        log(f"grid n={n} h={h:.4f} rho={rho:.4f}: {gp.shape[0]} cells")
        cand = np.concatenate([vv, gp])
        cand_d = np.concatenate([dvv, gd])
        t = time.time()
        bg = bg_sweep(xs, ds, cand, cand_d, L)
        lo = stats(bg)
        up = stats(bg_sweep(xs, ds, cand, cand_d + 2 * rho, L, verbose=False))
        log(f"  n={n}: lower mean {lo['mean']:.4f} median {lo['median']:.4f} "
            f"p95 {lo['p95']:.4f} | upper mean {up['mean']:.4f} "
            f"({time.time()-t:.0f}s)")
        conv.append(dict(grid_n=n, h=h, rho=rho, n_candidates=int(cand.shape[0]),
                         n_bg_samples=nb, bg=lo, bg_upper_bound=up,
                         bracket_width_of_mean=up["mean"] - lo["mean"]))
        del gp, gd, cand, cand_d
    h_final, rho_final = L / args.grids[-1], np.sqrt(3.0) * L / args.grids[-1] / 2

    conv_mc = [dict(n_void_samples=int(max(1000, delta.size * f)),
                    torquato=stats(delta[:max(1000, int(delta.size * f))]),
                    bg=stats(bg[:max(1000, int(nb * f))]))
               for f in (1 / 8, 1 / 4, 1 / 2, 1.0)]

    diff = bg - ds
    log(f"BG - Torquato: min {diff.min():.3e}, violations "
        f"{int((diff < 0).sum())}, mean {diff.mean():.4f}")

    # ---------- independent random candidate set as a cross-check -----------
    cpts, cd, _ = sample_void(tree, L, R, args.xcheck_candidates, rng)
    nx = min(args.xcheck_points, nb)
    bg_rand = bg_sweep(xs[:nx], ds[:nx], cpts, cd, L, verbose=False)
    xdiff = bg[:nx] - bg_rand
    log(f"cross-check vs {cpts.shape[0]} random void centres: "
        f"min(BG_grid - BG_random) {xdiff.min():.4f}, mean {xdiff.mean():.4f}, "
        f"fraction improved by random {float((xdiff<0).mean()):.4f}")

    res = dict(
        source=dict(gsd=args.gsd, frame_index=info["n_frames"] - 1,
                    step=info["step"], n_frames=info["n_frames"], n_colloid=N,
                    n_particles_total=info["n_total"], types=info["types"],
                    colloid_typeid=info["colloid_typeid"]),
        convention=dict(
            reported_quantity="RADIUS (point-to-nearest-surface distance), not diameter",
            units="colloid radii (R = 1)", R=R, box_L=L, volume=V,
            phi_colloid=phi, periodic="minimum image, cubic box",
            phase="void phase only, colloids only (DPD solvent ignored)",
            torquato="delta(x) = min_i |x-r_i|_pbc - R, x uniform in the void",
            bg="max_c d(c) s.t. |x-c|_pbc <= d(c); candidates = x itself, the "
               "periodic Voronoi vertices, and the void cells of an h-grid"),
        resolution=dict(
            n_trial_points=n_trials, n_void_samples_torquato=int(delta.size),
            n_void_samples_bg=nb, candidate_grid_spacing_h_final=h_final,
            candidate_grid_n_final=args.grids[-1],
            h_in_colloid_radii=h_final / R, rho_final=float(rho_final),
            mc_se_of_mean_torquato=float(np.std(delta) / np.sqrt(delta.size)),
            mc_se_of_mean_bg=float(np.std(bg) / np.sqrt(nb)),
            note="two numerical parameters: the Monte-Carlo sample count (both "
                 "definitions) and the BG candidate-grid spacing h.  The h "
                 "series is bracketed from below (valid spheres) and above "
                 "(radii inflated by h*sqrt(3)), so the discretisation error "
                 "is bounded, not merely extrapolated."),
        checks=dict(
            void_fraction_sampled=vf, void_fraction_standard_error=vf_se,
            void_fraction_expected=float(1 - phi),
            void_fraction_abs_error=float(abs(vf - (1 - phi))),
            void_fraction_error_in_sigma=float(abs(vf - (1 - phi)) / vf_se),
            void_fraction_ok=bool(abs(vf - (1 - phi)) < 5 * vf_se),
            bg_ge_torquato_min_difference=float(diff.min()),
            bg_ge_torquato_n_violations=int((diff < 0).sum()),
            bg_ge_torquato_ok=bool((diff >= 0).all()),
            bg_ge_torquato_mean_gap=float(diff.mean()),
            xcheck_n_random_centres=int(cpts.shape[0]),
            xcheck_n_points=int(nx),
            xcheck_min_grid_minus_random=float(xdiff.min()),
            xcheck_mean_grid_minus_random=float(xdiff.mean()),
            xcheck_fraction_random_better=float((xdiff < 0).mean()),
            min_colloid_centre_separation=float(nn.min())),
        torquato=stats(delta), bg=stats(bg),
        largest_inscribed_sphere_radius=float(dvv.max()),
        convergence_grid=conv, convergence_mc=conv_mc,
        runtime_s=time.time() - T0)
    with open(args.out, "w") as f:
        json.dump(res, f, indent=1)
    np.savez_compressed(args.npz, delta=delta.astype(np.float32),
                        bg=bg.astype(np.float32),
                        delta_bg_points=ds.astype(np.float32),
                        void_fraction=vf, L=L, R=R, phi=phi, h=h_final,
                        step=info["step"])
    log(f"wrote {args.out} and {args.npz}")
    print(json.dumps({k: res[k] for k in
                      ("checks", "torquato", "bg", "resolution",
                       "largest_inscribed_sphere_radius")}, indent=1))


if __name__ == "__main__":
    main()
