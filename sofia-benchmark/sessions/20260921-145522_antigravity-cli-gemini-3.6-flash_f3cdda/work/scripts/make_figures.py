import matplotlib.pyplot as plt
import numpy as np
import json
import os
from render_ovito import render_four_views

os.makedirs("figures", exist_ok=True)

# Load JSON datasets
with open("outputs/structure.json", "r") as f:
    struct_data = json.load(f)

with open("outputs/msd.json", "r") as f:
    msd_data = json.load(f)

with open("outputs/thermo.json", "r") as f:
    thermo_data = json.load(f)

# Colors and styles
c_gel = 'tab:blue'
c_eq = 'tab:orange'

# 1. fig_msd.png
fig, ax = plt.subplots(figsize=(7, 5))
if msd_data.get("gel"):
    ax.loglog(msd_data["gel"]["lag_times"], msd_data["gel"]["msd"], 'o-', color=c_gel, label='gel')
if msd_data.get("eq"):
    ax.loglog(msd_data["eq"]["lag_times"], msd_data["eq"]["msd"], 's--', color=c_eq, label='equilibrium run')

# Add slope 1 guideline
if msd_data.get("eq") and len(msd_data["eq"]["lag_times"]) > 0:
    t_ref = np.array(msd_data["eq"]["lag_times"])
    msd0 = msd_data["eq"]["msd"][0]
    t0 = t_ref[0]
    ax.loglog(t_ref, msd0 * (t_ref / t0), 'k:', label=r'$\sim t$ (diffusive)')

ax.set_xlabel(r'Lag time $\Delta t$', fontsize=12)
ax.set_ylabel('MSD', fontsize=12)
sustained_start = struct_data["gel"]["sustained_3d_percolation_start_step"] if struct_data.get("gel") else None
verdict_str = "GELLED (Sustained 3D Percolation)" if sustained_start is not None else "NO SUSTAINED GELATION"
ax.set_title(f"Mean Squared Displacement - Verdict: {verdict_str}", fontsize=13, fontweight='bold')
ax.legend(frameon=True, fontsize=10)
ax.grid(True, which="both", ls="--", alpha=0.5)
plt.tight_layout()
plt.savefig("figures/fig_msd.png", dpi=150)
plt.close()
print("Saved figures/fig_msd.png")


# 2. fig_thermo.png
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharex=True)

if thermo_data.get("gel"):
    steps_gel = thermo_data["gel"]["steps"]
    ax1.plot(steps_gel, thermo_data["gel"]["kinetic_temperature"], color=c_gel, label='gel')
    ax2.plot(steps_gel, thermo_data["gel"]["potential_energy"], color=c_gel, label='gel')

if thermo_data.get("eq"):
    steps_eq = thermo_data["eq"]["steps"]
    ax1.plot(steps_eq, thermo_data["eq"]["kinetic_temperature"], '--', color=c_eq, label='equilibrium run')
    ax2.plot(steps_eq, thermo_data["eq"]["potential_energy"], '--', color=c_eq, label='equilibrium run')

ax1.axhline(0.1, color='r', linestyle=':', label=r'target $kT=0.1$')
ax1.set_ylabel('Kinetic Temperature', fontsize=11)
ax1.set_title('Thermodynamic Traces', fontsize=13, fontweight='bold')
ax1.legend(loc='upper right', frameon=True)
ax1.grid(True, ls="--", alpha=0.5)

ax2.set_xlabel('Timestep', fontsize=11)
ax2.set_ylabel('Potential Energy', fontsize=11)
ax2.legend(loc='upper right', frameon=True)
ax2.grid(True, ls="--", alpha=0.5)

plt.tight_layout()
plt.savefig("figures/fig_thermo.png", dpi=150)
plt.close()
print("Saved figures/fig_thermo.png")


# 3. fig_structure.png
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharex=True)

if struct_data.get("gel"):
    g_frames = struct_data["gel"]["frames"]
    g_steps = [f["step"] for f in g_frames]
    g_frac = [f["largest_cluster_fraction"] for f in g_frames]
    g_z = [f["mean_coordination"] for f in g_frames]
    ax1.plot(g_steps, g_frac, color=c_gel, label='gel')
    ax2.plot(g_steps, g_z, color=c_gel, label='gel')

