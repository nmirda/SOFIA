import matplotlib.pyplot as plt
import numpy as np
import json
import os
import gsd.hoomd
import scipy.spatial

os.makedirs("figures", exist_ok=True)

# Load JSON datasets
with open("outputs/structure.json", "r") as f:
    struct_data = json.load(f)

with open("outputs/msd.json", "r") as f:
    msd_data = json.load(f)

with open("outputs/thermo.json", "r") as f:
    thermo_data = json.load(f)

# Colors and styles: Gel = blue, Equilibrium = orange
c_gel = 'tab:blue'
c_eq = 'tab:orange'

# Set consistent matplotlib styling for publication quality
plt.rcParams['font.sans-serif'] = 'DejaVu Sans'
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.8

# ---------------------------------------------------------
# 1. fig_msd.png
# ---------------------------------------------------------
fig, ax = plt.subplots(figsize=(7, 5))
if msd_data.get("gel"):
    ax.loglog(msd_data["gel"]["lag_times"], msd_data["gel"]["msd"], 'o-', color=c_gel, label='gel (solid)', linewidth=1.5, markersize=5)
if msd_data.get("eq"):
    ax.loglog(msd_data["eq"]["lag_times"], msd_data["eq"]["msd"], 's--', color=c_eq, label='equilibrium run (dashed)', linewidth=1.5, markersize=5)

# Add slope 1 guideline
if msd_data.get("eq") and len(msd_data["eq"]["lag_times"]) > 0:
    t_ref = np.array(msd_data["eq"]["lag_times"])
    msd0 = msd_data["eq"]["msd"][0]
    t0 = t_ref[0]
    ax.loglog(t_ref, msd0 * (t_ref / t0), 'k:', label=r'$\sim t$ (diffusive slope = 1)', linewidth=1.5)

ax.set_xlabel(r'Lag time $\Delta t$ ($\tau$)', fontsize=12)
ax.set_ylabel(r'MSD ($\sigma^2$)', fontsize=12)
sustained_start = struct_data["gel"]["sustained_3d_percolation_start_step"] if struct_data.get("gel") else None
verdict_str = "GELLED (Sustained 3D Percolation)" if sustained_start is not None else "NO SUSTAINED GELATION"
ax.set_title(f"Mean Squared Displacement\nVerdict: {verdict_str}", fontsize=12, fontweight='bold', pad=10)
ax.legend(loc='lower right', frameon=True, facecolor='white', framealpha=0.9, fontsize=10)
ax.grid(True, which="both", ls="--", alpha=0.4)
plt.tight_layout()
plt.savefig("figures/fig_msd.png", dpi=200)
plt.close()
print("Saved figures/fig_msd.png")


# ---------------------------------------------------------
# 2. fig_thermo.png
# ---------------------------------------------------------
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharex=True)

if thermo_data.get("gel"):
    steps_gel = thermo_data["gel"]["steps"]
    ax1.plot(steps_gel, thermo_data["gel"]["kinetic_temperature"], color=c_gel, label='gel (solid)', linewidth=1.0)
    ax2.plot(steps_gel, thermo_data["gel"]["potential_energy"], color=c_gel, label='gel (solid)', linewidth=1.0)

if thermo_data.get("eq"):
    steps_eq = thermo_data["eq"]["steps"]
    ax1.plot(steps_eq, thermo_data["eq"]["kinetic_temperature"], '--', color=c_eq, label='equilibrium run (dashed)', linewidth=1.0)
    ax2.plot(steps_eq, thermo_data["eq"]["potential_energy"], '--', color=c_eq, label='equilibrium run (dashed)', linewidth=1.0)

ax1.axhline(0.1, color='tab:red', linestyle=':', label=r'target $kT = 0.1 \epsilon$', linewidth=1.5)
ax1.set_ylabel(r'Kinetic Temp. ($kT / \epsilon$)', fontsize=11)
ax1.set_title('Thermodynamic Traces', fontsize=13, fontweight='bold')
ax1.legend(loc='center right', frameon=True, facecolor='white', framealpha=0.9, fontsize=9)
ax1.grid(True, ls="--", alpha=0.4)

