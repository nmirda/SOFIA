import gsd.hoomd
import numpy as np
import json
import math
import scipy.spatial

gsd_path = "outputs/eq.gsd"
traj = gsd.hoomd.open(gsd_path, 'r')

N_frames = len(traj)
R = 1.0
bond_cutoff = 2.1  # 2R + 0.1
overlap_cutoff = 2.0 * R - 0.02  # 1.98 (2R minus small tolerance)

overlap_counts = []
steps = []
z_measured_list = []
largest_cluster_frac_list = []

for frame_idx, frame in enumerate(traj):
    step = frame.configuration.step
    steps.append(int(step))
    pos = frame.particles.position
    L = frame.configuration.box[0]
    
    pos_wrapped = (pos + 0.5 * L) % L
    tree = scipy.spatial.cKDTree(pos_wrapped, boxsize=[L, L, L])
    
    # Overlaps
    pairs_overlap = tree.query_pairs(r=overlap_cutoff)
    n_overlap = len(pairs_overlap)
    overlap_counts.append(int(n_overlap))
    
    # Coordination and clusters using bond cutoff
    pairs_bond = tree.query_pairs(r=bond_cutoff)
    adj = {i: [] for i in range(len(pos))}
    for i, j in pairs_bond:
        adj[i].append(j)
        adj[j].append(i)
        
    coordinations = [len(adj[i]) for i in range(len(pos))]
    mean_z = float(np.mean(coordinations))
    z_measured_list.append(mean_z)
    
    # Connected components
    visited = set()
    cluster_sizes = []
    for node in range(len(pos)):
        if node not in visited:
            size = 0
            stack = [node]
            visited.add(node)
            while stack:
                curr = stack.pop()
                size += 1
                for nbr in adj[curr]:
                    if nbr not in visited:
                        visited.add(nbr)
                        stack.append(nbr)
            cluster_sizes.append(size)
    largest_cluster_frac = float(max(cluster_sizes) / len(pos))
    largest_cluster_frac_list.append(largest_cluster_frac)

# Determine steps_to_zero_overlaps: 10 consecutive frames with 0 overlaps
zero_overlap_window_start = None
consecutive = 0
for idx, count in enumerate(overlap_counts):
    if count == 0:
        consecutive += 1
        if consecutive == 10 and zero_overlap_window_start is None:
            zero_overlap_window_start = steps[idx - 9]
    else:
        consecutive = 0

L_box = float(traj[0].configuration.box[0])
N_particles = len(traj[0].particles.position)
rho_density = N_particles / (L_box ** 3)
Z_random = float(rho_density * (4.0 / 3.0) * math.pi * (bond_cutoff ** 3))

# Equilibrated range: from zero_overlap_window_start to end
if zero_overlap_window_start is not None:
    start_idx = steps.index(zero_overlap_window_start)
    eq_z = float(np.mean(z_measured_list[start_idx:]))
    eq_cluster_frac = float(np.mean(largest_cluster_frac_list[start_idx:]))
    verdict = "EQUILIBRATED"
else:
    eq_z = float(np.mean(z_measured_list[-10:]))
    eq_cluster_frac = float(np.mean(largest_cluster_frac_list[-10:]))
    verdict = "NOT_EQUILIBRATED"

results = {
    "overlap_history": [
        {"step": steps[i], "overlaps": overlap_counts[i]} for i in range(len(steps))
    ],
    "steps_to_zero_overlaps": zero_overlap_window_start,
    "equilibrated_at_step": zero_overlap_window_start,
    "Z_measured": eq_z,
    "Z_random_expectation": Z_random,
    "largest_cluster_fraction": eq_cluster_frac,
    "verdict": verdict
}

print(f"Equilibration Analysis:")
print(f"  First 10 frames overlap counts: {overlap_counts[:10]}")
print(f"  Zero overlap sustained window start step: {zero_overlap_window_start}")
print(f"  Z_measured: {eq_z:.4f} vs Z_random: {Z_random:.4f}")
print(f"  Largest cluster fraction: {eq_cluster_frac:.4f}")
print(f"  Verdict: {verdict}")

with open("outputs/equilibration.json", "w") as f:
    json.dump(results, f, indent=2)
