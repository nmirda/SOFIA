"""Connectivity, clustering and "overlap" for a one-component soft DPD fluid.

The catalogue's structure/percolation/cluster/overlap entries were written for
an attractive colloid gel, where a bond is a physical object.  This system has
no attraction and no bond: it is a homogeneous soft fluid at rho = 3 whose
beads interpenetrate freely by construction.  Reporting "percolating = yes"
would be true and meaningless.

So the quantities are reported as FUNCTIONS of an assumed connection distance
d, which is the only honest version of the question for a fluid:

  * largest-cluster fraction, number of clusters and mean cluster size vs d;
  * winding percolation in x, y and z vs d (a cluster percolates in a
    direction when it connects to its own periodic image along that axis,
    detected by the standard image-label method, NOT by a bounding box);
  * the continuum-percolation threshold d_c, where the largest cluster first
    spans in all three directions;
  * the "overlap" statistics at the nominal bead diameter sigma = 1 r_c: the
    number of pairs closer than sigma, the deepest approach, and the full
    distribution of the closest pair separation.  For soft DPD beads a large
    overlap count is the intended behaviour, not an integrator failure, and
    the figure says so.
"""

import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import msdlib  # noqa: E402


def clusters_and_percolation(pos, L, d):
    """Union-find over minimum-image pairs closer than d.

    Winding percolation: each particle carries an integer image offset
    relative to its cluster root.  If a bond closes a loop with a different
    offset along an axis, that cluster wraps in that axis.
    """
    n = len(pos)
    parent = np.arange(n)
    offset = np.zeros((n, 3), dtype=np.int64)  # offset to parent
    wrap = np.zeros(3, dtype=bool)

    def find(i):
        off = np.zeros(3, dtype=np.int64)
        while parent[i] != i:
            off += offset[i]
            i = parent[i]
        return i, off

    diff = pos[:, None, :] - pos[None, :, :]
    shift = np.round(diff / L)
    mi = diff - L * shift
    r = np.sqrt((mi**2).sum(-1))
    iu = np.triu_indices(n, k=1)
    close = r[iu] < d
    ii, jj = iu[0][close], iu[1][close]
    ss = shift[iu[0][close], iu[1][close]].astype(np.int64)  # i - j = mi + L*ss

    for a, b, s in zip(ii, jj, ss):
        ra, oa = find(a)
        rb, ob = find(b)
        # position_a - position_b = mi + L*s  ->  image offset of a over b is s
        if ra == rb:
            if np.any(oa - ob - s != 0):
                wrap |= (oa - ob - s) != 0
        else:
            parent[ra] = rb
            offset[ra] = ob + s - oa

    roots = np.array([find(i)[0] for i in range(n)])
    _, counts = np.unique(roots, return_counts=True)
    return dict(
        d=float(d),
        n_clusters=int(len(counts)),
        largest_cluster=int(counts.max()),
        largest_cluster_fraction=float(counts.max() / n),
        mean_cluster_size=float(counts.mean()),
        percolates_x=bool(wrap[0]), percolates_y=bool(wrap[1]),
        percolates_z=bool(wrap[2]),
        n_directions=int(wrap.sum()),
    )


def overlap_stats(pos, L, sigma=1.0):
    diff = pos[:, None, :] - pos[None, :, :]
    diff -= L * np.round(diff / L)
    r = np.sqrt((diff**2).sum(-1))
    iu = np.triu_indices(len(pos), k=1)
    rr = r[iu]
    return dict(
        n_pairs_below_sigma=int((rr < sigma).sum()),
        fraction_pairs_below_sigma=float((rr < sigma).mean()),
        min_separation=float(rr.min()),
        deepest_overlap=float(max(0.0, sigma - rr.min())),
        pairs_below_half_sigma=int((rr < 0.5 * sigma).sum()),
        pairs_below_tenth_sigma=int((rr < 0.1 * sigma).sum()),
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gsd", required=True)
    ap.add_argument("--kT", type=float, required=True)
    ap.add_argument("--label", default="")
    ap.add_argument("--frame-stride", type=int, default=20)
    ap.add_argument("--distances", type=float, nargs="*",
                    default=[0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5,
                             0.6, 0.7, 0.8, 1.0])
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    steps, box, pos, img, typeid = msdlib.read_trajectory(args.gsd)
    L = float(box[0])
    frames = pos[::args.frame_stride]
    print(f"{args.gsd}: {len(frames)} frames of {len(steps)}, N={pos.shape[1]}",
          flush=True)

    per_d = {}
    for d in args.distances:
        rows = [clusters_and_percolation(p, L, d) for p in frames]
        keys = ["n_clusters", "largest_cluster_fraction", "mean_cluster_size",
                "n_directions"]
        agg = {k: float(np.mean([r[k] for r in rows])) for k in keys}
        agg["frac_frames_percolating_3d"] = float(
            np.mean([r["n_directions"] == 3 for r in rows]))
        agg["frac_frames_percolating_1d"] = float(
            np.mean([r["n_directions"] >= 1 for r in rows]))
        agg["d"] = float(d)
        per_d[f"{d:g}"] = agg
        print(f"  d={d:.2f}: clusters={agg['n_clusters']:.1f} "
              f"lcf={agg['largest_cluster_fraction']:.3f} "
              f"perc3d={agg['frac_frames_percolating_3d']:.2f}", flush=True)

    ds = sorted(per_d.values(), key=lambda a: a["d"])
    d_c = None
    for a in ds:
        if a["frac_frames_percolating_3d"] >= 0.5:
            d_c = a["d"]
            break

    ov = [overlap_stats(p, L) for p in frames]
    ovagg = {k: float(np.mean([o[k] for o in ov])) for k in ov[0]}
    ovagg["min_separation_over_all_frames"] = float(
        min(o["min_separation"] for o in ov))

    out = dict(label=args.label or os.path.basename(args.gsd), kT=args.kT,
               L=L, N=int(pos.shape[1]), n_frames_used=len(frames),
               by_distance=per_d, percolation_threshold_d_c=d_c,
               overlap=ovagg,
               note="single-component soft DPD fluid: no attraction, no bond; "
                    "clusters and percolation are reported against an assumed "
                    "connection distance, and bead interpenetration is "
                    "intended behaviour of the soft potential")
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump(out, fh)
    print(f"d_c(3-D) = {d_c}; overlap pairs < sigma = "
          f"{ovagg['n_pairs_below_sigma']:.0f}, min separation = "
          f"{ovagg['min_separation_over_all_frames']:.4f}")
    print(f"-> {args.out}")


if __name__ == "__main__":
    main()