ax2.set_xlabel('Timestep', fontsize=11)
ax2.set_ylabel(r'Potential Energy ($\epsilon$)', fontsize=11)
ax2.legend(loc='center right', frameon=True, facecolor='white', framealpha=0.9, fontsize=9)
ax2.grid(True, ls="--", alpha=0.4)

plt.tight_layout()
plt.savefig("figures/fig_thermo.png", dpi=200)
plt.close()
print("Saved figures/fig_thermo.png")


# ---------------------------------------------------------
# 3. fig_structure.png
# ---------------------------------------------------------
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharex=True)

if struct_data.get("gel"):
    g_frames = struct_data["gel"]["frames"]
    g_steps = [f["step"] for f in g_frames]
    g_frac = [f["largest_cluster_fraction"] for f in g_frames]
    g_z = [f["mean_coordination"] for f in g_frames]
    ax1.plot(g_steps, g_frac, color=c_gel, label='gel (solid)', linewidth=1.5)
    ax2.plot(g_steps, g_z, color=c_gel, label='gel (solid)', linewidth=1.5)

if struct_data.get("eq"):
    e_frames = struct_data["eq"]["frames"]
    e_steps = [f["step"] for f in e_frames]
    e_frac = [f["largest_cluster_fraction"] for f in e_frames]
    e_z = [f["mean_coordination"] for f in e_frames]
    ax1.plot(e_steps, e_frac, '--', color=c_eq, label='equilibrium run (dashed)', linewidth=1.5)
    ax2.plot(e_steps, e_z, '--', color=c_eq, label='equilibrium run (dashed)', linewidth=1.5)

ax1.set_ylabel('Largest Cluster Fraction', fontsize=11)
ax1.set_title('Structural Evolution', fontsize=13, fontweight='bold')
ax1.legend(loc='center right', frameon=True, facecolor='white', framealpha=0.9, fontsize=9)
ax1.grid(True, ls="--", alpha=0.4)

ax2.set_xlabel('Timestep', fontsize=11)
ax2.set_ylabel('Mean Coordination Number Z', fontsize=11)
ax2.legend(loc='center right', frameon=True, facecolor='white', framealpha=0.9, fontsize=9)
ax2.grid(True, ls="--", alpha=0.4)

plt.tight_layout()
plt.savefig("figures/fig_structure.png", dpi=200)
plt.close()
print("Saved figures/fig_structure.png")


# ---------------------------------------------------------
# 4. fig_clusters.png
# ---------------------------------------------------------
fig, ax = plt.subplots(figsize=(7, 5))
if struct_data.get("gel") and struct_data["gel"]["final_cluster_distribution"]:
    ax.hist(struct_data["gel"]["final_cluster_distribution"], bins=30, alpha=0.7, color=c_gel, label='gel (solid)', log=True, edgecolor='black', linewidth=0.5)

if struct_data.get("eq") and struct_data["eq"]["final_cluster_distribution"]:
    ax.hist(struct_data["eq"]["final_cluster_distribution"], bins=30, alpha=0.7, color=c_eq, label='equilibrium run (dashed)', log=True, edgecolor='black', linewidth=0.5)

ax.set_xlabel('Cluster Size $s$ (particles)', fontsize=12)
ax.set_ylabel('Count $N(s)$ (log scale)', fontsize=12)
ax.set_title('Cluster Size Distribution (Final Frame)', fontsize=13, fontweight='bold')
ax.legend(loc='upper right', frameon=True, facecolor='white', framealpha=0.9, fontsize=10)
ax.grid(True, ls="--", alpha=0.4)
plt.tight_layout()
plt.savefig("figures/fig_clusters.png", dpi=200)
plt.close()
print("Saved figures/fig_clusters.png")


