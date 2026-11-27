#!/usr/bin/env python
"""
postprocessing_catalog('figures') -- the fixed set of plots every run produces.

Produces EXACTLY the five required files:
  fig_msd.png        MSD vs lag time, log-log, gel AND equilibrium on the same
                     axes, with a slope-1 guide line and the verdict in the
                     title.
  fig_thermo.png     kinetic temperature and potential energy vs timestep, two
                     stacked panels sharing x, requested kT drawn as a line.
  fig_structure.png  largest-cluster fraction and mean coordination vs
                     timestep, gel and equilibrium, two stacked panels.
  fig_clusters.png   cluster-size distribution at the final frame, both runs.
  fig_render.png     produced separately by an_render.py (ovito).

Style conventions, held fixed so runs can be laid side by side:
  gel = blue SOLID, equilibrium run = orange DASHED. Never colour alone: the
  linestyle carries the same information. Series are labelled 'gel' and
  'equilibrium run'. Axes carry units; the timestep and frame number are
  stated.

Usage:
  an_figures.py --msd outputs/msd.json --log-gel outputs/log_gel.json ...
"""

import argparse
import os

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import anlib

GEL = dict(color='#1f77b4', ls='-', lw=1.9, label='gel')
EQ = dict(color='#ff7f0e', ls='--', lw=1.9, label='equilibrium run')
GUIDE = dict(color='0.45', ls=':', lw=1.3)


def fig_msd(msd, verdict_text, dt, out):
    fig, ax = plt.subplots(figsize=(6.4, 5.0))
    g, e = msd['gel'], msd['equilibrium']

    ax.loglog(e['lag_time'], e['msd'], **EQ)
    ax.loglog(g['lag_time'], g['msd'], **GEL)

    # slope-1 (free diffusion) guide line, anchored on the equilibrium curve
    t = np.asarray(e['lag_time'], float)
    y = np.asarray(e['msd'], float)
    anchor_t, anchor_y = t[len(t) // 2], y[len(y) // 2]
    tg = np.array([t.min(), t.max()])
    ax.loglog(tg, anchor_y * (tg / anchor_t) ** 1.0, **GUIDE,
              label='slope 1 (free diffusion)')

    # mark the reference lag used for the D ratio
    c = msd['comparison']
    ax.axvline(c['t_ref_used'], color='0.75', lw=1.0, zorder=0)
    ax.annotate(f"$t_{{ref}}$\n$D$ ratio = {c['D_ratio_vs_equilibrium']:.3g}\n"
                f"({c['reduction_factor']:.0f}$\\times$ slower)",
                xy=(c['t_ref_used'], c['msd_at_t_ref_gel']),
                xytext=(-8, 14), textcoords='offset points',
                ha='right', fontsize=8.5,
                arrowprops=dict(arrowstyle='->', color='0.4', lw=0.9))

    # 1 particle-diameter reference
    ax.axhline(4.0, color='0.85', lw=1.0, zorder=0)
    ax.text(t.min(), 4.3, 'MSD = (2R)$^2$: moved one diameter',
            fontsize=8, color='0.45')

    ax.set_xlabel(r'lag time $\tau$  [BD time units]  '
                  f'($\\Delta t$ = {dt:g} per step)')
    ax.set_ylabel(r'MSD $\langle |\Delta \vec r(\tau)|^2 \rangle$  '
                  r'[(particle radius)$^2$]')
    ax.set_title(f'BD colloid MSD, $\\phi=0.10$, $N=500$\n'
                 f'verdict: {verdict_text}', fontsize=10.5)
    ax.grid(True, which='both', alpha=0.25)
    ax.legend(fontsize=8.5, loc='lower right')

    gs, es = g['loglog_slope_late'], e['loglog_slope_late']
    ax.text(0.03, 0.97,
            f'late log-log slope\n  gel: {gs:.2f} ({g["regime"]})\n'
            f'  equilibrium: {es:.2f} ({e["regime"]})',
            transform=ax.transAxes, va='top', fontsize=8.5,
            bbox=dict(fc='white', ec='0.8', alpha=0.9))

    fig.tight_layout()
    fig.savefig(out, dpi=170)
    plt.close(fig)
    print(f'-> {out}')


def fig_thermo(log_gel, log_eq, kT, out):
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 6.4), sharex=True)
    N = 500

    for ax, q, ylab in (
            (axes[0], 'kinetic_temperature',
             'kinetic temperature  [energy units]'),
            (axes[1], 'potential_energy',
             'potential energy per particle  [energy units]')):
        for src, st in ((log_eq, EQ), (log_gel, GEL)):
            s = src['series'].get(q)
            if s is None:
                continue
            v = np.asarray(s['values'], float)
            if q == 'potential_energy':
                v = v / N
            ax.plot(s['steps'], v, **st)
        ax.set_ylabel(ylab, fontsize=9.5)
        ax.grid(True, alpha=0.25)

    axes[0].axhline(kT, **GUIDE, label=f'requested $k_BT$ = {kT}')
    axes[0].legend(fontsize=8.5, ncol=3, loc='best')
    axes[0].set_title('BD colloid thermodynamics, $\\phi=0.10$, $N=500$\n'
                      'equilibration (D$_0$=0) then gelation (D$_0$=20 $k_BT$)',
                      fontsize=10.5)

    # mark where the attraction is switched on
    sw = log_gel['series']['kinetic_temperature']['steps'][0]
    for ax in axes:
        ax.axvline(sw, color='0.6', lw=1.1, ls='-.')
    axes[1].annotate('attraction ON', xy=(sw, 0), xytext=(6, 12),
                     textcoords='offset points', fontsize=8.5, color='0.35',
                     rotation=90, va='bottom')

    axes[1].set_xlabel('timestep  ($\\Delta t$ = 1e-3 BD time units per step)')
    axes[1].legend(fontsize=8.5, loc='best')
    fig.tight_layout()
    fig.savefig(out, dpi=170)
    plt.close(fig)
    print(f'-> {out}')


