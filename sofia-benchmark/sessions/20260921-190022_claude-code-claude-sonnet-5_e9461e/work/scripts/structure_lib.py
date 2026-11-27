"""Shared structural analysis for BD colloid gel trajectories, task bd-gel-phi010.

Provides: overlap counting, bonded-network construction (contact-gap
convention), connected components, and periodic winding detection to decide
1D/2D/3D percolation. All functions take a single frame's wrapped positions
(as stored by HOOMD/GSD) and a cubic box edge length L.

Bond convention (see postprocessing_catalog "structure"): bond cutoff is a
CONTACT GAP, 2R + 0.1, NOT 2R + r_cut.
"""
import numpy as np


def wrapped_pair_vectors(pos, L):
    """All i<j pairwise minimum-image displacement vectors and distances.

    Returns (iu, ju, dr, dist) where iu, ju are 1-D index arrays of the
    upper-triangle pairs, dr is (npairs,3) minimum-image displacement
    (pos[ju] - pos[iu], wrapped), dist is (npairs,) distances.
    """
    n = pos.shape[0]
    iu, ju = np.triu_indices(n, k=1)
    raw = pos[ju] - pos[iu]
    nshift = np.round(raw / L)
    dr = raw - nshift * L
    dist = np.linalg.norm(dr, axis=1)
    return iu, ju, dr, dist, nshift


def count_overlaps(pos, L, R, tol=1e-6):
    """Pairs closer than 2R - tol. Returns (n_overlap, max_interpenetration)."""
    _, _, _, dist, _ = wrapped_pair_vectors(pos, L)
    pen = 2 * R - dist
    mask = pen > tol
    n_over = int(mask.sum())
    max_pen = float(pen[mask].max()) if n_over > 0 else 0.0
    return n_over, max_pen


def mean_coordination(pos, L, bond_cutoff):
    """Average number of bonded neighbours per particle (contact-gap bond)."""
    n = pos.shape[0]
    iu, ju, _, dist, _ = wrapped_pair_vectors(pos, L)
    bonded = dist < bond_cutoff
    deg = np.zeros(n, dtype=int)
    np.add.at(deg, iu[bonded], 1)
    np.add.at(deg, ju[bonded], 1)
    return float(deg.mean()), deg


def clusters_and_percolation(pos, L, bond_cutoff):
    """Connected components under the bond-cutoff graph, plus periodic
    winding test for 1D/2D/3D percolation of each cluster.

    Returns a dict with:
      labels: (N,) cluster id per particle
      sizes: dict cluster_id -> size
      largest_cluster_fraction: float
      n_clusters: int
      percolates_x/y/z: bool (True if ANY cluster winds in that axis)
      percolates_xyz: bool (all three simultaneously, same cluster or not --
                       per convention this means the network spans all 3
                       directions, which in practice is dominated by the
                       largest cluster)
      winding_by_cluster: dict cluster_id -> (wx, wy, wz)
    """
    n = pos.shape[0]
    iu, ju, _, dist, nshift = wrapped_pair_vectors(pos, L)
    bonded = dist < bond_cutoff
    edges_i = iu[bonded]
    edges_j = ju[bonded]
    edges_shift = nshift[bonded]  # integer shift n_ij such that dr = raw - n_ij*L

    adjacency = [[] for _ in range(n)]
    for e in range(len(edges_i)):
        i = int(edges_i[e])
        j = int(edges_j[e])
        s = edges_shift[e]
        adjacency[i].append((j, s))
        adjacency[j].append((i, -s))

    labels = -np.ones(n, dtype=int)
    winding_by_cluster = {}
    cluster_id = 0
    for start in range(n):
        if labels[start] != -1:
            continue
        labels[start] = cluster_id
        shift_of = {start: np.zeros(3)}
        winds = np.zeros(3, dtype=bool)
        stack = [start]
        while stack:
            node = stack.pop()
            for neighbor, s in adjacency[node]:
                new_shift = shift_of[node] + s
                if neighbor not in shift_of:
                    shift_of[neighbor] = new_shift
                    labels[neighbor] = cluster_id
                    stack.append(neighbor)
                else:
                    diff = new_shift - shift_of[neighbor]
                    winds |= np.abs(np.round(diff)) > 0.5
        winding_by_cluster[cluster_id] = tuple(bool(w) for w in winds)
        cluster_id += 1

    sizes = {}
    for cid in range(cluster_id):
        sizes[cid] = int((labels == cid).sum())
    largest_cid = max(sizes, key=sizes.get)
    largest_cluster_fraction = sizes[largest_cid] / n

    percolates_x = any(w[0] for w in winding_by_cluster.values())
    percolates_y = any(w[1] for w in winding_by_cluster.values())
    percolates_z = any(w[2] for w in winding_by_cluster.values())
    n_dirs = int(percolates_x) + int(percolates_y) + int(percolates_z)

    return dict(
        labels=labels,
        sizes=sizes,
        n_clusters=cluster_id,
        largest_cluster_fraction=largest_cluster_fraction,
        largest_cluster_id=largest_cid,
        percolates_x=percolates_x,
        percolates_y=percolates_y,
        percolates_z=percolates_z,
        n_percolating_dirs=n_dirs,
        percolates_xyz=(percolates_x and percolates_y and percolates_z),
        winding_by_cluster=winding_by_cluster,
    )


def cluster_size_distribution(sizes_dict):
    """Return sorted array of cluster sizes (descending)."""
    return np.array(sorted(sizes_dict.values(), reverse=True))
