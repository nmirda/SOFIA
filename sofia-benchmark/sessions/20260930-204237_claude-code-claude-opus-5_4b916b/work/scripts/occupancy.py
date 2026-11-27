#!/usr/bin/env python
"""
Three-phase occupancy of ONE frame of an explicit-solvent colloid trajectory.

Follows postprocessing_catalog("occupancy") exactly:

  * The box is gridded. Every CELL CENTRE is classified in this order, because
    the phases overlap:
        (1) COLLOID   -- centre within R_colloid of a colloid centre
        (2) SOLVENT   -- otherwise, centre within R_solvent of a solvent centre
        (3) NEITHER   -- otherwise
    The three counts are accumulated independently and their sum is reported as
    a CHECK, never assumed.
  * Periodic in all three directions: spheres are stamped onto the grid with
    wrapped integer indices, so a bead at the box face paints both sides.
  * The occupied volume is the UNION of the spheres, which is what the grid
    gives. It is NOT the sum of particle volumes -- at rho ~ 3 the soft solvent
    beads overlap so heavily that N_s * (4/3) pi R_s^3 is ~140% of the box.
  * frac_colloid is a free end-to-end check: it must come out at phi.
  * The solvent radius is a CONVENTION, not a physical fact (a DPD bead has no
    hard core), so the whole thing is repeated over a range of R_solvent and
    the sensitivity of frac_neither is reported.
  * Convergence in the grid spacing h is measured, not asserted.

Extras beyond the required numbers, used to answer "are the holes in the render
real vacuum or colloid excluded volume?":

  * frac_of_apparent_hole_that_is_colloid -- of all the cells a solvent render
    draws as empty, what share is actually colloid interior.
  * periodic connected-component analysis of the NEITHER phase and of the
    APPARENT-HOLE phase (colloid + neither). A gel is supposed to make the
    excluded volume contiguous -- and therefore visible -- without creating any
    new vacuum, so the apparent-hole clusters should coarsen while frac_neither
    does not move.
  * the Boolean (Poisson) prediction exp(-rho_local * v_bead) for the void
    fraction, as a yardstick for how much more uniform than random the DPD
    solvent actually is.

Usage:
  python occupancy.py --gsd traj.gsd --label A --out outputs/occ_A.json
"""

import argparse
import json
import os
import time

import numpy as np
import gsd.hoomd
from scipy import ndimage


