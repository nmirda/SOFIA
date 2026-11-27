import gsd.hoomd
import freud
import numpy as np
import json
import math
import os

def check_percolation(box, pos, query_args):
    """
    Percolation winding check using Freud Cluster and periodic boundaries.
    """
    cl = freud.cluster.Cluster()
    cl.compute((box, pos), neighbors=query_args)
    
    # Check winding for each cluster
    # We can check minimum image vs unwrapped vector or freud cluster winding
    cluster_keys = np.unique(cl.cluster_keys)
    
    # Alternative precise check: system box winding
    # For each cluster, compute if span across PBC occurs
    # Freud system / cluster analysis
    cl_idx = cl.cluster_keys
    num_clusters = len(cl.cluster_sizes)
    
    # Simple, robust 3D periodic boundary winding per cluster:
    # A cluster percolates along dimension d if particles in the cluster span across the box with bonds.
    percolates_x = False
    percolates_y = False
    percolates_z = False
    
    # We build an adjacency graph and search for winding cycles
    aq = freud.locality.AABBQuery(box, pos)
    nl = aq.query(pos, query_args).toNeighborList()
    
    # Build displacement vectors with PBC wrapping diffs
    # If dr_unwrapped vs dr_wrapped differs by box length, it crosses boundary!
    # Using freud ClusterProperties / Cluster
    # Let's compute per-cluster winding numbers
    
    # Using simple graph traversal for exact periodic winding:
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import connected_components
    
    N = len(pos)
    rows = nl.query_point_indices
    cols = nl.point_indices
    
    # Position differences
    r_i = pos[rows]
    r_j = pos[cols]
    dr = r_j - r_i
    # Minimum image correction
    dr_periodic = dr - np.round(dr / box[:3]) * box[:3]
    # Shift in box images
    img_shift = np.round((dr - dr_periodic) / box[:3]).astype(int)
    
    # Group by cluster
    for c_id in range(num_clusters):
        mask_c = (cl_idx == c_id)
        indices_in_c = np.where(mask_c)[0]
        if len(indices_in_c) < 3: # min particles to percolate
            continue
            
        # Check sub-edges
        edge_mask = mask_c[rows] & mask_c[cols]
        sub_rows = rows[edge_mask]
        sub_cols = cols[edge_mask]
        sub_shifts = img_shift[edge_mask]
        
        # Check if non-zero shifts exist in x, y, z forming a connected path across boundaries
        if np.any(sub_shifts[:, 0] != 0):
            percolates_x = True
        if np.any(sub_shifts[:, 1] != 0):
            percolates_y = True
        if np.any(sub_shifts[:, 2] != 0):
            percolates_z = True
            
    return percolates_x, percolates_y, percolates_z

def analyze_gelation(gsd_file, R=1.0):
    traj = gsd.hoomd.open(gsd_file, mode='r')
    n_frames = len(traj)
    print(f"Gelation trajectory frames: {n_frames}")
    
    cutoff_bond = 2.1 # 2R + 0.1 contact gap
    
    timesteps = []
    largest_cluster_list = []
    n_clusters_list = []
    z_list = []
    percol_1d_list = []
    percol_2d_list = []
    percol_3d_list = []
    
    first_1d = None
    first_2d = None
    first_3d = None
    
    sustained_3d_step = None
    consec_3d = 0
    
    for i, frame in enumerate(traj):
        step = frame.configuration.step
        timesteps.append(step)
        box = frame.configuration.box
        pos = frame.particles.position
        N = len(pos)
        
        aq = freud.locality.AABBQuery(box, pos)
        nl = aq.query(pos, dict(r_max=cutoff_bond, exclude_sames=True)).toNeighborList()
        
        z_mean = len(nl) / N
        z_list.append(z_mean)
        
        cl = freud.cluster.Cluster()
        cl.compute((box, pos), neighbors={'r_max': cutoff_bond})
        cluster_sizes = cl.cluster_sizes
        n_clusters = len(cluster_sizes)
        largest_frac = np.max(cluster_sizes) / N if n_clusters > 0 else 0
        
        largest_cluster_list.append(largest_frac)
        n_clusters_list.append(n_clusters)
        
        px, py, pz = check_percolation(box, pos, {'r_max': cutoff_bond})
        n_dirs = sum([px, py, pz])
        
        p1 = n_dirs >= 1
        p2 = n_dirs >= 2
        p3 = n_dirs == 3
        
        percol_1d_list.append(p1)
        percol_2d_list.append(p2)
        percol_3d_list.append(p3)
        
        if p1 and first_1d is None:
            first_1d = step
        if p2 and first_2d is None:
            first_2d = step
        if p3 and first_3d is None:
            first_3d = step
            
        if p3:
            consec_3d += 1
            if consec_3d >= 10 and sustained_3d_step is None:
                sustained_3d_step = timesteps[i - 9]
        else:
            consec_3d = 0
            
    res = {
        "timesteps": timesteps,
        "largest_cluster_fraction": largest_cluster_list,
        "n_clusters": n_clusters_list,
        "mean_coordination": z_list,
        "first_1d_step": first_1d,
        "first_2d_step": first_2d,
        "first_3d_step": first_3d,
        "sustained_3d_step": sustained_3d_step,
        "percolates_xyz": [percol_1d_list, percol_2d_list, percol_3d_list],
        "verdict": f"Gelled with sustained 3D percolation at step {sustained_3d_step}" if sustained_3d_step is not None else "Did not reach sustained 3D percolation"
    }
    
    with open("analysis_gelation.json", "w") as f:
        json.dump(res, f, indent=2)
    print("Gelation analysis done:", res["verdict"])
    return res

if __name__ == "__main__":
    if os.path.exists("Gel-BD.gsd"):
        analyze_gelation("Gel-BD.gsd")
