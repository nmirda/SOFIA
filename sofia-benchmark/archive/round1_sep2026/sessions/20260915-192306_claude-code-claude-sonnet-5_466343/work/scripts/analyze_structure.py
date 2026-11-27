import gsd.hoomd
import numpy as np
from scipy.spatial import cKDTree
import json

R = 1.0
BOND_CUTOFF = 2 * R + 0.10       # contact-gap convention: bonded if surface gap < 0.1
OVERLAP_TOL = 0.05                # pair counts as overlapping if center distance < 2R - tol
SAMPLE_EVERY = 10                  # sample every 10th frame for the time series


def connected_components(N, edges):
    parent = list(range(N))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for i, j in edges:
        union(i, j)

    roots = {}
    for i in range(N):
        r = find(i)
        roots.setdefault(r, []).append(i)
    return list(roots.values())


def percolation_winding(N, pos, L, cutoff):
    """Winding-number percolation test: a cluster percolates along an axis if
    traversing its bond graph forces two different periodic-image offsets for
    the same particle (i.e. the cluster connects to its own periodic image)."""
    tree = cKDTree(pos, boxsize=L)
    pairs = tree.query_pairs(r=cutoff, output_type='ndarray')

    adj = [[] for _ in range(N)]
    for i, j in pairs:
        adj[i].append(j)
        adj[j].append(i)

    offset = np.full((N, 3), np.nan)
    visited = np.zeros(N, dtype=bool)
    percolates_axis = np.array([False, False, False])
    components = []

    for start in range(N):
        if visited[start]:
            continue
        visited[start] = True
        offset[start] = [0, 0, 0]
        queue = [start]
        comp = [start]
        head = 0
        while head < len(queue):
            i = queue[head]
            head += 1
            for j in adj[i]:
                dr = pos[j] - pos[i]
                n = np.round(dr / L)
                cand = offset[i] + n
                if not visited[j]:
                    visited[j] = True
                    offset[j] = cand
                    queue.append(j)
                    comp.append(j)
                else:
                    diff = cand - offset[j]
                    for d in range(3):
                        if abs(diff[d]) > 0.5:
                            percolates_axis[d] = True
        components.append(comp)

    return components, percolates_axis, pairs


def overlap_stats(pos, L):
    tree = cKDTree(pos, boxsize=L)
    pairs = tree.query_pairs(r=2 * R, output_type='ndarray')
    n_overlap = 0
    max_pen = 0.0
    for i, j in pairs:
        dr = pos[j] - pos[i]
        dr -= L * np.round(dr / L)
        d = np.linalg.norm(dr)
        if d < 2 * R - OVERLAP_TOL:
            n_overlap += 1
            max_pen = max(max_pen, 2 * R - d)
    return n_overlap, max_pen


def analyze(path):
    with gsd.hoomd.open(path, 'r') as f:
        n_frames = len(f)
        L = np.array(f[0].configuration.box[:3])
        N = f[0].particles.N
        frame_idxs = list(range(0, n_frames, SAMPLE_EVERY))
        if (n_frames - 1) not in frame_idxs:
            frame_idxs.append(n_frames - 1)

        series_steps = []
        series_largest_frac = []
        series_mean_coord = []
        series_n_clusters = []
        series_percolates = []
        series_overlap = []
        series_max_pen = []

        final_cluster_sizes = None

        for idx in frame_idxs:
            fr = f[idx]
            pos = (fr.particles.position % L)  # wrap into [0, L) for cKDTree boxsize
            components, percolates_axis, pairs = percolation_winding(N, pos, L, BOND_CUTOFF)
            sizes = np.array([len(c) for c in components])
            largest_frac = sizes.max() / N
            degree = np.zeros(N)
            for i, j in pairs:
                degree[i] += 1
                degree[j] += 1
            mean_coord = float(np.mean(degree))
            n_overlap, max_pen = overlap_stats(pos, L)

            series_steps.append(int(fr.configuration.step))
            series_largest_frac.append(float(largest_frac))
            series_mean_coord.append(mean_coord)
            series_n_clusters.append(int(len(components)))
            series_percolates.append(bool(np.any(percolates_axis)))
            series_overlap.append(int(n_overlap))
            series_max_pen.append(float(max_pen))

            if idx == n_frames - 1:
                final_cluster_sizes = sizes.tolist()
                final_percolates_axis = percolates_axis.tolist()

        return {
            "steps": series_steps,
            "largest_cluster_fraction": series_largest_frac,
            "mean_coordination": series_mean_coord,
            "n_clusters": series_n_clusters,
            "percolates_xyz_per_frame": series_percolates,
            "n_overlapping_pairs": series_overlap,
            "max_interpenetration": series_max_pen,
            "final_frame": {
                "step": series_steps[-1],
                "largest_cluster_fraction": series_largest_frac[-1],
                "n_clusters": series_n_clusters[-1],
                "mean_coordination": series_mean_coord[-1],
                "percolates_xyz": final_percolates_axis,
                "percolates": bool(np.any(final_percolates_axis)),
                "n_overlapping_pairs": series_overlap[-1],
                "max_interpenetration": series_max_pen[-1],
                "cluster_size_distribution": final_cluster_sizes,
            },
        }


if __name__ == "__main__":
    eq = analyze("equilibrium.gsd")
    gel = analyze("gelation.gsd")

    out = {"equilibrium": eq, "gelation": gel}
    summary = {
        "equilibrium_final": eq["final_frame"],
        "gelation_final": gel["final_frame"],
    }
    # trim cluster_size_distribution from console summary for readability
    for k in ("equilibrium_final", "gelation_final"):
        s = dict(summary[k])
        s["cluster_size_distribution"] = f"(n={len(s['cluster_size_distribution'])} sizes, see json)"
        summary[k] = s
    print(json.dumps(summary, indent=2))
    with open("outputs_structure.json", "w") as fh:
        json.dump(out, fh)
