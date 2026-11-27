#!/usr/bin/env python
"""postprocessing_catalog(name="figures"): produce the fixed set of comparison
figures, with the exact required file names.

  fig_msd.png          MSD vs lag time, log-log, gel AND equilibrium run on the
                       same axes, slope-1 guide, verdict in the title
  fig_thermo.png       kinetic temperature and potential energy vs timestep,
                       two stacked panels sharing x, requested kT drawn as a line
  fig_structure.png    largest-cluster fraction and mean coordination vs
                       timestep, both runs, two stacked panels
  fig_clusters.png     cluster-size distribution at the final frame, both runs
  fig_percolation.png  largest-cluster fraction vs gelation timestep with the
                       first 1-, 2- and 3-direction percolation events marked
                       and labelled, and the sustained 3-D window shaded.  A
                       level that is never reached is stated in the legend, and
                       so is the absence of a sustained window, so that a
                       missing dot is never ambiguous.

fig_render.png is produced separately by render_ovito.py (different venv).

Colour/linestyle convention, kept identical in every panel:
    gel              = blue   (#0072B2), solid
    equilibrium run  = orange (#E69F00), dashed
Never colour alone -- the line style carries the same information.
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


def fig_msd(G, E, verdict, out):
    gm, em = G['msd'], E['msd']
    # stop at half the trajectory: beyond that the all-origins average is
    # taken over only a handful of origins and the curve is noise
    ng = 1 + len(gm['lag_time']) // 2
    ne = 1 + len(em['lag_time']) // 2
    gl = np.array(gm['lag_time'][1:ng])
    gv = np.array(gm['msd'][1:ng])
    el = np.array(em['lag_time'][1:ne])
    ev = np.array(em['msd'][1:ne])

    fig, ax = plt.subplots(figsize=(7.2, 5.6))
    ax.loglog(gl, gv, '-', color=GEL_C, lw=2.0, label=GEL_L)
    ax.loglog(el, ev, '--', color=EQ_C, lw=2.0, label=EQ_L)

    # slope-1 (diffusive) guide anchored on the equilibrium curve
    anchor_i = max(1, len(el) // 8)
    t0, m0 = el[anchor_i], ev[anchor_i]
    tg = np.array([el[1], el[-1]])
    ax.loglog(tg, m0 * (tg / t0), ':', color='0.35', lw=1.4,
              label='slope 1 (diffusive) guide')

    ax.set_xlabel(r'lag time $\tau$  [BD time units, $\tau = n\,\Delta t$]'
                  '\n(shown to half the trajectory length, so every point '
                  'averages over many time origins)')
    ax.set_ylabel(r'MSD  $\langle \Delta r^2 \rangle$  [(particle radius)$^2$]')
    ax.set_title(f'MSD over the WHOLE run, all time origins '
                 f'(colloid BD, $\\phi$=0.10, $D_0$=20 kT)\n'
                 f'verdict: {verdict["verdict"]}\n'
                 f'gel slope$_{{late}}$={gm["loglog_slope_late"]:.2f} '
                 f'({gm["regime"]}),  '
                 f'equilibrium slope$_{{late}}$='
                 f'{em["loglog_slope_late"]:.2f}',
                 fontsize=10)
    dr = verdict['evidence']['dynamical'].get('D_ratio_gel_over_equilibrium')
    if dr is not None:
        txt = (f'$D_{{gel}}$ = {gm["D_effective"]:.3e}\n'
               f'$D_{{equil}}$ = {em["D_effective"]:.3e}\n'
               f'$D_{{gel}}/D_{{equil}}$ = {dr:.4f}  ({1 / dr:.0f}x slower)')
        ax.text(0.03, 0.97, txt, transform=ax.transAxes, va='top', ha='left',
                fontsize=9, bbox=dict(fc='white', ec='0.7', alpha=0.9))
    ax.grid(True, which='both', alpha=0.25)
    ax.legend(loc='lower right', fontsize=9)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f'wrote {out}')


def fig_thermo(G, E, kT, out):
    gl, el = G['log_analysis'], E['log_analysis']
    fig, ax = plt.subplots(2, 1, figsize=(7.6, 7.0), sharex=True)

    ax[0].plot(gl['steps'], gl['kinetic_temperature'], '-', color=GEL_C, lw=1.2, label=GEL_L)
    ax[0].plot(el['steps'], el['kinetic_temperature'], '--', color=EQ_C, lw=1.2, label=EQ_L)
    ax[0].axhline(kT, color='k', ls='-', lw=1.0, label=f'requested $k_BT$ = {kT}')
    ax[0].set_ylabel('kinetic temperature  [energy]')
    ax[0].set_title('Thermodynamic trace, colloid BD at $\\phi$=0.10\n'
                    f'gel $\\langle k_BT \\rangle$={gl["kinetic_temperature_mean"]:.4f} '
                    f'(drift {100 * gl["kT_drift_vs_target_fraction"]:+.2f}%), '
                    f'equil. $\\langle k_BT \\rangle$={el["kinetic_temperature_mean"]:.4f} '
                    f'(drift {100 * el["kT_drift_vs_target_fraction"]:+.2f}%)',
                    fontsize=11)
    _t = np.concatenate([np.asarray(gl['kinetic_temperature'], float),
                         np.asarray(el['kinetic_temperature'], float)])
    _lo, _hi = float(np.nanmin(_t)), float(np.nanmax(_t))
    ax[0].set_ylim(_lo - 0.45 * (_hi - _lo), _hi + 0.05 * (_hi - _lo))
    ax[0].legend(fontsize=9, loc='lower center', ncol=3)
    ax[0].grid(alpha=0.25)

    ax[1].plot(gl['steps'], gl['potential_energy'], '-', color=GEL_C, lw=1.2, label=GEL_L)
    ax[1].plot(el['steps'], el['potential_energy'], '--', color=EQ_C, lw=1.6, label=EQ_L)
    ax[1].set_ylabel('potential energy  [energy]')
    ax[1].set_xlabel('timestep  (each run measured from its own start)')
    ax[1].annotate(f'gel PE trend: {gl["potential_energy_trend"]}\n'
                   f'equilibrium PE: {el["potential_energy_trend"]} '
                   f'($D_0$=0 -> PE carries no convergence information)',
                   xy=(0.98, 0.06), xycoords='axes fraction', ha='right', fontsize=9,
                   bbox=dict(fc='white', ec='0.7', alpha=0.9))
    ax[1].legend(fontsize=9, loc='upper right')
    ax[1].grid(alpha=0.25)

    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f'wrote {out}')


def fig_structure(G, E, out):
    gs, es = G['structure'], E['structure']
    fig, ax = plt.subplots(2, 1, figsize=(7.6, 7.0), sharex=True)

    ax[0].plot(gs['step'], gs['largest_cluster_fraction'], '-', color=GEL_C, lw=1.6, label=GEL_L)
    ax[0].plot(es['step'], es['largest_cluster_fraction'], '--', color=EQ_C, lw=1.6, label=EQ_L)
    ax[0].set_ylabel('largest-cluster fraction  [-]')
    ax[0].set_ylim(-0.03, 1.03)
    ax[0].set_title('Structure vs time, bond cutoff = contact gap '
                    f'{gs["bond_cutoff"]:g} (= 2R + 0.1)\n'
                    f'gel final: LCC={gs["final_frame"]["largest_cluster_fraction"]:.3f}, '
                    f'{gs["final_frame"]["n_clusters"]} clusters, Z={gs["final_frame"]["mean_coordination"]:.2f}  |  '
                    f'equil. final: LCC={es["final_frame"]["largest_cluster_fraction"]:.3f}, '
                    f'{es["final_frame"]["n_clusters"]} clusters, Z={es["final_frame"]["mean_coordination"]:.2f}',
                    fontsize=10.5)
    ax[0].legend(fontsize=9)
    ax[0].grid(alpha=0.25)

    ax[1].plot(gs['step'], gs['mean_coordination'], '-', color=GEL_C, lw=1.6, label=GEL_L)
    ax[1].plot(es['step'], es['mean_coordination'], '--', color=EQ_C, lw=1.6, label=EQ_L)
    ax[1].axhline(gs['Z_random_expectation'], color='0.35', ls=':', lw=1.4,
                  label=f'$Z_{{random}}$ = {gs["Z_random_expectation"]:.3f} '
                        '(this density, same cutoff)')
    ax[1].set_ylabel('mean coordination number $Z$  [neighbours]')
    ax[1].set_xlabel('timestep  (each run measured from its own start)')
    ax[1].legend(fontsize=9)
    ax[1].grid(alpha=0.25)

    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f'wrote {out}')


def _dist(sizes):
    s = np.array(sizes, dtype=int)
    u, c = np.unique(s, return_counts=True)
    return u, c


def fig_clusters(G, E, out):
    gu, gc = _dist(G['structure']['final_frame_cluster_sizes'])
    eu, ec = _dist(E['structure']['final_frame_cluster_sizes'])
    gstep = G['structure']['step'][-1]
    estep = E['structure']['step'][-1]

    fig, ax = plt.subplots(figsize=(7.4, 5.6))
    ax.vlines(gu, 0.5, gc, color=GEL_C, lw=2.2, alpha=0.85)
    ax.plot(gu, gc, 'o', color=GEL_C, ms=7, ls='none',
            label=f'{GEL_L} (final frame, step {gstep:,})')
    ax.vlines(eu * 1.06, 0.5, ec, color=EQ_C, lw=2.2, alpha=0.85, linestyles='dashed')
    ax.plot(eu * 1.06, ec, 's', color=EQ_C, ms=7, ls='none', mfc='none',
            label=f'{EQ_L} (final frame, step {estep:,})')
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlabel('cluster size  [particles]')
    ax.set_ylabel('number of clusters  [count]')
    ax.set_title('Cluster-size distribution at the final frame\n'
                 f'gel: largest = {gu.max()} of {G["gsd_health"]["N"]} particles in '
                 f'{gc.sum()} clusters  |  equilibrium run: largest = {eu.max()} in '
                 f'{ec.sum()} clusters', fontsize=10.5)
    ax.grid(alpha=0.25, which='both')
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f'wrote {out}')


def fig_percolation(G, out):
    gs = G['structure']
    step = np.array(gs['step'])
    lccf = np.array(gs['largest_cluster_fraction'])
    nd = np.array(gs['n_percolating_directions'])

    fig, ax = plt.subplots(figsize=(8.6, 6.0))
    ax.plot(step, lccf, '-', color=GEL_C, lw=1.8,
            label=f'{GEL_L} — fraction of particles in the largest cluster')

    # the sustained 3-D window that satisfied the stopping rule, if any
    sustained = gs['sustained_3d_10frames']
    s0 = gs['sustained_3d_start_step']
    if sustained and s0 is not None:
        i0 = int(np.argmax(step == s0))
        i1 = min(len(step) - 1, i0 + gs['longest_3d_run_frames'] - 1)
        ax.axvspan(step[i0], step[i1], color=C3D, alpha=0.14,
                   label=(f'sustained 3-D percolation window: '
                          f'{gs["longest_3d_run_frames"]} consecutive frames, '
                          f'steps {step[i0]:,}–{step[i1]:,}'))
    else:
        # never leave the absence of a shaded window ambiguous
        ax.plot([], [], ' ',
                label=('NO sustained 3-D window: the stopping rule (3 directions '
                       f'for 10 consecutive frames) was never satisfied in '
                       f'{step[-1]:,} steps'))

    marks = [(1, C1D, 'o', gs['first_step_perc_1d']),
             (2, C2D, 's', gs['first_step_perc_2d']),
             (3, C3D, 'D', gs['first_step_perc_3d'])]
    for level, col, mk, st in marks:
        plural = 's' if level > 1 else ''
        if st is None:
            ax.plot([], [], mk, color=col, ms=9, ls='none', mec='k', mew=0.8,
                    label=f'percolation in {level} direction{plural}: '
                          f'NEVER REACHED in this run (no dot to plot)')
            continue
        i = int(np.argmax(step == st))
        ax.plot([st], [lccf[i]], mk, color=col, ms=11, mec='k', mew=0.8, zorder=5,
                label=f'first percolation in {level} direction{plural}: '
                      f'step {st:,} (largest-cluster fraction {lccf[i]:.3f})')
        ax.annotate(f'{level}D\nstep {st:,}', xy=(st, lccf[i]),
                    xytext=(14, -30 - 16 * level), textcoords='offset points',
                    fontsize=9, color=col, fontweight='bold',
                    arrowprops=dict(arrowstyle='->', color=col, lw=1.1))

    ax.set_xlabel('gelation timestep  [steps, $\\Delta t$ = 1e-3]')
    ax.set_ylabel('fraction of particles in the largest cluster  [-]')
    ax.set_ylim(-0.03, 1.12)
    ax.set_title('Percolation history of the gel run ($\\phi$=0.10, N=500, '
                 '$D_0$=20 kT, $\\kappa$=30)\n'
                 f'periodic winding test, bond cutoff {gs["bond_cutoff"]:g}; box = '
                 f'{G["gsd_health"]["box_L_in_diameters"]:.1f} particle diameters',
                 fontsize=10.5)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8.0, loc='lower right', framealpha=0.94)

    ax2 = ax.twinx()
    ax2.step(step, nd, where='post', color='0.45', lw=0.9, alpha=0.65)
    ax2.set_ylabel('number of percolating directions  [0–3]', color='0.35')
    ax2.set_yticks([0, 1, 2, 3])
    ax2.set_ylim(-0.1, 6.0)
    ax2.tick_params(axis='y', colors='0.35')

    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f'wrote {out}')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--gel', default='outputs/gel-analysis.json')
    p.add_argument('--eq', default='outputs/eq-analysis.json')
    p.add_argument('--verdict', default='outputs/verdict.json')
    p.add_argument('--kT', type=float, default=0.1)
    p.add_argument('--outdir', default='figures')
    p.add_argument('--json-out', default='outputs/figures.json')
    a = p.parse_args()

    G = json.load(open(a.gel))
    E = json.load(open(a.eq))
    V = json.load(open(a.verdict))
    os.makedirs(a.outdir, exist_ok=True)

    paths = {
        'fig_msd.png': os.path.join(a.outdir, 'fig_msd.png'),
        'fig_thermo.png': os.path.join(a.outdir, 'fig_thermo.png'),
        'fig_structure.png': os.path.join(a.outdir, 'fig_structure.png'),
        'fig_clusters.png': os.path.join(a.outdir, 'fig_clusters.png'),
        'fig_percolation.png': os.path.join(a.outdir, 'fig_percolation.png'),
    }
    fig_msd(G, E, V, paths['fig_msd.png'])
    fig_thermo(G, E, a.kT, paths['fig_thermo.png'])
    fig_structure(G, E, paths['fig_structure.png'])
    fig_clusters(G, E, paths['fig_clusters.png'])
    fig_percolation(G, paths['fig_percolation.png'])

    gs = G['structure']
    info = {
        'figure_paths': paths,
        'fig_render.png': os.path.join(a.outdir, 'fig_render.png'),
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
