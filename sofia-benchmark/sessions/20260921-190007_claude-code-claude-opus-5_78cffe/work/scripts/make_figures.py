#!/usr/bin/env python
"""postprocessing_catalog(name="figures"), figure-quality pass.

Regenerates the required comparison figures from the analysis JSON produced by
the earlier run of this task.  No simulation is re-run: every number plotted
here is read from gel-analysis.json / eq-analysis.json / verdict.json.

  fig_msd.png          MSD vs lag time, log-log, both runs, slope-1 guide,
                       verdict in the title
  fig_thermo.png       kinetic temperature and potential energy vs timestep,
                       two stacked panels sharing x, requested kT as a line
  fig_structure.png    largest-cluster fraction and mean coordination vs
                       timestep, both runs, two stacked panels
  fig_clusters.png     cluster-size distribution at the final frame, both runs
  fig_percolation.png  largest-cluster fraction vs gelation timestep with the
                       first 1-, 2- and 3-direction percolation events marked,
                       plus a second panel with the number of percolating
                       directions (NOT a twin y axis)

fig_render.png is produced by render_ovito.py, which needs the OVITO venv.

Layout rules enforced here, after looking at every figure with view_figure():
  * every legend lives OUTSIDE the data area (below the axes), so it can never
    cover data, axis numbers or axis labels;
  * long summary text goes in the figure title, split into short lines that
    fit the canvas width, not into floating boxes that collide with curves;
  * constrained_layout everywhere, so no title or label is clipped;
  * no twin y axes anywhere -- two scales means two stacked panels.

Colour / linestyle convention, identical in every panel:
    gel             = blue   (#0072B2), solid
    equilibrium run = orange (#E69F00), dashed
Never colour alone: the line style carries the same information.
"""
import argparse
import json
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt   # noqa: E402
import numpy as np                # noqa: E402

GEL_C, EQ_C = '#0072B2', '#E69F00'
C1D, C2D, C3D = '#009E73', '#CC79A7', '#D55E00'
GEL_L, EQ_L = 'gel', 'equilibrium run'
GUIDE = '0.35'

plt.rcParams.update({
    'figure.dpi': 200,
    'savefig.dpi': 200,
    'font.size': 10,
    'axes.titlesize': 10.5,
    'axes.labelsize': 10.5,
    'legend.fontsize': 9,
    'xtick.labelsize': 9.5,
    'ytick.labelsize': 9.5,
    'axes.grid': True,
    'grid.alpha': 0.22,
    'grid.linewidth': 0.6,
    'axes.axisbelow': True,
    'legend.frameon': True,
    'legend.framealpha': 1.0,
    'legend.edgecolor': '0.75',
    'lines.solid_capstyle': 'round',
})


def running_mean(y, w):
    """Centred running mean, edges handled by shrinking the window."""
    y = np.asarray(y, dtype=float)
    if w < 2 or w >= len(y):
        return y
    k = np.ones(w)
    return np.convolve(y, k, mode='same') / np.convolve(np.ones_like(y), k,
                                                        mode='same')


def eng(x):
    return f'{x:,}'


def plural_clusters(n):
    return f'{n} cluster' if n == 1 else f'{n} clusters'