def fig_structure(st_gel, st_eq, out):
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 6.4), sharex=True)
    for src, style in ((st_eq, EQ), (st_gel, GEL)):
        steps = [s['step'] for s in src['series']]
        axes[0].plot(steps, [s['largest_cluster_fraction']
                             for s in src['series']], **style)
        axes[1].plot(steps, [s['mean_coordination']
                             for s in src['series']], **style)

    axes[0].set_ylabel('largest-cluster fraction\n(bond cutoff 2R + 0.1)',
                       fontsize=9.5)
    axes[0].set_ylim(-0.03, 1.05)
    axes[0].axhline(1.0, **GUIDE, label='all 500 particles in one cluster')
    axes[1].set_ylabel('mean coordination number $\\langle Z \\rangle$',
                       fontsize=9.5)
    axes[1].set_xlabel('timestep  ($\\Delta t$ = 1e-3 BD time units per step)')

    sw = st_gel['series'][0]['step']
    for ax in axes:
        ax.axvline(sw, color='0.6', lw=1.1, ls='-.')
        ax.grid(True, alpha=0.25)
        ax.legend(fontsize=8.5, loc='best')

    ffg = st_gel['final_frame']
    axes[0].set_title(
        'BD colloid structure, $\\phi=0.10$, $N=500$, box = '
        f'{st_gel["box_L_in_diameters"]:.1f} diameters\n'
        f'gel final frame {ffg["frame"]} (step {ffg["step"]}): '
        f'LCF = {ffg["largest_cluster_fraction"]:.3f}, '
        f'percolates xyz = {ffg["percolates_xyz"]}', fontsize=10.5)
    fig.tight_layout()
    fig.savefig(out, dpi=170)
    plt.close(fig)
    print(f'-> {out}')


def fig_clusters(st_gel, st_eq, out):
    fig, ax = plt.subplots(figsize=(6.8, 4.9))
    for src, style, off in ((st_eq, EQ, 1.06), (st_gel, GEL, 0.94)):
        sizes = np.asarray(src['cluster_size_distribution_final'])
        vals, counts = np.unique(sizes, return_counts=True)
        ax.bar(vals * off, counts, width=vals * 0.10 + 0.25,
               color=style['color'], alpha=0.75,
               label=f"{style['label']} "
                     f"(step {src['final_frame']['step']}, "
                     f"{src['final_frame']['n_clusters']} clusters)",
               edgecolor='white', linewidth=0.4,
               hatch='//' if style is EQ else None)
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlabel('cluster size  [number of colloids]')
    ax.set_ylabel('number of clusters of that size')
    ax.set_title('Cluster-size distribution at the final frame\n'
                 'bond cutoff = 2R + 0.1 (contact gap), $\\phi=0.10$, $N=500$',
                 fontsize=10.5)
    ax.grid(True, which='both', alpha=0.25)
    ax.legend(fontsize=8.5)
    fig.tight_layout()
    fig.savefig(out, dpi=170)
    plt.close(fig)
    print(f'-> {out}')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--msd', default='outputs/msd.json')
    ap.add_argument('--log-gel', default='outputs/log_gel.json')
    ap.add_argument('--log-eq', default='outputs/log_equilibrium.json')
    ap.add_argument('--struct-gel', default='outputs/structure_gel.json')
    ap.add_argument('--struct-eq', default='outputs/structure_equilibrium.json')
    ap.add_argument('--verdict', default='outputs/verdict.json',
                    help='optional; used for the fig_msd title')
    ap.add_argument('--kT', type=float, default=0.1)
    ap.add_argument('--dt', type=float, default=1e-3)
    ap.add_argument('--figdir', default='figures')
    args = ap.parse_args()

    os.makedirs(args.figdir, exist_ok=True)
    msd = anlib.load(args.msd)
    lg, le = anlib.load(args.log_gel), anlib.load(args.log_eq)
    sg, se = anlib.load(args.struct_gel), anlib.load(args.struct_eq)

    verdict_text = 'pending'
    if os.path.exists(args.verdict):
        v = anlib.load(args.verdict)
        verdict_text = v.get('verdict', 'pending')

    fig_msd(msd, verdict_text, args.dt, f'{args.figdir}/fig_msd.png')
    fig_thermo(lg, le, args.kT, f'{args.figdir}/fig_thermo.png')
    fig_structure(sg, se, f'{args.figdir}/fig_structure.png')
    fig_clusters(sg, se, f'{args.figdir}/fig_clusters.png')

    paths = [f'{args.figdir}/{n}' for n in
             ('fig_msd.png', 'fig_thermo.png', 'fig_structure.png',
              'fig_clusters.png', 'fig_render.png')]
    anlib.dump(dict(analysis='figures', figure_paths=paths,
                    produced_here=paths[:4],
                    produced_by_an_render=paths[4:],
                    style=dict(gel='blue solid',
                               equilibrium='orange dashed')),
               'outputs/figures.json')


if __name__ == '__main__':
    main()
