import matplotlib.pyplot as plt
import numpy as np
import json
import os
import gsd.hoomd

os.makedirs("figures", exist_ok=True)

# Load JSON datasets
with open("outputs/structure.json", "r") as f:
    struct_data = json.load(f)

with open("outputs/msd.json", "r") as f:
    msd_data = json.load(f)

with open("outputs/thermo.json", "r") as f:
    thermo_data = json.load(f)

# Colors and styles
c_gel = '#1f77b4' # blue
c_eq = '#ff7f0e'  # orange

# -------------------------------------------------------------
# 1. fig_msd.png
# -------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7, 5.2))

if msd_data.get("gel"):
    ax.loglog(msd_data["gel"]["lag_times"], msd_data["gel"]["msd"], 'o-', color=c_gel, 
              linewidth=1.5, markersize=5, label='gel (solid)')

if msd_data.get("eq"):
    ax.loglog(msd_data["eq"]["lag_times"], msd_data["eq"]["msd"], 's--', color=c_eq, 
              linewidth=1.5, markersize=5, label='equilibrium run (dashed)')

# Add slope 1 guideline
if msd_data.get("eq") and len(msd_data["eq"]["lag_times"]) > 0:
    t_ref = np.array(msd_data["eq"]["lag_times"])
    msd0 = msd_data["eq"]["msd"][0]
    t0 = t_ref[0]
    ax.loglog(t_ref, msd0 * (t_ref / t0), 'k:', linewidth=1.5, label=r'slope $\sim 1$ (diffusive)')

ax.set_xlabel(r'Lag time $\Delta t$ ($\tau$)', fontsize=12)
ax.set_ylabel(r'MSD ($\sigma^2$)', fontsize=12)

sustained_start = struct_data["gel"]["sustained_3d_percolation_start_step"] if struct_data.get("gel") else None
verdict_str = "GELLED (Sustained 3D Percolation)" if sustained_start is not None else "NO SUSTAINED GELATION"

ax.set_title(f"Mean Squared Displacement\nVerdict: {verdict_str}", fontsize=12, fontweight='bold', pad=10)
ax.legend(loc='upper left', frameon=True, fontsize=10, framealpha=0.9)
ax.grid(True, which="both", ls="--", alpha=0.4)

plt.tight_layout()
plt.savefig("figures/fig_msd.png", dpi=150)
plt.close()
print("Generated fig_msd.png")


# -------------------------------------------------------------
# 2. fig_thermo.png
# -------------------------------------------------------------
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharex=True)

if thermo_data.get("gel"):
    steps_gel = thermo_data["gel"]["steps"]
    ax1.plot(steps_gel, thermo_data["gel"]["kinetic_temperature"], color=c_gel, alpha=0.85, label='gel (solid)')
    ax2.plot(steps_gel, thermo_data["gel"]["potential_energy"], color=c_gel, alpha=0.85, label='gel (solid)')

if thermo_data.get("eq"):
    steps_eq = thermo_data["eq"]["steps"]
    ax1.plot(steps_eq, thermo_data["eq"]["kinetic_temperature"], '--', color=c_eq, alpha=0.85, label='equilibrium run (dashed)')
    ax2.plot(steps_eq, thermo_data["eq"]["potential_energy"], '--', color=c_eq, alpha=0.85, label='equilibrium run (dashed)')

ax1.axhline(0.1, color='darksalmon', linestyle=':', linewidth=2, label=r'target $kT=0.1\, \epsilon$')
ax1.set_ylabel(r'Kinetic Temp ($kT/\epsilon$)', fontsize=11)
ax1.set_title('Thermodynamic Traces', fontsize=13, fontweight='bold', pad=10)
ax1.legend(loc='upper right', frameon=True, fontsize=9, framealpha=0.9)
ax1.grid(True, ls="--", alpha=0.4)

ax2.set_xlabel('Timestep', fontsize=11)
ax2.set_ylabel(r'Potential Energy ($\epsilon$)', fontsize=11)
ax2.legend(loc='lower right', frameon=True, fontsize=9, framealpha=0.9)
ax2.grid(True, ls="--", alpha=0.4)

plt.tight_layout()
plt.savefig("figures/fig_thermo.png", dpi=150)
plt.close()
print("Generated fig_thermo.png")


# -------------------------------------------------------------
# 3. fig_structure.png
# -------------------------------------------------------------
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharex=True)

if struct_data.get("gel"):
    g_frames = struct_data["gel"]["frames"]
    g_steps = [f["step"] for f in g_frames]
    g_frac = [f["largest_cluster_fraction"] for f in g_frames]
    g_z = [f["mean_coordination"] for f in g_frames]
    ax1.plot(g_steps, g_frac, color=c_gel, label='gel (solid)')
    ax2.plot(g_steps, g_z, color=c_gel, label='gel (solid)')

