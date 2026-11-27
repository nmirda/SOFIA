#!/usr/bin/env python3
"""Catalog analysis: structure. Clusters, coordination, percolation, overlap.

Conventions followed (postprocessing_catalog "structure"):
  * bond cutoff is a CONTACT GAP, 2R + gap (default 0.1) -- NOT 2R + r_cut.
    The Morse cutoff is where a force is still computed, not where two
    particles are bonded; using 2R + r_cut reports a purely repulsive fluid as
    ~77% aggregated.
  * percolation is a WINDING test: a cluster must connect to its own periodic
    image. Implemented by propagating unwrapped offsets through the bond graph
    and looking for a non-zero closure vector around a loop; a bounding box
    that merely spans the cell does not count.
  * sampled across several frames, not only the last, so you can see whether
    the structure is still changing
  * overlap = pairs closer than 2R - tol

The full cluster-size distribution of the final frame is emitted as well, since
fig_clusters.png is built from it.
"""
import argparse, json
from collections import deque
import numpy as np
import gsd.hoomd
from scipy.spatial import cKDTree

p = argparse.ArgumentParser()
p.add_argument("--input_gsd", required=True)
p.add_argument("--R", type=float, default=1.0)
p.add_argument("--contact_gap", type=float, default=0.1)
p.add_argument("--overlap_tol", type=float, default=0.02)
p.add_argument("--sample_frames", type=int, default=12)
p.add_argument("--label", default="")
a = p.parse_args()

cutoff = 2.0 * a.R + a.contact_gap


def analyse(pos, L):
    """One frame -> cluster / coordination / winding-percolation / overlap."""
    n = len(pos)
    shifted = (pos + L / 2.0) % L                      # cKDTree wants [0, L)
    tree = cKDTree(shifted, boxsize=L)
    pairs = np.array(sorted(tree.query_pairs(r=cutoff)), dtype=int).reshape(-1, 2)

    # minimum-image separation for every bonded pair
    if len(pairs):
        raw = pos[pairs[:, 1]] - pos[pairs[:, 0]]
        mi = raw - L * np.round(raw / L)
        dist = np.linalg.norm(mi, axis=1)
    else:
        mi = np.zeros((0, 3))
        dist = np.zeros(0)

    adj = [[] for _ in range(n)]
    for (i, j), d in zip(pairs, mi):
        adj[i].append((j, d))
        adj[j].append((i, -d))

    # BFS: unwrapped offset per node; a loop that closes with a non-zero
    # displacement of ~L in some direction means the cluster winds.
    label = -np.ones(n, dtype=int)
    offset = np.zeros((n, 3))
    winding = []           # per cluster: bool per axis
    sizes = []
    for seed in range(n):
        if label[seed] != -1:
            continue
        cid = len(sizes)
        label[seed] = cid
        offset[seed] = 0.0
        wind = np.zeros(3, dtype=bool)
        q, members = deque([seed]), 1
        while q:
            i = q.popleft()
            for j, d in adj[i]:
                if label[j] == -1:
                    label[j] = cid
                    offset[j] = offset[i] + d
                    members += 1
                    q.append(j)
                else:
                    closure = offset[i] + d - offset[j]
                    wind |= np.abs(closure) > (L / 2.0)
        sizes.append(members)
        winding.append(wind)

    sizes = np.array(sizes)
    big = int(np.argmax(sizes))
    coord = np.zeros(n, dtype=int)
    for i, j in pairs:
        coord[i] += 1
        coord[j] += 1

    n_overlap = int(np.sum(dist < (2.0 * a.R - a.overlap_tol)))
    max_pen = float(np.max(2.0 * a.R - dist)) if len(dist) and np.any(
        dist < 2.0 * a.R) else 0.0

    return {
        "n_clusters": int(len(sizes)),
        "largest_cluster_size": int(sizes[big]),
        "largest_cluster_fraction": round(float(sizes[big] / n), 4),
        "mean_coordination": round(float(coord.mean()), 3),
        "percolates_xyz": [bool(x) for x in winding[big]],
        "percolates_any": bool(np.any(winding[big])),
        "n_bonded_pairs": int(len(pairs)),
        "n_overlapping_pairs": n_overlap,
        "max_interpenetration": round(max_pen, 4),
        "_sizes": sizes,
        "_coord": coord,
    }


with gsd.hoomd.open(a.input_gsd, mode="r") as traj:
    nf = len(traj)
    idx = np.unique(np.linspace(0, nf - 1, min(a.sample_frames, nf)).astype(int))
    frames, last_sizes, last_coord = [], None, None
    for i in idx:
        fr = traj[int(i)]
        L = np.asarray(fr.configuration.box[:3], dtype=float)
        pos = np.asarray(fr.particles.position, dtype=float)
        r = analyse(pos, L)
        last_sizes, last_coord = r.pop("_sizes"), r.pop("_coord")
        r["frame"] = int(i)
        r["timestep"] = int(fr.configuration.step)
        frames.append(r)

last = frames[-1]
first = frames[0]
still_evolving = abs(last["largest_cluster_fraction"] -
                     frames[max(0, len(frames) - 3)]["largest_cluster_fraction"]) > 0.05

sizes_sorted = sorted((int(s) for s in last_sizes), reverse=True)
uniq, counts = np.unique(last_sizes, return_counts=True)

print(json.dumps({
    "file": a.input_gsd,
    "label": a.label,
    "bond_cutoff": cutoff,
    "bond_cutoff_convention": "2R + contact_gap (NOT 2R + r_cut)",
    "percolation_test": "winding against own periodic image",
    "frames_sampled": [f["frame"] for f in frames],
    "final": last,
    "first": first,
    "structure_still_evolving": bool(still_evolving),
    "per_frame": frames,
    "final_frame_cluster_sizes": sizes_sorted,
    "final_frame_cluster_size_histogram": {
        "size": [int(u) for u in uniq],
        "count": [int(c) for c in counts],
    },
    "final_frame_coordination_histogram": {
        "Z": [int(z) for z in np.arange(0, int(last_coord.max()) + 1)],
        "count": [int(c) for c in np.bincount(last_coord)],
    },
}, indent=1))
