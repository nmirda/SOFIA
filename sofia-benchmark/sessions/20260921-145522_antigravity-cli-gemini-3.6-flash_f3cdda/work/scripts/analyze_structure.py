import gsd.hoomd
import numpy as np
import scipy.spatial
import json
import os

def analyze_trajectory(gsd_path, bond_cutoff=2.1, overlap_cutoff=1.98):
    if not os.path.exists(gsd_path):
        return None

    traj = gsd.hoomd.open(gsd_path, 'r')
    frames_data = []
    
    first_1d = None
    first_2d = None
    first_3d = None
    
    for idx, frame in enumerate(traj):
        step = int(frame.configuration.step)
        pos = frame.particles.position
        N = len(pos)
        L = float(frame.configuration.box[0])
        
        pos_w = (pos + 0.5 * L) % L
        tree = scipy.spatial.cKDTree(pos_w, boxsize=[L, L, L])
        
        # Overlaps
        pairs_overlap = tree.query_pairs(r=overlap_cutoff)
        n_overlap = len(pairs_overlap)
        
        # Min distance
        all_pairs_close = list(tree.query_pairs(r=2.0))
        if all_pairs_close:
            min_d = 2.0
            for i, j in all_pairs_close:
                dr = pos_w[i] - pos_w[j]
                dr = dr - L * np.round(dr / L)
                d = np.linalg.norm(dr)
                if d < min_d:
                    min_d = d
            max_interpen = float(max(0.0, 2.0 - min_d))
        else:
            max_interpen = 0.0

        # Bonds and adjacency
        pairs_bond = list(tree.query_pairs(r=bond_cutoff))
        adj = {i: [] for i in range(N)}
        for i, j in pairs_bond:
            adj[i].append(j)
            adj[j].append(i)
            
        coordinations = [len(adj[i]) for i in range(N)]
        mean_z = float(np.mean(coordinations))
        
        # Connected components and percolation winding test
        visited = set()
        clusters = []
        
        perc_x_global = False
        perc_y_global = False
        perc_z_global = False
        
        for root in range(N):
            if root not in visited:
                unwrapped_pos = {root: np.array([0.0, 0.0, 0.0])}
                queue = [root]
                visited.add(root)
                cluster_nodes = []
                
                while queue:
                    curr = queue.pop(0)
                    cluster_nodes.append(curr)
                    for nbr in adj[curr]:
                        dr = pos_w[nbr] - pos_w[curr]
                        dr = dr - L * np.round(dr / L)
                        if nbr not in unwrapped_pos:
                            unwrapped_pos[nbr] = unwrapped_pos[curr] + dr
                            visited.add(nbr)
                            queue.append(nbr)
                
                clusters.append(cluster_nodes)
                
                # Check all edges in cluster for periodic winding
                for i in cluster_nodes:
                    for j in adj[i]:
                        dr = pos_w[j] - pos_w[i]
                        dr = dr - L * np.round(dr / L)
                        w = (unwrapped_pos[i] + dr) - unwrapped_pos[j]
                        if abs(w[0]) > 0.5 * L: perc_x_global = True
                        if abs(w[1]) > 0.5 * L: perc_y_global = True
                        if abs(w[2]) > 0.5 * L: perc_z_global = True

        cluster_sizes = [len(c) for c in clusters]
        n_clusters = len(clusters)
        largest_cluster_frac = float(max(cluster_sizes) / N)
        
        n_perc_dims = int(perc_x_global) + int(perc_y_global) + int(perc_z_global)
        
        if n_perc_dims >= 1 and first_1d is None:
            first_1d = step
        if n_perc_dims >= 2 and first_2d is None:
            first_2d = step
        if n_perc_dims == 3 and first_3d is None:
            first_3d = step

        fdata = {
            "step": step,
            "largest_cluster_fraction": largest_cluster_frac,
            "n_clusters": n_clusters,
            "mean_coordination": mean_z,
            "percolates_x": perc_x_global,
            "percolates_y": perc_y_global,
            "percolates_z": perc_z_global,
            "n_percolating_dims": n_perc_dims,
            "n_overlapping_pairs": int(n_overlap),
            "max_interpenetration": max_interpen,
            "cluster_size_distribution": cluster_sizes if idx == len(traj) - 1 else None
        }
        frames_data.append(fdata)

    # Sustained 3D percolation check (10 consecutive frames)
    sustained_3d_start = None
    consec_3d = 0
    for idx, fd in enumerate(frames_data):
        if fd["n_percolating_dims"] == 3:
            consec_3d += 1
            if consec_3d == 10 and sustained_3d_start is None:
                sustained_3d_start = frames_data[idx - 9]["step"]
        else:
            consec_3d = 0

    return {
        "frames": frames_data,
        "first_1d_step": first_1d,
        "first_2d_step": first_2d,
        "first_3d_step": first_3d,
        "sustained_3d_percolation_start_step": sustained_3d_start,
        "final_cluster_distribution": frames_data[-1]["cluster_size_distribution"] if frames_data else []
    }

def main():
    gel_res = analyze_trajectory("outputs/gel.gsd")
    eq_res = analyze_trajectory("outputs/eq.gsd")
    
    out = {
        "gel": gel_res,
        "eq": eq_res
    }
    
    with open("outputs/structure.json", "w") as f:
        json.dump(out, f, indent=2)
    print("Saved outputs/structure.json")

if __name__ == "__main__":
    main()