# --------------------------------------------------------------------------- #
# fig_msd
# --------------------------------------------------------------------------- #
def fig_msd(G, E, V, out):
    gm, em = G['msd'], E['msd']
    gl, gv = np.array(gm['lag_time'][1:]), np.array(gm['msd'][1:])
    el, ev = np.array(em['lag_time'][1:]), np.array(em['msd'][1:])

    fig, ax = plt.subplots(figsize=(7.4, 6.4), constrained_layout=True)

    ax.loglog(gl, gv, '-', color=GEL_C, lw=2.2, label=GEL_L, zorder=3)
    ax.loglog(el, ev, '--', color=EQ_C, lw=2.2, label=EQ_L, zorder=3)

    ymin = min(gv.min(), ev.min()) * 0.45
    ymax = max(gv.max(), ev.max()) * 2.2

    # slope-1 (diffusive) guide, anchored on the equilibrium curve and stopped
    # before it runs into the top of the axes
    i0 = max(1, len(el) // 8)
    t0, m0 = el[i0], ev[i0]
    t_end = min(gl[-1], t0 * (0.80 * ymax) / m0)
    tg = np.array([el[1], t_end])
    ax.loglog(tg, m0 * (tg / t0), ':', color=GUIDE, lw=1.6,
              label=r'slope 1 (diffusive) guide,  MSD $\propto \tau$', zorder=2)

    # the longest lags average over very few independent windows; say so, so
    # that the upturn at the end of the gel curve is not read as re-diffusion
    t_half = gl[-1] / 2.0
    ax.axvline(t_half, color='0.55', ls='-.', lw=1.2, zorder=1,
               label=(r'$\tau = T_{run}/2 = $' + f'{t_half:g}'
                      r'; beyond this, < 2 independent windows'))

    ax.set_xlabel(r'lag time  $\tau$  [BD time units,  $\tau = n\,\Delta t$,'
                  r'  $\Delta t = 10^{-3}$]')
    ax.set_ylabel(r'mean squared displacement  $\langle \Delta r^2(\tau)\rangle$'
                  r'  [(particle radius $R$)$^2$]')

    dr = V['evidence']['dynamical']['D_ratio_gel_over_equilibrium']
    ax.set_title(
        'Mean squared displacement, colloid BD at '
        r'$\phi$ = 0.10, $N$ = 500, $D_0$ = 20 $k_BT$'
        '\n'
        f'verdict: {V["verdict"]}'
        '\n'
        r'late-$\tau$ log-log slope:  gel '
        f'{gm["loglog_slope_late"]:.2f} ({gm["regime"]}),   '
        f'equilibrium {em["loglog_slope_late"]:.2f} ({em["regime"]})'
        '\n'
        r'$D_{gel}$ = ' f'{gm["D_effective"]:.3e}' r' $R^2$/time,   '
        r'$D_{equil}$ = ' f'{em["D_effective"]:.3e}' r' $R^2$/time,   '
        r'$D_{gel}/D_{equil}$ = ' f'{dr:.4f}  ({1 / dr:.0f}' r'$\times$ slower)',
        fontsize=9.6)

    ax.grid(True, which='both')
    ax.grid(True, which='minor', alpha=0.10)
    ax.set_ylim(ymin, ymax)
    ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.13), ncol=1,
              borderaxespad=0.0)
    fig.savefig(out)
    plt.close(fig)
    print(f'wrote {out}')