if struct_data.get("eq"):
    e_frames = struct_data["eq"]["frames"]
    e_steps = [f["step"] for f in e_frames]
    e_frac = [f["largest_cluster_fraction"] for f in e_frames]
    e_z = [f["mean_coordination"] for f in e_frames]
    ax1.plot(e_steps, e_frac, '--', color=c_eq, label='equilibrium run (dashed)')
    ax2.plot(e_steps, e_z, '--', color=c_eq, label='equilibrium run (dashed)')

ax1.set_ylabel('Largest Cluster Fraction $N_{max}/N$', fontsize=11)
ax1.set_title('Structural Evolution', fontsize=13, fontweight='bold', pad=10)
ax1.legend(loc='center right', frameon=True, fontsize=9, framealpha=0.9)
ax1.grid(True, ls="--", alpha=0.4)

ax2.set_xlabel('Timestep', fontsize=11)
ax2.set_ylabel(r'Mean Coordination $\langle z \rangle$', fontsize=11)
ax2.legend(loc='center right', frameon=True, fontsize=9, framealpha=0.9)
ax2.grid(True, ls="--", alpha=0.4)

plt.tight_layout()
plt.savefig("figures/fig_structure.png", dpi=150)
plt.close()
print("Generated fig_structure.png")


# -------------------------------------------------------------
# 4. fig_clusters.png
# -------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.5, 5.2))

if struct_data.get("gel") and struct_data["gel"]["final_cluster_distribution"]:
    gel_dist = struct_data["gel"]["final_cluster_distribution"]
    ax.hist(gel_dist, bins=30, alpha=0.7, color=c_gel, label='gel', log=True, edgecolor='black', linewidth=0.5)

if struct_data.get("eq") and struct_data["eq"]["final_cluster_distribution"]:
    eq_dist = struct_data["eq"]["final_cluster_distribution"]
    ax.hist(eq_dist, bins=15, alpha=0.7, color=c_eq, label='equilibrium run', log=True, edgecolor='black', linewidth=0.5)

ax.set_xlabel('Cluster Size $s$ (particles)', fontsize=12)
ax.set_ylabel('Count $n(s)$ (log scale)', fontsize=12)
ax.set_title('Cluster Size Distribution at Final Frame', fontsize=13, fontweight='bold', pad=10)
ax.legend(loc='upper center', frameon=True, fontsize=10, framealpha=0.9)
ax.grid(True, ls="--", alpha=0.4)

plt.tight_layout()
plt.savefig("figures/fig_clusters.png", dpi=150)
plt.close()
print("Generated fig_clusters.png")


# -------------------------------------------------------------
# 5. fig_percolation.png
# -------------------------------------------------------------
fig, ax = plt.subplots(figsize=(8.5, 5.5))

if struct_data.get("gel"):
    g_frames = struct_data["gel"]["frames"]
    g_steps = np.array([f["step"] for f in g_frames])
    g_frac = np.array([f["largest_cluster_fraction"] for f in g_frames])
    
    ax.plot(g_steps, g_frac, color=c_gel, linewidth=2, label='Largest Cluster Fraction')
    
    # Mark first 1D, 2D, 3D
    s1 = struct_data["gel"]["first_1d_step"]
    s2 = struct_data["gel"]["first_2d_step"]
    s3 = struct_data["gel"]["first_3d_step"]
    
    lbl_1d = f"First 1D: step {s1}" if s1 is not None else "First 1D: Never Reached"
    lbl_2d = f"First 2D: step {s2}" if s2 is not None else "First 2D: Never Reached"
    lbl_3d = f"First 3D: step {s3}" if s3 is not None else "First 3D: Never Reached"
    
    if s1 is not None:
        idx1 = np.where(g_steps == s1)[0][0]
        ax.plot(g_steps[idx1], g_frac[idx1], 'o', color='firebrick', markersize=8, zorder=5, label=lbl_1d)
        ax.annotate(f"1D (t={s1})", (g_steps[idx1], g_frac[idx1]),
                    textcoords="offset points", xytext=(-55, -25), ha='center',
                    arrowprops=dict(arrowstyle="->", color='firebrick', lw=1),
                    fontsize=8.5, bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="firebrick", lw=0.8))

    if s2 is not None:
        idx2 = np.where(g_steps == s2)[0][0]
        ax.plot(g_steps[idx2], g_frac[idx2], 's', color='forestgreen', markersize=8, zorder=5, label=lbl_2d)
        ax.annotate(f"2D (t={s2})", (g_steps[idx2], g_frac[idx2]),
                    textcoords="offset points", xytext=(0, 22), ha='center',
                    arrowprops=dict(arrowstyle="->", color='forestgreen', lw=1),
                    fontsize=8.5, bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="forestgreen", lw=0.8))

    if s3 is not None:
        idx3 = np.where(g_steps == s3)[0][0]
        ax.plot(g_steps[idx3], g_frac[idx3], '^', color='purple', markersize=10, zorder=5, label=lbl_3d)
        ax.annotate(f"3D (t={s3})", (g_steps[idx3], g_frac[idx3]),
                    textcoords="offset points", xytext=(-70, -25), ha='center',
                    arrowprops=dict(arrowstyle="->", color='purple', lw=1),
                    fontsize=8.5, bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="purple", lw=0.8))

    # Shade sustained 3D percolation window
    sustained_start = struct_data["gel"]["sustained_3d_percolation_start_step"]
    if sustained_start is not None:
        ax.axvspan(sustained_start, g_steps[-1], color='mediumseagreen', alpha=0.25, 
                   label=f'Sustained 3D Window (t ≥ {sustained_start})')

