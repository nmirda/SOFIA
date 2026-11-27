import gsd.hoomd
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import os
import scipy.spatial

def render_four_views(gsd_path, output_fig="figures/fig_render.png"):
    if not os.path.exists(gsd_path):
        print(f"{gsd_path} does not exist.")
        return

    traj = gsd.hoomd.open(gsd_path, 'r')
    frame = traj[-1]
    pos = frame.particles.position
    L = float(frame.configuration.box[0])
    N = len(pos)
    
    # Color particles by cluster
    pos_w = (pos + 0.5 * L) % L
    tree = scipy.spatial.cKDTree(pos_w, boxsize=[L, L, L])
    pairs_bond = tree.query_pairs(r=2.1)
    adj = {i: [] for i in range(N)}
    for i, j in pairs_bond:
        adj[i].append(j)
        adj[j].append(i)
        
    visited = set()
    cluster_labels = np.zeros(N, dtype=int)
    c_id = 0
    for i in range(N):
        if i not in visited:
            c_id += 1
            stack = [i]
            visited.add(i)
            while stack:
                curr = stack.pop()
                cluster_labels[curr] = c_id
                for nbr in adj[curr]:
                    if nbr not in visited:
                        visited.add(nbr)
                        stack.append(nbr)

    fig, axes = plt.subplots(2, 2, figsize=(10, 10), subplot_kw={'projection': '3d'})
    
    views = [
        ("Front (XY)", 0, -90),
        ("Right (YZ)", 0, 0),
        ("Top (XZ)", 90, -90),
        ("Perspective 3D", 30, -45)
    ]
    
    cmap = plt.cm.tab20
    colors = cmap(cluster_labels % 20)

    for ax, (title, elev, azim) in zip(axes.flat, views):
        ax.scatter(pos[:, 0], pos[:, 1], pos[:, 2], c=colors, s=80, alpha=0.8, edgecolors='k', linewidth=0.5)
        ax.set_title(title, fontsize=12, fontweight='bold')
        ax.set_xlim([-0.5 * L, 0.5 * L])
        ax.set_ylim([-0.5 * L, 0.5 * L])
        ax.set_zlim([-0.5 * L, 0.5 * L])
        ax.view_init(elev=elev, azim=azim)
        ax.set_xlabel('X')
        ax.set_ylabel('Y')
        ax.set_zlabel('Z')

    os.makedirs("figures", exist_ok=True)
    plt.suptitle(f"Final Configuration (Step {frame.configuration.step})", fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(output_fig, dpi=150)
    plt.close()
    print(f"Saved {output_fig}")

if __name__ == "__main__":
    render_four_views("outputs/gel.gsd")