# --------------------------------------------------------------------------- #
# fig_thermo
# --------------------------------------------------------------------------- #
def fig_thermo(G, E, kT, out):
    gl, el = G['log_analysis'], E['log_analysis']
    gs, es = np.array(gl['steps']), np.array(el['steps'])
    fig, ax = plt.subplots(2, 1, figsize=(7.6, 7.4), sharex=True,
                           constrained_layout=True)

    # ---- panel 0: kinetic temperature -------------------------------------
    gkT = np.array(gl['kinetic_temperature'], dtype=float)
    ekT = np.array(el['kinetic_temperature'], dtype=float)
    ax[0].plot(gs, gkT, '-', color=GEL_C, lw=0.5, alpha=0.22, zorder=2)
    ax[0].plot(es, ekT, '-', color=EQ_C, lw=0.5, alpha=0.30, zorder=2)
    h_gel, = ax[0].plot(gs, running_mean(gkT, 51), '-', color=GEL_C, lw=1.8,
                        zorder=4,
                        label=f'{GEL_L}  (faint: every frame; bold: 51-frame mean)')
    h_eq, = ax[0].plot(es, running_mean(ekT, 11), '--', color=EQ_C, lw=1.8,
                       zorder=4,
                       label=f'{EQ_L}  (faint: every frame; bold: 11-frame mean)')
    h_kt = ax[0].axhline(kT, color='k', ls='-', lw=1.2, zorder=5,
                         label=f'requested $k_BT$ = {kT:g}')
    h_end = ax[0].axvline(es[-1], color='0.5', ls=':', lw=1.3, zorder=1,
                          label=f'end of the equilibrium run (step {eng(es[-1])})')
    ax[1].axvline(es[-1], color='0.5', ls=':', lw=1.3, zorder=1)
    ax[0].set_ylabel('kinetic temperature  $k_BT$\n[simulation energy units]')
    lo = min(gkT.min(), ekT.min())
    hi = max(gkT.max(), ekT.max())
    ax[0].set_ylim(lo - 0.06 * (hi - lo), hi + 0.06 * (hi - lo))

    # ---- panel 1: potential energy ----------------------------------------
    pe = np.array(gl['potential_energy'], dtype=float)
    ax[1].plot(gs, pe, '-', color=GEL_C, lw=1.6, zorder=3)
    ax[1].plot(es, el['potential_energy'], '--', color=EQ_C, lw=2.0, zorder=4)
    ax[1].set_ylabel('potential energy  $U$\n[simulation energy units]')
    ax[1].set_xlabel('timestep  [steps, each run measured from its own start;  '
                     r'$\Delta t = 10^{-3}$]')
    span = pe.max() - pe.min()
    ax[1].set_ylim(pe.min() - 0.10 * span, pe.max() + 0.20 * span)

    fig.suptitle(
        r'Thermodynamic trace, colloid BD at $\phi$ = 0.10, $N$ = 500'
        '\n'
        r'gel: $\langle k_BT\rangle$ = ' f'{gl["kinetic_temperature_mean"]:.4f} '
        r'$\pm$ ' f'{gl["kinetic_temperature_std"]:.4f} '
        f'(drift {100 * gl["kT_drift_vs_target_fraction"]:+.2f}% vs target),  '
        f'$U$ trend {gl["potential_energy_trend"]},  '
        f'$U_{{final}}$ = {gl["potential_energy_final"]:.0f}'
        '\n'
        r'equilibrium run: $\langle k_BT\rangle$ = '
        f'{el["kinetic_temperature_mean"]:.4f} '
        r'$\pm$ ' f'{el["kinetic_temperature_std"]:.4f} '
        f'(drift {100 * el["kT_drift_vs_target_fraction"]:+.2f}%),  '
        r'$U \equiv 0$'
        '\n'
        r'($D_0$ = 0, purely repulsive, no pair overlaps: $U$ carries no '
        'convergence information for that run)',
        fontsize=9.4)

    fig.legend(handles=[h_gel, h_eq, h_kt, h_end],
               loc='outside lower center', ncol=1, borderaxespad=0.3)
    fig.savefig(out)
    plt.close(fig)
    print(f'wrote {out}')


# --------------------------------------------------------------------------- #
# fig_structure
# --------------------------------------------------------------------------- #
def fig_structure(G, E, out):
    gs, es = G['structure'], E['structure']
    gstep, estep = np.array(gs['step']), np.array(es['step'])
    fig, ax = plt.subplots(2, 1, figsize=(7.6, 7.2), sharex=True,
                           constrained_layout=True)

    h_gel, = ax[0].plot(gstep, gs['largest_cluster_fraction'], '-',
                        color=GEL_C, lw=1.8, label=GEL_L, zorder=3)
    h_eq, = ax[0].plot(estep, es['largest_cluster_fraction'], '--',
                       color=EQ_C, lw=2.0, label=EQ_L, zorder=4)
    h_end = ax[0].axvline(estep[-1], color='0.5', ls=':', lw=1.3, zorder=1,
                          label=('end of the equilibrium run (step '
                                 f'{eng(estep[-1])}); the orange curve covers '
                                 'only this first stretch'))
    ax[1].axvline(estep[-1], color='0.5', ls=':', lw=1.3, zorder=1)
    ax[0].set_ylabel('largest-cluster fraction\n'
                     '$N_{largest}/N$  [dimensionless]')
    ax[0].set_ylim(-0.05, 1.12)

    ax[1].plot(gstep, gs['mean_coordination'], '-', color=GEL_C, lw=1.8, zorder=3)
    ax[1].plot(estep, es['mean_coordination'], '--', color=EQ_C, lw=2.0, zorder=4)
    h_z = ax[1].axhline(gs['Z_random_expectation'], color=GUIDE, ls=':', lw=1.6,
                        zorder=2,
                        label=(r'$Z_{random}$ = '
                               f'{gs["Z_random_expectation"]:.3f} neighbours'
                               '  (ideal gas at this density, same cutoff)'))
    ax[1].set_ylabel('mean coordination number  $Z$\n[neighbours per particle]')
    ax[1].set_xlabel('timestep  [steps, each run measured from its own start;  '
                     r'$\Delta t = 10^{-3}$]')
    ax[1].set_ylim(-0.4, 7.4)

    fig.suptitle(
        'Structure vs time,  bond cutoff = surface contact gap '
        f'{gs["bond_cutoff"]:g} $R$ (= 2$R$ + 0.1)'
        '\n'
        f'gel, final frame (step {eng(gstep[-1])}):  largest-cluster fraction '
        f'{gs["final_frame"]["largest_cluster_fraction"]:.3f}, '
        f'{plural_clusters(gs["final_frame"]["n_clusters"])}, '
        f'$Z$ = {gs["final_frame"]["mean_coordination"]:.2f}'
        '\n'
        f'equilibrium run, final frame (step {eng(estep[-1])}):  '
        'largest-cluster fraction '
        f'{es["final_frame"]["largest_cluster_fraction"]:.3f}, '
        f'{plural_clusters(es["final_frame"]["n_clusters"])}, '
        f'$Z$ = {es["final_frame"]["mean_coordination"]:.2f}',
        fontsize=9.6)

    fig.legend(handles=[h_gel, h_eq, h_z, h_end],
               loc='outside lower center', ncol=1, borderaxespad=0.3)
    fig.savefig(out)
    plt.close(fig)
    print(f'wrote {out}')