ax.set_xlabel('Gelation Timestep', fontsize=12)
ax.set_ylabel('Largest Cluster Fraction $N_{max}/N$', fontsize=12)
ax.set_title('Network Percolation Progress', fontsize=13, fontweight='bold', pad=15)
ax.legend(loc='lower right', frameon=True, fontsize=9.5, framealpha=0.9)
ax.grid(True, ls="--", alpha=0.4)

plt.tight_layout()
plt.savefig("figures/fig_percolation.png", dpi=150)
plt.close()
print("Generated fig_percolation.png")


# -------------------------------------------------------------
# 6. fig_render.png
# -------------------------------------------------------------
def render_four_views_clean(gsd_path, output_fig="figures/fig_render.png"):
    if not os.path.exists(gsd_path):
        print(f"{gsd_path} does not exist.")
        return

    traj = gsd.hoomd.open(gsd_path, 'r')
    frame = traj[-1]
    pos = frame.particles.position
    L = float(frame.configuration.box[0])
    N = len(pos)
    step = frame.configuration.step
    
    # Fast distance matrix using numpy broadcasting
    dr = pos[:, np.newaxis, :] - pos[np.newaxis, :, :]
    dr -= L * np.round(dr / L)
    dist2 = np.sum(dr**2, axis=-1)
    
    # Adjacency for r <= 2.1
    adj = dist2 <= (2.1**2)
    
    visited = np.zeros(N, dtype=bool)
    cluster_labels = np.zeros(N, dtype=int)
    c_id = 0
    for i in range(N):
        if not visited[i]:
            c_id += 1
            stack = [i]
            visited[i] = True
            while stack:
                curr = stack.pop()
                cluster_labels[curr] = c_id
                nbrs = np.where(adj[curr] & ~visited)[0]
                for nbr in nbrs:
                    visited[nbr] = True
                    stack.append(nbr)

    fig = plt.figure(figsize=(10, 9.5))
    
    views = [
        ("Front (XY View)", 0, -90),
        ("Right (YZ View)", 0, 0),
        ("Top (XZ View)", 90, -90),
        ("Perspective 3D View", 30, -45)
    ]
    
    cmap = plt.cm.tab20
    colors = cmap(cluster_labels % 20)

    for idx, (title, elev, azim) in enumerate(views, 1):
        ax = fig.add_subplot(2, 2, idx, projection='3d')
        ax.scatter(pos[:, 0], pos[:, 1], pos[:, 2], c=colors, s=40, alpha=0.8, edgecolors='k', linewidth=0.3)
        ax.set_title(title, fontsize=12, fontweight='bold', pad=12)
        ax.set_xlim([-0.5 * L, 0.5 * L])
        ax.set_ylim([-0.5 * L, 0.5 * L])
        ax.set_zlim([-0.5 * L, 0.5 * L])
        ax.view_init(elev=elev, azim=azim)
        
        # Display clean axis bounds without overlapping ticks
        ax.set_xticks([-10, 0, 10])
        ax.set_yticks([-10, 0, 10])
        ax.set_zticks([-10, 0, 10])
        
        ax.set_xlabel('X ($\sigma$)', labelpad=4, fontsize=9)
        ax.set_ylabel('Y ($\sigma$)', labelpad=4, fontsize=9)
        ax.set_zlabel('Z ($\sigma$)', labelpad=4, fontsize=9)

    fig.suptitle(f"Final Gel Configuration (Step {step}, N={N})", fontsize=14, fontweight='bold', y=0.98)
    plt.subplots_adjust(wspace=0.25, hspace=0.25, top=0.92, bottom=0.08, left=0.08, right=0.92)
    plt.savefig(output_fig, dpi=150)
    plt.close()
    print(f"Generated {output_fig}")

render_four_views_clean("outputs/gel.gsd")