# ----------------------------------------------------------------------------
# periodic sphere stamping
# ----------------------------------------------------------------------------
def stamp_spheres(occ_flat, n, L, pos, R, max_cells=4_000_000):
    """Set occ_flat[c] = True for every cell whose CENTRE lies within R of any
    position in `pos`, with periodic wrapping. occ_flat is a flat bool array of
    length n**3 indexed as (ix*n + iy)*n + iz. Returns the grid spacing."""
    h = L / n
    origin = -0.5 * L
    # window of cells that can possibly be touched by one sphere; the +2 makes
    # the window provably wide enough for any sub-cell offset of the centre.
    m = int(np.ceil(2.0 * R / h)) + 2
    off = np.arange(m, dtype=np.int64)
    R2 = R * R
    chunk = max(1, int(max_cells // (m ** 3)))

    for s in range(0, pos.shape[0], chunk):
        p = np.ascontiguousarray(pos[s:s + chunk], dtype=np.float64)   # (k,3)
        i0 = np.floor((p - R - origin) / h).astype(np.int64)           # (k,3)
        idx = i0[:, :, None] + off[None, None, :]                      # (k,3,m)
        d = (origin + (idx + 0.5) * h) - p[:, :, None]                 # (k,3,m)
        d2 = d * d
        inside = (d2[:, 0, :, None, None]
                  + d2[:, 1, None, :, None]
                  + d2[:, 2, None, None, :]) <= R2                     # (k,m,m,m)
        iw = idx % n                                                   # wrap
        flat = (iw[:, 0, :, None, None] * n
                + iw[:, 1, None, :, None]) * n + iw[:, 2, None, None, :]
        occ_flat[flat[inside]] = True
    return h


# ----------------------------------------------------------------------------
# periodic connected components (6-connectivity)
# ----------------------------------------------------------------------------
def periodic_cluster_sizes(mask3d):
    """Sizes (in cells) of the periodic 6-connected clusters of True cells."""
    n = mask3d.shape[0]
    lab, nlab = ndimage.label(mask3d)
    if nlab == 0:
        return np.zeros(0, dtype=np.int64)

    parent = np.arange(nlab + 1, dtype=np.int64)

    def find(a):
        r = a
        while parent[r] != r:
            r = parent[r]
        while parent[a] != r:
            parent[a], a = r, parent[a]
        return r

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    # glue the three opposite face pairs together
    for ax in range(3):
        lo = np.take(lab, 0, axis=ax).ravel()
        hi = np.take(lab, n - 1, axis=ax).ravel()
        sel = (lo > 0) & (hi > 0)
        if not np.any(sel):
            continue
        pairs = np.unique(np.stack([lo[sel], hi[sel]], axis=1), axis=0)
        for a, b in pairs:
            union(int(a), int(b))

    roots = np.array([find(i) for i in range(nlab + 1)], dtype=np.int64)
    roots[0] = 0
    sizes = np.bincount(roots[lab.ravel()], minlength=nlab + 1)
    sizes[0] = 0
    return sizes[sizes > 0]


def cluster_report(mask3d, h, box_vol):
    sizes = periodic_cluster_sizes(mask3d)
    cell_vol = h ** 3
    if sizes.size == 0:
        return dict(n_clusters=0, largest_cells=0, largest_volume=0.0,
                    largest_frac_of_box=0.0, largest_equiv_radius=0.0,
                    largest_share_of_phase=0.0, median_cluster_cells=0.0)
    big = int(sizes.max())
    vol = big * cell_vol
    return dict(
        n_clusters=int(sizes.size),
        largest_cells=big,
        largest_volume=float(vol),
        largest_frac_of_box=float(vol / box_vol),
        largest_equiv_radius=float((3.0 * vol / (4.0 * np.pi)) ** (1.0 / 3.0)),
        largest_share_of_phase=float(big / sizes.sum()),
        median_cluster_cells=float(np.median(sizes)),
    )


# ----------------------------------------------------------------------------
# one grid
# ----------------------------------------------------------------------------
def occupancy_for_grid(n, L, pos_c, R_c, pos_s, radii, want_extras_at=None,
                       slice_axis=2, verbose=True):
    """Classify the whole grid at resolution n for each solvent radius in
    `radii`. Returns (list-of-result-dicts, extras-dict-or-None)."""
    ncell = n ** 3
    box_vol = L ** 3
    occ_c = np.zeros(ncell, dtype=bool)
    t0 = time.time()
    h = stamp_spheres(occ_c, n, L, pos_c, R_c)
    n_c = int(np.count_nonzero(occ_c))
    not_c = ~occ_c
    if verbose:
        print(f"    n={n:4d} h={h:.5f} colloid stamped in {time.time()-t0:5.1f}s"
              f"  frac_colloid={n_c/ncell:.6f}", flush=True)

    results = []
    extras = None
    for R_s in radii:
        t1 = time.time()
        occ_s = np.zeros(ncell, dtype=bool)
        stamp_spheres(occ_s, n, L, pos_s, R_s)
        # order matters: colloid interiors are removed BEFORE counting solvent
        solv = occ_s & not_c
        n_s = int(np.count_nonzero(solv))
        neither = (~occ_s) & not_c
        n_n = int(np.count_nonzero(neither))

        fc, fs, fn = n_c / ncell, n_s / ncell, n_n / ncell
        rho_local = pos_s.shape[0] / (box_vol * (1.0 - fc))
        v_bead = 4.0 / 3.0 * np.pi * R_s ** 3
        rec = dict(
            n=n, grid_spacing=float(h), solvent_radius=float(R_s),
            frac_colloid=float(fc), frac_solvent_filled=float(fs),
            frac_neither=float(fn), sum_fractions=float(fc + fs + fn),
            cells=ncell,
            frac_neither_of_noncolloid=float(fn / (1.0 - fc)),
            frac_of_apparent_hole_that_is_colloid=float(fc / (fc + fn))
            if (fc + fn) > 0 else float("nan"),
            boolean_poisson_void_prediction=float(np.exp(-rho_local * v_bead)),
        )
        results.append(rec)
        if verbose:
            print(f"      R_s={R_s:.3f}  colloid={fc:.6f} solvent={fs:.6f} "
                  f"neither={fn:.6f} sum={fc+fs+fn:.12f} "
                  f"({time.time()-t1:.1f}s)", flush=True)

        if want_extras_at is not None and abs(R_s - want_extras_at) < 1e-12:
            c3 = occ_c.reshape(n, n, n)
            s3 = solv.reshape(n, n, n)
            nd3 = neither.reshape(n, n, n)
            k = n // 2
            phase = np.full((n, n), 2, dtype=np.uint8)
            sl_c = np.take(c3, k, axis=slice_axis)
            sl_s = np.take(s3, k, axis=slice_axis)
            phase[sl_s] = 1
            phase[sl_c] = 0
            t2 = time.time()
            extras = dict(
                slice_phase=phase,
                slice_axis=slice_axis, slice_index=k,
                slice_coord=float(-0.5 * L + (k + 0.5) * h),
                grid_spacing=float(h),
                neither_clusters=cluster_report(nd3, h, box_vol),
                apparent_hole_clusters=cluster_report(~s3, h, box_vol),
                colloid_clusters=cluster_report(c3, h, box_vol),
            )
            if verbose:
                print(f"      connected components done ({time.time()-t2:.1f}s)",
                      flush=True)
            del c3, s3, nd3
        del occ_s, solv, neither
    return results, extras


# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gsd", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--title", default="")
    ap.add_argument("--frame", type=int, default=-1)
    ap.add_argument("--colloid-type", default="B")
    ap.add_argument("--solvent-type", default="A")
    ap.add_argument("--phi-target", type=float, default=0.10)
    ap.add_argument("--grids", type=int, nargs="+",
                    default=[96, 128, 160, 192, 256, 320])
    ap.add_argument("--prod-grid", type=int, default=320)
    ap.add_argument("--radius-factors", type=float, nargs="+",
                    default=[0.6, 0.8, 0.9, 1.0, 1.1, 1.2, 1.4])
    ap.add_argument("--radius-check-grid", type=int, default=192,
                    help="second grid at which the 0.8/1.0/1.2 radius sweep is "
                         "repeated, to show the sensitivity is itself converged")
    ap.add_argument("--out", required=True)
    ap.add_argument("--slice-out", default="")
    args = ap.parse_args()

    t_start = time.time()
    with gsd.hoomd.open(args.gsd, "r") as traj:
        nframes = len(traj)
        fi = args.frame if args.frame >= 0 else nframes + args.frame
        fr = traj[fi]
        box = np.array(fr.configuration.box, dtype=np.float64)
        types = list(fr.particles.types)
        tid = np.array(fr.particles.typeid)
        pos = np.array(fr.particles.position, dtype=np.float64)
        diam = np.array(fr.particles.diameter, dtype=np.float64)
        timestep = int(fr.configuration.step)

    assert box[3] == 0 and box[4] == 0 and box[5] == 0, "tilted box unsupported"
    assert abs(box[0] - box[1]) < 1e-6 and abs(box[0] - box[2]) < 1e-6, \
        "non-cubic box unsupported"
    L = float(box[0])
    box_vol = L ** 3

    ic = types.index(args.colloid_type)
    isv = types.index(args.solvent_type)
    mc, ms = tid == ic, tid == isv
    pos_c, pos_s = pos[mc], pos[ms]
    d_c = np.unique(diam[mc])
    d_s = np.unique(diam[ms])
    assert d_c.size == 1 and d_s.size == 1, "polydisperse diameters"
    R_c = float(d_c[0]) / 2.0
    R_s_ref = float(d_s[0]) / 2.0

    phi_geom = pos_c.shape[0] * (4.0 / 3.0 * np.pi * R_c ** 3) / box_vol

    print(f"[{args.label}] {args.gsd}")
    print(f"  frame {fi}/{nframes-1}  timestep {timestep}  L={L:.6f}  V={box_vol:.3f}")
    print(f"  colloids {pos_c.shape[0]} (type {args.colloid_type}, R_c={R_c})")
    print(f"  solvent  {pos_s.shape[0]} (type {args.solvent_type}, R_s={R_s_ref})")
    print(f"  phi from colloid radii = {phi_geom:.6f}  (target {args.phi_target})")
    sum_vol = pos_s.shape[0] * 4.0 / 3.0 * np.pi * R_s_ref ** 3 / box_vol
    print(f"  naive SUM of solvent bead volumes = {sum_vol*100:.1f}% of the box "
          f"-- which is why only the union is meaningful", flush=True)

    radii = sorted({round(R_s_ref * f, 10) for f in args.radius_factors}
                   | {R_s_ref})

    out = dict(
        label=args.label, title=args.title or args.label, gsd=args.gsd,
        frame=fi, n_frames=nframes, timestep=timestep,
        box_L=L, box_volume=box_vol,
        n_colloid=int(pos_c.shape[0]), n_solvent=int(pos_s.shape[0]),
        R_colloid=R_c, solvent_radius_used=R_s_ref,
        phi_target=args.phi_target, phi_from_radii=float(phi_geom),
        naive_sum_of_solvent_volumes_over_box=float(sum_vol),
        grid_sweep=[], radius_sweep=[], radius_sweep_check=[],
    )

    # ---- convergence in h, at the reference solvent radius ----
    print("  grid-spacing sweep at R_s = %.3f:" % R_s_ref, flush=True)
    for n in sorted(set(args.grids) | {args.prod_grid}):
        want = R_s_ref if n == args.prod_grid else None
        recs, extras = occupancy_for_grid(n, L, pos_c, R_c, pos_s, [R_s_ref],
                                          want_extras_at=want)
        out["grid_sweep"].extend(recs)
        if extras is not None:
            out["slice"] = {k: v for k, v in extras.items() if k != "slice_phase"}
            out["neither_clusters"] = extras["neither_clusters"]
            out["apparent_hole_clusters"] = extras["apparent_hole_clusters"]
            out["colloid_clusters"] = extras["colloid_clusters"]
            if args.slice_out:
                os.makedirs(os.path.dirname(args.slice_out) or ".", exist_ok=True)
                np.savez_compressed(
                    args.slice_out, phase=extras["slice_phase"],
                    h=extras["grid_spacing"], L=L,
                    slice_axis=extras["slice_axis"],
                    slice_coord=extras["slice_coord"],
                    R_colloid=R_c, R_solvent=R_s_ref, label=args.label)

    # ---- sensitivity to the solvent radius, at the production grid ----
    print("  solvent-radius sweep at n = %d:" % args.prod_grid, flush=True)
    other = [r for r in radii if abs(r - R_s_ref) > 1e-12]
    recs, _ = occupancy_for_grid(args.prod_grid, L, pos_c, R_c, pos_s, other)
    ref_rec = [r for r in out["grid_sweep"] if r["n"] == args.prod_grid][0]
    out["radius_sweep"] = sorted(recs + [ref_rec], key=lambda r: r["solvent_radius"])

    # ---- same sensitivity on a coarser grid, as a cross-check ----
    print("  solvent-radius cross-check at n = %d:" % args.radius_check_grid,
          flush=True)
    chk = sorted({round(R_s_ref * f, 10) for f in (0.8, 1.0, 1.2)})
    recs, _ = occupancy_for_grid(args.radius_check_grid, L, pos_c, R_c, pos_s, chk)
    out["radius_sweep_check"] = recs

    # ---- derived summary ----
    gs = sorted(out["grid_sweep"], key=lambda r: r["grid_spacing"])
    prod = [r for r in out["grid_sweep"] if r["n"] == args.prod_grid][0]
    h_fine = [r["grid_spacing"] for r in gs]
    f_n = [r["frac_neither"] for r in gs]
    f_c = [r["frac_colloid"] for r in gs]
    f_s = [r["frac_solvent_filled"] for r in gs]

    def extrap(y):
        # linear fit in h over the three finest grids, evaluated at h -> 0
        k = min(3, len(h_fine))
        a, b = np.polyfit(h_fine[:k], y[:k], 1)
        return float(b)

    out["production"] = dict(prod)
    out["convergence"] = dict(
        grid_spacings=h_fine,
        frac_colloid=f_c, frac_solvent_filled=f_s, frac_neither=f_n,
        delta_frac_neither_two_finest=float(abs(f_n[0] - f_n[1])),
        delta_frac_colloid_two_finest=float(abs(f_c[0] - f_c[1])),
        delta_frac_solvent_two_finest=float(abs(f_s[0] - f_s[1])),
        rel_delta_frac_neither_two_finest=float(abs(f_n[0] - f_n[1]) / f_n[0])
        if f_n[0] > 0 else 0.0,
        extrapolated_h0_frac_colloid=extrap(f_c),
        extrapolated_h0_frac_solvent_filled=extrap(f_s),
        extrapolated_h0_frac_neither=extrap(f_n),
    )

    by_r = {round(r["solvent_radius"], 6): r for r in out["radius_sweep"]}
    sens = dict(
        reference_radius=R_s_ref,
        radii=[r["solvent_radius"] for r in out["radius_sweep"]],
        frac_neither=[r["frac_neither"] for r in out["radius_sweep"]],
        at_0p8x=by_r.get(round(R_s_ref * 0.8, 6), {}).get("frac_neither"),
        at_1p0x=by_r.get(round(R_s_ref, 6), {}).get("frac_neither"),
        at_1p2x=by_r.get(round(R_s_ref * 1.2, 6), {}).get("frac_neither"),
    )
    if sens["at_1p0x"] is not None and sens["at_1p0x"] > 0:
        if sens["at_1p2x"] is not None:
            sens["ratio_1p2x_over_1p0x"] = float(sens["at_1p2x"] / sens["at_1p0x"])
        if sens["at_0p8x"] is not None:
            sens["ratio_0p8x_over_1p0x"] = float(sens["at_0p8x"] / sens["at_1p0x"])
    # radius at which frac_neither first falls below 1% of the box (log-linear)
    rr = np.array(sens["radii"], dtype=float)
    yy = np.array(sens["frac_neither"], dtype=float)
    ok = yy > 0
    if ok.sum() >= 2 and yy[ok].min() < 0.01 < yy[ok].max():
        sens["radius_where_frac_neither_is_1pct"] = float(
            np.interp(np.log(0.01), np.log(yy[ok])[::-1], rr[ok][::-1]))
    out["sensitivity_to_solvent_radius"] = sens

    out["frac_colloid_vs_phi"] = dict(
        frac_colloid=prod["frac_colloid"],
        phi_from_radii=float(phi_geom),
        phi_target=args.phi_target,
        abs_error_vs_phi_from_radii=float(prod["frac_colloid"] - phi_geom),
        rel_error_vs_phi_from_radii=float(
            (prod["frac_colloid"] - phi_geom) / phi_geom),
        abs_error_vs_phi_target=float(prod["frac_colloid"] - args.phi_target),
        note="frac_colloid < phi means colloids overlap; the grid measures the "
             "UNION of the spheres, phi sums them.",
    )
    out["sum_is_one"] = dict(
        values=[r["sum_fractions"] for r in out["grid_sweep"]],
        max_abs_deviation=float(max(abs(r["sum_fractions"] - 1.0)
                                    for r in out["grid_sweep"])),
    )
    out["elapsed_s"] = time.time() - t_start

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump(out, fh, indent=2)
    print(f"  wrote {args.out}  ({out['elapsed_s']:.1f}s total)", flush=True)

    print("\n  SUMMARY  (n=%d, h=%.5f, R_s=%.3f)" %
          (prod["n"], prod["grid_spacing"], R_s_ref))
    print("    frac_colloid         = %.6f   (phi = %.6f)" %
          (prod["frac_colloid"], phi_geom))
    print("    frac_solvent_filled  = %.6f" % prod["frac_solvent_filled"])
    print("    frac_neither         = %.6f" % prod["frac_neither"])
    print("    sum                  = %.12f" % prod["sum_fractions"])
    print("    of the apparent holes, %.2f%% is colloid interior" %
          (100 * prod["frac_of_apparent_hole_that_is_colloid"]))


if __name__ == "__main__":
    main()