# --------------------------------------------------------------------------- #
# fig_clusters
# --------------------------------------------------------------------------- #
def _dist(sizes):
    s = np.asarray(sizes, dtype=int)
    u, c = np.unique(s, return_counts=True)
    return u, c


def fig_clusters(G, E, out):
    gu, gc = _dist(G['structure']['final_frame_cluster_sizes'])
    eu, ec = _dist(E['structure']['final_frame_cluster_sizes'])
    gstep = G['structure']['step'][-1]
    estep = E['structure']['step'][-1]
    N = G['gsd_health']['N']

    fig, ax = plt.subplots(figsize=(7.6, 6.2), constrained_layout=True)

    # both runs live on integer cluster sizes; nudge them apart so neither
    # stem can hide the other
    gx, ex = gu * 1.03, eu / 1.03
    ax.vlines(gx, 0.4, gc, color=GEL_C, lw=2.4, alpha=0.9, zorder=3)
    h_gel, = ax.plot(gx, gc, 'o', color=GEL_C, ms=8, ls='none', zorder=4,
                     label=f'{GEL_L}  (final frame, step {eng(gstep)})')
    ax.vlines(ex, 0.4, ec, color=EQ_C, lw=2.4, alpha=0.9, linestyles='dashed',
              zorder=3)
    h_eq, = ax.plot(ex, ec, 's', color=EQ_C, ms=8, ls='none', mfc='none',
                    mew=1.8, zorder=4,
                    label=f'{EQ_L}  (final frame, step {eng(estep)})')

    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlim(0.55, 1.6e3)
    ax.set_ylim(0.35, 3.0e3)
    ax.set_xlabel('cluster size  $s$  [particles per cluster]')
    ax.set_ylabel('number of clusters of that size  $n(s)$  [count]')
    ax.set_title(
        'Cluster-size distribution at the final frame  '
        f'(bond cutoff {G["structure"]["bond_cutoff"]:g} $R$, $N$ = {N})'
        '\n'
        f'gel: largest cluster = {gu.max()} of {N} particles, '
        f'{plural_clusters(int(gc.sum()))} in total'
        '\n'
        f'equilibrium run: largest cluster = {eu.max()} particles, '
        f'{plural_clusters(int(ec.sum()))} in total',
        fontsize=9.8)

    # one annotation only, in verified-empty space, clear of stems and legend
    ax.annotate(f'single system-spanning cluster:\nall {gu.max()} particles',
                xy=(gx[-1], gc[-1]), xytext=(0.42, 0.14),
                textcoords='axes fraction', ha='left', va='center',
                fontsize=9.5, color=GEL_C,
                arrowprops=dict(arrowstyle='->', color=GEL_C, lw=1.2,
                                shrinkB=8))
    ax.annotate('monomers and a few pairs/triples only',
                xy=(ex[0], ec[0]), xytext=(0.16, 0.90),
                textcoords='axes fraction', ha='left', va='center',
                fontsize=9.5, color=EQ_C,
                arrowprops=dict(arrowstyle='->', color=EQ_C, lw=1.2,
                                shrinkB=8))
    ax.grid(True, which='both')
    ax.grid(True, which='minor', alpha=0.10)
    ax.legend(handles=[h_gel, h_eq], loc='upper center',
              bbox_to_anchor=(0.5, -0.12), ncol=1, borderaxespad=0.0)
    fig.savefig(out)
    plt.close(fig)
    print(f'wrote {out}')


