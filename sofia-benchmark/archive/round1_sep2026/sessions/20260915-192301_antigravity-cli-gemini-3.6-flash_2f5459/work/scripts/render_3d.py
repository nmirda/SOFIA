import gsd.hoomd
import numpy as np
import matplotlib.pyplot as plt
import os

print("Rendering snapshots with matplotlib 3D scatter...")

def render_snapshot(gsd_path, out_fig):
    f = gsd.hoomd.open(gsd_path, 'r')
    snap = f[-1]
    pos = snap.particles.position
    L = snap.configuration.box[0]
    
    fig = plt.figure(figsize=(7, 7), dpi=300)
    ax = fig.add_subplot(111, projection='3d')
    
    # Color particles by height (z) or coordinate
    colors = pos[:, 2]
    
    scatter = ax.scatter(
        pos[:, 0], pos[:, 1], pos[:, 2],
        c=colors, cmap='plasma', s=60, alpha=0.85, edgecolors='black', linewidths=0.3
    )
    
    ax.set_xlim(-0.5 * L, 0.5 * L)
    ax.set_ylim(-0.5 * L, 0.5 * L)
    ax.set_zlim(-0.5 * L, 0.5 * L)
    
    ax.set_title(f'3D Configuration: {os.path.basename(gsd_path)}\n($N=500, \\phi=0.10$)', fontsize=12, fontweight='bold')
    ax.set_axis_off()
    
    plt.tight_layout()
    fig.savefig(out_fig, bbox_inches='tight')
    plt.close(fig)

render_snapshot('Gelation-BD.gsd', 'figures/fig_render.png')
print("fig_render.png saved successfully.")