if struct_data.get("eq"):
    e_frames = struct_data["eq"]["frames"]
    e_steps = [f["step"] for f in e_frames]
    e_frac = [f["largest_cluster_fraction"] for f in e_frames]
    e_z = [f["mean_coordination"] for f in e_frames]
    ax1.plot(e_steps, e_frac, '--', color=c_eq, label='equilibrium run')
    ax2.plot(e_steps, e_z, '--', color=c_eq, label='equilibrium run')

ax1.set_ylabel('Largest Cluster Fraction', fontsize=11)
ax1.set_title('Structural Evolution', fontsize=13, fontweight='bold')
ax1.legend(loc='upper left', frameon=True)
ax1.grid(True, ls="--", alpha=0.5)

ax2.set_xlabel('Timestep', fontsize=11)
ax2.set_ylabel('Mean Coordination Number', fontsize=11)
ax2.legend(loc='upper left', frameon=True)
ax2.grid(True, ls="--", alpha=0.5)

plt.tight_layout()
plt.savefig("figures/fig_structure.png", dpi=150)
plt.close()
print("Saved figures/fig_structure.png")


# 4. fig_clusters.png
fig, ax = plt.subplots(figsize=(7, 5))
if struct_data.get("gel") and struct_data["gel"]["final_cluster_distribution"]:
    ax.hist(struct_data["gel"]["final_cluster_distribution"], bins=30, alpha=0.6, color=c_gel, label='gel', log=True)

if struct_data.get("eq") and struct_data["eq"]["final_cluster_distribution"]:
    ax.hist(struct_data["eq"]["final_cluster_distribution"], bins=30, alpha=0.6, color=c_eq, label='equilibrium run', log=True)

ax.set_xlabel('Cluster Size (particles)', fontsize=12)
ax.set_ylabel('Count (log scale)', fontsize=12)
ax.set_title('Cluster Size Distribution (Final Frame)', fontsize=13, fontweight='bold')
ax.legend(frameon=True, fontsize=10)
ax.grid(True, ls="--", alpha=0.5)
plt.tight_layout()
plt.savefig("figures/fig_clusters.png", dpi=150)
plt.close()
print("Saved figures/fig_clusters.png")


# 5. fig_percolation.png
fig, ax = plt.subplots(figsize=(8, 5))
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
        ax.plot(g_steps[idx1], g_frac[idx1], 'ro', markersize=8, label=lbl_1d)
    else:
        ax.plot([], [], 'ro', label=lbl_1d)
        
    if s2 is not None:
        idx2 = np.where(g_steps == s2)[0][0]
        ax.plot(g_steps[idx2], g_frac[idx2], 'go', markersize=8, label=lbl_2d)
    else:
        ax.plot([], [], 'go', label=lbl_2d)
        
    if s3 is not None:
        idx3 = np.where(g_steps == s3)[0][0]
        ax.plot(g_steps[idx3], g_frac[idx3], 'bo', markersize=10, label=lbl_3d)
    else:
        ax.plot([], [], 'bo', label=lbl_3d)
        
    # Shade sustained 3D percolation window
    sustained_start = struct_data["gel"]["sustained_3d_percolation_start_step"]
    if sustained_start is not None:
        ax.axvspan(sustained_start, g_steps[-1], color='green', alpha=0.15, label=f'Sustained 3D (Start step {sustained_start})')

ax.set_xlabel('Gelation Timestep', fontsize=12)
ax.set_ylabel('Largest Cluster Fraction', fontsize=12)
ax.set_title('Network Percolation Progress', fontsize=13, fontweight='bold')
ax.legend(loc='lower right', frameon=True, fontsize=10)
ax.grid(True, ls="--", alpha=0.5)
plt.tight_layout()
plt.savefig("figures/fig_percolation.png", dpi=150)
plt.close()
print("Saved figures/fig_percolation.png")

# 6. Render configuration
render_four_views("outputs/gel.gsd", "figures/fig_render.png")