# --------------------------------------------------------------------------- #
# fig_percolation
# --------------------------------------------------------------------------- #
def fig_percolation(G, out):
    gs = G['structure']
    step = np.array(gs['step'])
    lccf = np.array(gs['largest_cluster_fraction'])
    nd = np.array(gs['n_percolating_directions'])

    fig, ax = plt.subplots(2, 1, figsize=(8.2, 7.8), sharex=True,
                           height_ratios=[2.4, 1.0], constrained_layout=True)

    handles = []
    h, = ax[0].plot(step, lccf, '-', color=GEL_C, lw=1.8, zorder=3,
                    label=f'{GEL_L}: fraction of particles in the largest cluster')
    handles.append(h)

    # sustained 3-D window that satisfied the stopping rule, if there was one
    sustained = gs['sustained_3d_10frames']
    s0 = gs['sustained_3d_start_step']
    if sustained and s0 is not None:
        i0 = int(np.argmax(step == s0))
        i1 = min(len(step) - 1, i0 + gs['longest_3d_run_frames'] - 1)
        for a in ax:
            a.axvspan(step[i0], step[i1], color=C3D, alpha=0.16, zorder=0)
        handles.append(matplotlib.patches.Patch(
            facecolor=C3D, alpha=0.16,
            label=('shaded: sustained 3-D percolation window (stopping rule), '
                   f'{gs["longest_3d_run_frames"]} consecutive\nframes, steps '
                   f'{eng(step[i0])}-{eng(step[i1])}')))
    else:
        handles.append(matplotlib.patches.Patch(
            facecolor='none', edgecolor='none',
            label=('there is NO shaded window because there was none: the '
                   'stopping rule (3 directions for\n10 consecutive frames) '
                   f'was NEVER satisfied in {eng(step[-1])} steps')))

    # first percolation events.  The 1-D and 2-D events are 160 000 steps apart
    # on a 30 000 000-step axis, so their labels are pushed to well separated
    # corners and the leader arrows are bowed in opposite directions.
    marks = [(1, C1D, 'o', gs['first_step_perc_1d'], (0.13, 0.80), -0.25),
             (2, C2D, 's', gs['first_step_perc_2d'], (0.30, 0.24), 0.25),
             (3, C3D, 'D', gs['first_step_perc_3d'], None, 0.0)]
    for level, col, mk, st, txtpos, rad in marks:
        plural = 's' if level > 1 else ''
        if st is None:
            handles.append(plt.Line2D(
                [], [], marker=mk, color=col, ms=9, ls='none', mec='k', mew=0.8,
                mfc='none',
                label=(f'percolation in {level} direction{plural}: '
                       'NEVER REACHED in this run, so there is no dot on\nthe '
                       'curve -- the missing marker means "never happened"')))
            continue
        i = int(np.argmax(step == st))
        h, = ax[0].plot([st], [lccf[i]], mk, color=col, ms=11, mec='k', mew=0.9,
                        zorder=6,
                        label=(f'first percolation in {level} direction{plural}: '
                               f'step {eng(st)}  '
                               f'(largest-cluster fraction {lccf[i]:.3f})'))
        handles.append(h)
        ax[0].annotate(f'{level}D first at step {eng(st)}',
                       xy=(st, lccf[i]), xytext=txtpos,
                       textcoords='axes fraction', ha='left', va='center',
                       fontsize=9.5, color=col, fontweight='bold',
                       bbox=dict(fc='white', ec=col, lw=0.9, alpha=0.95,
                                 boxstyle='round,pad=0.30'),
                       arrowprops=dict(arrowstyle='->', color=col, lw=1.2,
                                       shrinkB=8,
                                       connectionstyle=f'arc3,rad={rad}'))

    ax[0].set_ylabel('fraction of particles in the\nlargest cluster  '
                     '[dimensionless]')
    ax[0].set_ylim(-0.05, 1.12)
    ax[0].set_title(
        'Percolation history of the gel run  '
        r'($\phi$ = 0.10, $N$ = 500, $D_0$ = 20 $k_BT$, $\kappa$ = 30)'
        '\n'
        'periodic-winding test on the largest cluster, bond cutoff '
        f'{gs["bond_cutoff"]:g} $R$;  box = '
        f'{G["gsd_health"]["box_L_in_diameters"]:.1f} particle diameters',
        fontsize=10)

    # second panel instead of a twin y axis
    ax[1].step(step, nd, where='post', color='0.30', lw=1.1)
    ax[1].fill_between(step, 0, nd, step='post', color='0.30', alpha=0.12)
    ax[1].set_yticks([0, 1, 2, 3])
    ax[1].set_ylim(-0.25, 3.9)
    ax[1].set_ylabel('number of percolating\ndirections  [0-3]')
    ax[1].set_xlabel('gelation timestep  [steps,  '
                     r'$\Delta t = 10^{-3}$,  frame written every 10 000 steps]')
    ax[1].axhline(3, color=C3D, ls='--', lw=1.2, alpha=0.8)
    ax[1].text(0.5, 3.52,
               'level 3 (full 3-D percolation) is never reached: '
               'the grey curve never touches this line',
               transform=matplotlib.transforms.blended_transform_factory(
                   ax[1].transAxes, ax[1].transData),
               ha='center', va='center', fontsize=9, color=C3D,
               bbox=dict(fc='white', ec=C3D, lw=0.8, alpha=0.95,
                         boxstyle='round,pad=0.25'))

    fig.legend(handles=handles, loc='outside lower center', ncol=1,
               borderaxespad=0.3)
    fig.savefig(out)
    plt.close(fig)
    print(f'wrote {out}')