# ---------------------------------------------------------
# 5. fig_percolation.png
# ---------------------------------------------------------
fig, ax = plt.subplots(figsize=(8.5, 5))
if struct_data.get("gel"):
    g_frames = struct_data["gel"]["frames"]
    g_steps = np.array([f["step"] for f in g_frames])
    g_frac = np.array([f["largest_cluster_fraction"] for f in g_frames])
    
    ax.plot(g_steps, g_frac, color=c_gel, linewidth=1.8, label='Largest Cluster Fraction')
    
    s1 = struct_data["gel"]["first_1d_step"]
    s2 = struct_data["gel"]["first_2d_step"]
    s3 = struct_data["gel"]["first_3d_step"]
    
    lbl_1d = f"First 1D percolation: step {s1}" if s1 is not None else "First 1D percolation: Never Reached"
    lbl_2d = f"First 2D percolation: step {s2}" if s2 is not None else "First 2D percolation: Never Reached"
    lbl_3d = f"First 3D percolation: step {s3}" if s3 is not None else "First 3D percolation: Never Reached"
    
    if s1 is not None:
        idx1 = np.where(g_steps == s1)[0][0]
        ax.plot(g_steps[idx1], g_frac[idx1], 'o', color='crimson', markersize=8, markeredgecolor='k', label=lbl_1d)
        ax.annotate(f'1D\n({s1})', (g_steps[idx1], g_frac[idx1]), xytext=(g_steps[idx1]+1e6, g_frac[idx1]-0.15),
                    arrowprops=dict(arrowstyle="->", color='crimson', lw=1), fontsize=8, color='crimson', fontweight='bold',
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="crimson", lw=0.8, alpha=0.9))
    else:
        ax.plot([], [], 'o', color='crimson', label=lbl_1d)
        
    if s2 is not None:
        idx2 = np.where(g_steps == s2)[0][0]
        ax.plot(g_steps[idx2], g_frac[idx2], 'o', color='darkgreen', markersize=8, markeredgecolor='k', label=lbl_2d)
        ax.annotate(f'2D ({s2})', (g_steps[idx2], g_frac[idx2]), xytext=(g_steps[idx2]-4e6, g_frac[idx2]-0.25),
                    arrowprops=dict(arrowstyle="->", color='darkgreen', lw=1), fontsize=8, color='darkgreen', fontweight='bold',
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="darkgreen", lw=0.8, alpha=0.9))
    else:
        ax.plot([], [], 'o', color='darkgreen', label=lbl_2d)
        
    if s3 is not None:
        idx3 = np.where(g_steps == s3)[0][0]
        ax.plot(g_steps[idx3], g_frac[idx3], 'o', color='purple', markersize=9, markeredgecolor='k', label=lbl_3d)
        ax.annotate(f'3D ({s3})', (g_steps[idx3], g_frac[idx3]), xytext=(g_steps[idx3]-5e6, g_frac[idx3]-0.4),
                    arrowprops=dict(arrowstyle="->", color='purple', lw=1), fontsize=8, color='purple', fontweight='bold',
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="purple", lw=0.8, alpha=0.9))
    else:
        ax.plot([], [], 'o', color='purple', label=lbl_3d)
        
    sustained_start = struct_data["gel"]["sustained_3d_percolation_start_step"]
    if sustained_start is not None:
        ax.axvspan(sustained_start, g_steps[-1], color='lightgreen', alpha=0.25, label=f'Sustained 3D Window (Start: {sustained_start})')

ax.set_xlabel('Gelation Timestep', fontsize=12)
ax.set_ylabel('Largest Cluster Fraction', fontsize=12)
ax.set_title('Network Percolation Progress', fontsize=13, fontweight='bold')
ax.legend(loc='lower right', frameon=True, facecolor='white', framealpha=0.9, fontsize=9)
ax.grid(True, ls="--", alpha=0.4)
ax.set_ylim(-0.05, 1.08)
plt.tight_layout()
plt.savefig("figures/fig_percolation.png", dpi=200)
plt.close()
print("Saved figures/fig_percolation.png")


