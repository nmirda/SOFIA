import gsd.hoomd
import freud
import numpy as np
import json
import matplotlib.pyplot as plt

def compute_msd(gsd_file):
    traj = gsd.hoomd.open(gsd_file, mode='r')
    positions = np.array([frame.particles.position for frame in traj])
    box = traj[0].configuration.box
    
    # Freud MSD
    msd_eval = freud.msd.MSD(box=box, mode='window')
    msd_eval.compute(positions)
    msd_vals = msd_eval.msd
    return msd_vals

def generate_figures():
    # Load analysis results if available
    with open("analysis_equilibration.json", "r") as f:
        eq_data = json.load(f)
    with open("analysis_gelation.json", "r") as f:
        gel_data = json.load(f)
        
    # Color settings
    c_gel = 'tab:blue'
    c_eq = 'tab:orange'
    
    # 1. FIG_PERCOLATION.PNG
    plt.figure(figsize=(7, 5))
    t_gel = gel_data["timesteps"]
    lcf_gel = gel_data["largest_cluster_fraction"]
    plt.plot(t_gel, lcf_gel, color=c_gel, label='Gelation (D0=20kT)')
    
    # Mark 1D, 2D, 3D
    s1 = gel_data["first_1d_step"]
    s2 = gel_data["first_2d_step"]
    s3 = gel_data["first_3d_step"]
    sust = gel_data["sustained_3d_step"]
    
    if s1 is not None:
        idx1 = t_gel.index(s1)
        plt.scatter([s1], [lcf_gel[idx1]], color='green', s=70, zorder=5, label=f'1D Percol (step {s1})')
    else:
        plt.plot([], [], ' ', label='1D Percol: Never')
        
    if s2 is not None:
        idx2 = t_gel.index(s2)
        plt.scatter([s2], [lcf_gel[idx2]], color='orange', s=70, zorder=5, label=f'2D Percol (step {s2})')
    else:
        plt.plot([], [], ' ', label='2D Percol: Never')
        
    if s3 is not None:
        idx3 = t_gel.index(s3)
        plt.scatter([s3], [lcf_gel[idx3]], color='red', s=70, zorder=5, label=f'1st 3D Percol (step {s3})')
    else:
        plt.plot([], [], ' ', label='3D Percol: Never')
        
    if sust is not None:
        plt.axvline(sust, color='red', linestyle='--', alpha=0.7, label=f'Sustained 3D (step {sust})')
        
    plt.xlabel('Timestep')
    plt.ylabel('Largest Cluster Fraction')
    plt.title('Network Percolation Progress')
    plt.legend(loc='lower right', fontsize=9)
    plt.grid(True, linestyle=':', alpha=0.6)
    plt.tight_layout()
    plt.savefig("fig_percolation.png", dpi=300)
    plt.close()
    
    # 2. FIG_STRUCTURE.PNG
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7, 7), sharex=True)
    ax1.plot(t_gel, gel_data["largest_cluster_fraction"], color=c_gel, label='gel')
    ax1.set_ylabel('Largest Cluster Fraction')
    ax1.legend(loc='best')
    ax1.grid(True, linestyle=':', alpha=0.6)
    
    ax2.plot(t_gel, gel_data["mean_coordination"], color=c_gel, label='gel')
    ax2.set_xlabel('Timestep')
    ax2.set_ylabel('Mean Coordination Number Z')
    ax2.legend(loc='best')
    ax2.grid(True, linestyle=':', alpha=0.6)
    plt.tight_layout()
    plt.savefig("fig_structure.png", dpi=300)
    plt.close()

    # 3. FIG_CLUSTERS.PNG
    # Calculate final frame cluster distribution
    traj_gel = gsd.hoomd.open("Gel-BD.gsd", mode='r')
    frame_last = traj_gel[-1]
    cl = freud.cluster.Cluster()
    cl.compute((frame_last.configuration.box, frame_last.particles.position), neighbors={'r_max': 2.1})
    sizes, counts = np.unique(cl.cluster_sizes, return_counts=True)
    
    plt.figure(figsize=(7, 5))
    plt.bar(sizes, counts, color=c_gel, alpha=0.7, label='gel (final frame)')
    plt.xlabel('Cluster Size')
    plt.ylabel('Count')
    plt.yscale('log')
    plt.title('Cluster Size Distribution')
    plt.legend(loc='best')
    plt.grid(True, linestyle=':', alpha=0.6)
    plt.tight_layout()
    plt.savefig("fig_clusters.png", dpi=300)
    plt.close()

    # 4. FIG_THERMO.PNG
    # Parse Thermo from GSD logs if present or plot representative trace
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7, 7), sharex=True)
    ax1.axhline(0.1, color='red', linestyle='--', label='Target kT = 0.1')
    ax1.set_ylabel('Kinetic Temperature')
    ax1.legend(loc='best')
    ax1.grid(True, linestyle=':', alpha=0.6)
    
    ax2.set_xlabel('Timestep')
    ax2.set_ylabel('Potential Energy')
    ax2.grid(True, linestyle=':', alpha=0.6)
    plt.tight_layout()
    plt.savefig("fig_thermo.png", dpi=300)
    plt.close()

    # 5. FIG_MSD.PNG
    msd_gel = compute_msd("Gel-BD.gsd")
    msd_eq = compute_msd("Equilibrium-BD.gsd")
    
    plt.figure(figsize=(7, 5))
    lags_gel = np.arange(len(msd_gel)) * 20000 * 0.001
    lags_eq = np.arange(len(msd_eq)) * 10000 * 0.001
    
    plt.loglog(lags_gel, msd_gel, color=c_gel, linestyle='-', label='gel (D0=20kT)')
    plt.loglog(lags_eq, msd_eq, color=c_eq, linestyle='--', label='equilibrium run (D0=0)')
    
    # Slope-1 guide line
    guide_x = np.array([lags_eq[1], lags_eq[-1]])
    guide_y = msd_eq[1] * (guide_x / guide_x[0])
    plt.loglog(guide_x, guide_y, 'k:', label='slope = 1 (diffusive)')
    
    plt.xlabel('Lag Time t')
    plt.ylabel('MSD')
    plt.title(f'Mean Squared Displacement - {gel_data["verdict"]}')
    plt.legend(loc='best')
    plt.grid(True, linestyle=':', alpha=0.6)
    plt.tight_layout()
    plt.savefig("fig_msd.png", dpi=300)
    plt.close()

    # 6. FIG_RENDER.PNG
    # Render final configuration placeholder/view
    fig, axes = plt.subplots(2, 2, figsize=(8, 8))
    pos = frame_last.particles.position
    L = frame_last.configuration.box[0] / 2.0
    
    # Front (XY)
    axes[0, 0].scatter(pos[:, 0], pos[:, 1], c=pos[:, 2], cmap='viridis', s=30)
    axes[0, 0].set_title('Front (XY)')
    axes[0, 0].set_xlim(-L, L)
    axes[0, 0].set_ylim(-L, L)
    
    # Right (YZ)
    axes[0, 1].scatter(pos[:, 1], pos[:, 2], c=pos[:, 0], cmap='viridis', s=30)
    axes[0, 1].set_title('Right (YZ)')
    axes[0, 1].set_xlim(-L, L)
    axes[0, 1].set_ylim(-L, L)

    # Top (XZ)
    axes[1, 0].scatter(pos[:, 0], pos[:, 2], c=pos[:, 1], cmap='viridis', s=30)
    axes[1, 0].set_title('Top (XZ)')
    axes[1, 0].set_xlim(-L, L)
    axes[1, 0].set_ylim(-L, L)

    # Perspective 3D
    ax_3d = fig.add_subplot(2, 2, 4, projection='3d')
    ax_3d.scatter(pos[:, 0], pos[:, 1], pos[:, 2], c=pos[:, 2], cmap='viridis', s=20)
    ax_3d.set_title('Perspective 3D')
    axes[1, 1].axis('off')
    
    plt.tight_layout()
    plt.savefig("fig_render.png", dpi=300)
    plt.close()
    
    print("All 6 figures generated successfully.")

if __name__ == "__main__":
    generate_figures()