# --------------------------------------------------------------------------- #
def main():
    p = argparse.ArgumentParser()
    p.add_argument('--gel', default='outputs/gel-analysis.json')
    p.add_argument('--eq', default='outputs/eq-analysis.json')
    p.add_argument('--verdict', default='outputs/verdict.json')
    p.add_argument('--kT', type=float, default=0.1)
    p.add_argument('--outdir', default='figures')
    p.add_argument('--json-out', default='outputs/figures.json')
    p.add_argument('--only', default='')
    a = p.parse_args()

    G, E = json.load(open(a.gel)), json.load(open(a.eq))
    V = json.load(open(a.verdict))
    os.makedirs(a.outdir, exist_ok=True)
    j = lambda n: os.path.join(a.outdir, n)  # noqa: E731

    todo = {
        'fig_msd.png': lambda: fig_msd(G, E, V, j('fig_msd.png')),
        'fig_thermo.png': lambda: fig_thermo(G, E, a.kT, j('fig_thermo.png')),
        'fig_structure.png': lambda: fig_structure(G, E, j('fig_structure.png')),
        'fig_clusters.png': lambda: fig_clusters(G, E, j('fig_clusters.png')),
        'fig_percolation.png': lambda: fig_percolation(G, j('fig_percolation.png')),
    }
    want = [s.strip() for s in a.only.split(',') if s.strip()] or list(todo)
    for name in want:
        todo[name]()

    gs = G['structure']
    info = {
        'figure_paths': {k: j(k) for k in list(todo) + ['fig_render.png']},
        'first_percolation_steps_1d_2d_3d': [gs['first_step_perc_1d'],
                                             gs['first_step_perc_2d'],
                                             gs['first_step_perc_3d']],
        'sustained_3d_start_step': gs['sustained_3d_start_step'],
        'sustained_3d_run_frames': gs['longest_3d_run_frames'],
        'sustained_3d_stopping_rule_satisfied': gs['sustained_3d_10frames'],
    }
    with open(a.json_out, 'w') as f:
        json.dump(info, f, indent=2)
    print(json.dumps(info, indent=2))


if __name__ == '__main__':
    main()