# ---------------------------------------------------------
# 6. fig_render.png (2D projection rendering for clean publication figures)
# ---------------------------------------------------------
def render_clean_projections(gsd_path, output_fig="figures/fig_render.png"):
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

    fig = plt.figure(figsize=(10, 10))
    cmap = plt.cm.tab20
    colors = cmap(cluster_labels % 20)

    # 1. Front View (XY) - 2D Projection
    ax1 = fig.add_subplot(2, 2, 1)
    ax1.scatter(pos[:, 0], pos[:, 1], c=colors, s=40, alpha=0.85, edgecolors='k', linewidth=0.3)
    ax1.set_title('Front (XY View)', fontsize=12, fontweight='bold')
    ax1.set_xlabel(r'X ($\sigma$)', fontsize=10)
    ax1.set_ylabel(r'Y ($\sigma$)', fontsize=10)
    ax1.set_xlim([-0.5 * L, 0.5 * L])
    ax1.set_ylim([-0.5 * L, 0.5 * L])
    ax1.set_aspect('equal')
    ax1.grid(True, ls='--', alpha=0.3)

    # 2. Right View (YZ) - 2D Projection
    ax2 = fig.add_subplot(2, 2, 2)
    ax2.scatter(pos[:, 1], pos[:, 2], c=colors, s=40, alpha=0.85, edgecolors='k', linewidth=0.3)
    ax2.set_title('Right (YZ View)', fontsize=12, fontweight='bold')
    ax2.set_xlabel(r'Y ($\sigma$)', fontsize=10)
    ax2.set_ylabel(r'Z ($\sigma$)', fontsize=10)
    ax2.set_xlim([-0.5 * L, 0.5 * L])
    ax2.set_ylim([-0.5 * L, 0.5 * L])
    ax2.set_aspect('equal')
    ax2.grid(True, ls='--', alpha=0.3)

    # 3. Top View (XZ) - 2D Projection
    ax3 = fig.add_subplot(2, 2, 3)
    ax3.scatter(pos[:, 0], pos[:, 2], c=colors, s=40, alpha=0.85, edgecolors='k', linewidth=0.3)
    ax3.set_title('Top (XZ View)', fontsize=12, fontweight='bold')
    ax3.set_xlabel(r'X ($\sigma$)', fontsize=10)
    ax3.set_ylabel(r'Z ($\sigma$)', fontsize=10)
    ax3.set_xlim([-0.5 * L, 0.5 * L])
    ax3.set_ylim([-0.5 * L, 0.5 * L])
    ax3.set_aspect('equal')
    ax3.grid(True, ls='--', alpha=0.3)

    # 4. Perspective 3D View
    ax4 = fig.add_subplot(2, 2, 4, projection='3d')
    ax4.scatter(pos[:, 0], pos[:, 1], pos[:, 2], c=colors, s=35, alpha=0.8, edgecolors='k', linewidth=0.3)
    ax4.set_title('Perspective 3D View', fontsize=12, fontweight='bold')
    ax4.set_xlabel(r'X ($\sigma$)', fontsize=9, labelpad=2)
    ax4.set_ylabel(r'Y ($\sigma$)', fontsize=9, labelpad=2)
    ax4.set_zlabel(r'Z ($\sigma$)', fontsize=9, labelpad=2)
    ax4.set_xlim([-0.5 * L, 0.5 * L])
    ax4.set_ylim([-0.5 * L, 0.5 * L])
    ax4.set_zlim([-0.5 * L, 0.5 * L])
    ax4.view_init(elev=30, azim=-45)

    plt.suptitle(f"Final Configuration (Frame: {len(traj)-1}, Step: {frame.configuration.step})", fontsize=14, fontweight='bold', y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(output_fig, dpi=200)
    plt.close()
    print(f"Saved {output_fig}")

render_clean_projections("outputs/gel.gsd")
