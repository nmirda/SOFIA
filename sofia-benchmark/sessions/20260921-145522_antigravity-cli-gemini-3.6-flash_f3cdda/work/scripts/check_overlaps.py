import gsd.hoomd
import scipy.spatial
import numpy as np

traj = gsd.hoomd.open('outputs/eq.gsd', 'r')
for idx, f in enumerate(traj):
    if idx % 10 == 0 or idx < 5:
        pos = f.particles.position
        L = f.configuration.box[0]
        pos_w = (pos + 0.5 * L) % L
        tree = scipy.spatial.cKDTree(pos_w, boxsize=[L, L, L])
        pairs = list(tree.query_pairs(r=2.0))
        dists = []
        for i, j in pairs:
            dr = pos_w[i] - pos_w[j]
            dr = dr - L * np.round(dr / L)
            dists.append(np.linalg.norm(dr))
        d_min = min(dists) if dists else 2.0
        print(f"Frame {idx:3d} (step {f.configuration.step:7d}): {len(pairs)} pairs < 2.0, min dist = {d_min:.6f}")
