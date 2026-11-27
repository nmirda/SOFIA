import gsd.hoomd
import freud
import numpy as np
import json
import math
import os
import matplotlib.pyplot as plt

def analyze_equilibration(gsd_file, R=1.0, phi=0.10):
    traj = gsd.hoomd.open(gsd_file, mode='r')
    n_frames = len(traj)
    print(f"Equilibration trajectory frames: {n_frames}")
    
    overlaps_list = []
    z_list = []
    largest_cluster_list = []
    timesteps = []
    
    cutoff_bond = 2.1 # 2R + 0.1 gap
    
    for i, frame in enumerate(traj):
        step = frame.configuration.step
        timesteps.append(step)
        box = frame.configuration.box
        pos = frame.particles.position
        N = len(pos)
        
        # Freud neighbor list for distance checks
        aq = freud.locality.AABBQuery(box, pos)
        nl = aq.query(pos, dict(r_max=cutoff_bond, exclude_sames=True)).toNeighborList()
        
        # Overlaps (< 2R - tol)
        nl_overlap = aq.query(pos, dict(r_max=1.99*R, exclude_sames=True)).toNeighborList()
        n_overlaps = len(nl_overlap) // 2
        overlaps_list.append(n_overlaps)
        
        # Coordination number Z
        z_mean = len(nl) / N
        z_list.append(z_mean)
        
        # Clustering
        cl = freud.cluster.Cluster()
        cl.compute((box, pos), neighbors={'r_max': cutoff_bond})
        cluster_sizes = cl.cluster_sizes
        largest_frac = np.max(cluster_sizes) / N if len(cluster_sizes) > 0 else 0
        largest_cluster_list.append(largest_frac)
        
    # Check stopping criterion: 10 consecutive frames with 0 overlaps
    equil_step = None
    zero_count = 0
    for idx, nov in enumerate(overlaps_list):
        if nov == 0:
            zero_count += 1
            if zero_count >= 10 and equil_step is None:
                equil_step = timesteps[idx - 9]
        else:
            zero_count = 0
            
    L = box[0]
    z_random = (N / (L**3)) * (4.0/3.0) * math.pi * (cutoff_bond**3)
    
    res = {
        "equilibrated_at_step": equil_step,
        "steps_to_zero_overlaps": equil_step if equil_step is not None else -1,
        "Z_measured": float(z_list[-1]) if z_list else 0.0,
        "Z_random_expectation": float(z_random),
        "largest_cluster_fraction": float(largest_cluster_list[-1]) if largest_cluster_list else 0.0,
        "overlap_history": overlaps_list,
        "verdict": "Equilibrated successfully" if equil_step is not None else "Failed to equilibrate"
    }
    
    with open("analysis_equilibration.json", "w") as f:
        json.dump(res, f, indent=2)
    print("Equilibration analysis done:", res["verdict"])
    return res

if __name__ == "__main__":
    analyze_equilibration("Equilibrium-BD.gsd")
