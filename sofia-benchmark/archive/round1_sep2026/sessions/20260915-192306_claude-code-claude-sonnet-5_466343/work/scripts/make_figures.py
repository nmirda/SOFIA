import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

GEL_COLOR = 'tab:blue'
EQ_COLOR = 'tab:orange'
KT_TARGET = 0.1
DT = 1e-3

with open('outputs_msd.json') as f:
    msd_data = json.load(f)
with open('outputs_log_analysis.json') as f:
    log_data = json.load(f)
with open('outputs_structure.json') as f:
    struct_data = json.load(f)

# ---------- verdict text for fig_msd title ----------
D_ratio = msd_data['D_ratio_vs_equilibrium']
gel_slope = msd_data['gelation']['loglog_slope_late']
gel_percolates = struct_data['gelation']['final_frame']['percolates']
if gel_percolates and D_ratio <= 0.1:
    verdict_str = "GELLED (percolating + arrested, D ratio={:.3f})".format(D_ratio)
elif gel_percolates:
    verdict_str = "percolating_but_fluid (D ratio={:.3f})".format(D_ratio)
else:
    verdict_str = "not_gelled"

# ================= fig_msd.png =================
fig, ax = plt.subplots(figsize=(7, 6))
lags_eq = np.array(msd_data['equilibrium']['lags'])
msd_eq = np.array(msd_data['equilibrium']['msd'])
lags_gel = np.array(msd_data['gelation']['lags'])
msd_gel = np.array(msd_data['gelation']['msd'])

ax.loglog(lags_gel, msd_gel, '-', color=GEL_COLOR, label='gel', linewidth=2)
ax.loglog(lags_eq, msd_eq, '--', color=EQ_COLOR, label='equilibrium run', linewidth=2)

# slope-1 guide line, anchored near the equilibrium curve mid-range
i_anchor = len(lags_eq) // 3
t_anchor, m_anchor = lags_eq[i_anchor], msd_eq[i_anchor]
guide_t = np.array([lags_eq[0], lags_eq[-1]])
guide_m = m_anchor * (guide_t / t_anchor)
ax.loglog(guide_t, guide_m, ':', color='gray', label='slope = 1 (guide)')

ax.set_xlabel('lag time (BD time units, dt=1e-3)')
ax.set_ylabel(r'MSD $\langle \Delta r^2 \rangle$')
ax.set_title(f'MSD: {verdict_str}')
ax.legend()
fig.tight_layout()
fig.savefig('fig_msd.png', dpi=150)
plt.close(fig)

# ================= fig_thermo.png =================
# x-axis = steps elapsed SINCE EACH RUN'S OWN START (the gel run continues
# from the equilibrium run's absolute timestep, so absolute timestep would
# misalign the two curves; elapsed steps make the two protocols comparable).
fig, axes = plt.subplots(2, 1, figsize=(8, 7), sharex=True)
for run, color, style, label in [('gelation', GEL_COLOR, '-', 'gel'),
                                  ('equilibrium', EQ_COLOR, '--', 'equilibrium run')]:
    steps = np.array(log_data[run]['steps'])
    elapsed = steps - steps[0]
    kT = np.array(log_data[run]['kinetic_temperature'])
    pe = np.array(log_data[run]['potential_energy'])
    axes[0].plot(elapsed, kT, style, color=color, label=label, linewidth=1.2)
    axes[1].plot(elapsed, pe, style, color=color, label=label, linewidth=1.2)

axes[0].axhline(KT_TARGET, color='k', linewidth=0.8, linestyle=':', label=f'target kT={KT_TARGET}')
axes[0].set_ylabel('kinetic temperature')
axes[0].legend()
axes[1].set_ylabel('potential energy')
axes[1].set_xlabel(f'elapsed timesteps since run start (dt={DT})')
axes[1].legend()
fig.suptitle('Thermodynamic trace vs elapsed steps (gel: attraction ON from equilibrated state; '
              'equilibrium run: attraction OFF throughout, negative control)')
fig.tight_layout()
fig.savefig('fig_thermo.png', dpi=150)
plt.close(fig)

# ================= fig_structure.png =================
fig, axes = plt.subplots(2, 1, figsize=(8, 7), sharex=True)
for run, color, style, label in [('gelation', GEL_COLOR, '-', 'gel'),
                                  ('equilibrium', EQ_COLOR, '--', 'equilibrium run')]:
    steps = np.array(struct_data[run]['steps'])
    elapsed = steps - steps[0]
    frac = np.array(struct_data[run]['largest_cluster_fraction'])
    coord = np.array(struct_data[run]['mean_coordination'])
    axes[0].plot(elapsed, frac, style, color=color, label=label, linewidth=1.5)
    axes[1].plot(elapsed, coord, style, color=color, label=label, linewidth=1.5)

axes[0].set_ylabel('largest cluster fraction')
axes[0].legend()
axes[1].set_ylabel('mean coordination number')
axes[1].set_xlabel(f'elapsed timesteps since run start (dt={DT})')
axes[1].legend()
fig.suptitle('Structure vs elapsed steps: largest-cluster fraction and coordination')
fig.tight_layout()
fig.savefig('fig_structure.png', dpi=150)
plt.close(fig)

# ================= fig_clusters.png =================
fig, ax = plt.subplots(figsize=(7, 6))
gel_sizes = np.array(struct_data['gelation']['final_frame']['cluster_size_distribution'])
eq_sizes = np.array(struct_data['equilibrium']['final_frame']['cluster_size_distribution'])

bins = np.arange(1, max(gel_sizes.max(), eq_sizes.max()) + 2) - 0.5
ax.hist(gel_sizes, bins=bins, color=GEL_COLOR, alpha=0.7, label='gel', log=True)
ax.hist(eq_sizes, bins=bins, color=EQ_COLOR, alpha=0.7, label='equilibrium run', log=True,
        histtype='step', linewidth=2, linestyle='--')
ax.set_xlabel('cluster size (number of particles)')
ax.set_ylabel('count (log scale)')
gel_step = struct_data['gelation']['final_frame']['step']
eq_step = struct_data['equilibrium']['final_frame']['step']
ax.set_title(f'Cluster-size distribution, final frame (gel step={gel_step}, eq step={eq_step})')
ax.legend()
fig.tight_layout()
fig.savefig('fig_clusters.png', dpi=150)
plt.close(fig)

print("figures written: fig_msd.png, fig_thermo.png, fig_structure.png, fig_clusters.png")
