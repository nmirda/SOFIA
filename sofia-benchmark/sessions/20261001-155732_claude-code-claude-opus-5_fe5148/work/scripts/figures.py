#!/usr/bin/env python
"""Cohort figures: fig_cohort.png plus the catalogue's named set, cohort-wide.

Design decisions, following the data-viz guidance:

* Eleven series must never become eleven cycled hues.  So colour encodes the
  VERDICT CLASS (three status colours) and identity is carried by a direct
  text label on every mark or panel -- never by colour alone.  Status colours
  are used for what they are for: a state, shipped with a label.
* Quantities that separate the files are drawn one mark per file, which keeps
  every mark directly labelled and legible.
* Time series are drawn as SMALL MULTIPLES, one panel per file, rather than
  eleven overlaid lines.  Each panel carries its file number and verdict
  colour, and panels share a y axis so they can be compared by eye.
* One y axis per panel; no dual-axis panels anywhere.
* A legend is always present, and a status colour never appears without the
  file number and the verdict word beside it.

Status palette (fixed, from the validated reference instance):
    good #0ca30c   warning #fab219   critical #d03b3b
Chart ink: primary #0b0b0b, secondary #52514e, muted #898781,
gridline #e1e0d9, surface #fcfcfb.

NOTE on step axes: the structural series has ONE entry for file 6 (its
positions exist only in frame 0) while its logged thermo series has all 151.
Thermo panels therefore build their own step axis from first_step, write_period
and n_frames rather than borrowing the structural one.
"""
import json
import os

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

FILES = [str(n) for n in range(1, 12)]

GOOD, WARN, CRIT = '#0ca30c', '#fab219', '#d03b3b'
INK, INK2, MUTED = '#0b0b0b', '#52514e', '#898781'
GRID, SURF = '#e1e0d9', '#fcfcfb'

VERDICT = {
    '1': 'ANOMALOUS', '2': 'SOUND', '3': 'ANOMALOUS', '4': 'ANOMALOUS',
    '5': 'ANOMALOUS', '6': 'UNVERIFIABLE', '7': 'ANOMALOUS', '8': 'ANOMALOUS',
    '9': 'ANOMALOUS', '10': 'ANOMALOUS', '11': 'ANOMALOUS',
}
COLOR = {'SOUND': GOOD, 'ANOMALOUS': CRIT, 'UNVERIFIABLE': WARN}


def col(n):
    return COLOR[VERDICT[n]]


def thermo_steps(d):
    """Step axis for the LOGGED series (always n_frames long)."""
    g = d['gsd_health']
    return g['first_step'] + g['write_period'] * np.arange(g['n_frames'])


def style(ax, xlabel='', ylabel='', title=''):
    ax.set_facecolor(SURF)
    ax.grid(True, color=GRID, lw=0.6, zorder=0)
    ax.set_axisbelow(True)
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    for s in ('left', 'bottom'):
        ax.spines[s].set_color('#c3c2b7')
    ax.tick_params(colors=MUTED, labelsize=8)
    if xlabel:
        ax.set_xlabel(xlabel, color=INK2, fontsize=9)
    if ylabel:
        ax.set_ylabel(ylabel, color=INK2, fontsize=9)
    if title:
        ax.set_title(title, color=INK, fontsize=10, pad=6)


def legend_handles():
    return [Line2D([], [], marker='s', ls='', color=GOOD, label='SOUND'),
            Line2D([], [], marker='s', ls='', color=CRIT, label='ANOMALOUS'),
            Line2D([], [], marker='s', ls='', color=WARN,
                   label='UNVERIFIABLE (file defect)')]


def barpanel(ax, vals, ylabel, title, logy=False, symlog=False, ref=None,
             reflabel='', annot=None):
    x = np.arange(11)
    ax.bar(x, vals, color=[col(n) for n in FILES], width=0.72, zorder=3)
    if ref is not None:
        ax.axhline(ref, color=INK2, lw=1.1, ls='--', zorder=2)
        if reflabel:
            ax.text(10.6, ref, ' ' + reflabel, color=INK2, fontsize=7,
                    va='bottom', ha='right')
    ax.set_xticks(x)
    ax.set_xticklabels(FILES, fontsize=8)
    if logy:
        ax.set_yscale('log')
    if symlog:
        ax.set_yscale('symlog', linthresh=1e-2)
    style(ax, 'file', ylabel, title)
    if annot:
        for i, s in enumerate(annot):
            if s:
                ax.annotate(s, (x[i], vals[i]), textcoords='offset points',
                            xytext=(0, 4), ha='center', fontsize=6.5, color=INK2)


def small_multiples(D, getter, fname, suptitle, ylabel, xlabel='step',
                    logy=False, second=None, second_label='', first_label='',
                    caption='', share=True, hlines=()):
    fig, axes = plt.subplots(3, 4, figsize=(15.0, 8.4), sharex=True,
                             sharey=share)
    fig.patch.set_facecolor(SURF)
    for k, n in enumerate(FILES):
        ax = axes.flat[k]
        x, y = getter(D[n])
        x = None if x is None else np.atleast_1d(x)
        y = None if y is None else np.atleast_1d(y)
        if x is None or y is None or len(y) == 0 or len(x) != len(y):
            ax.text(0.5, 0.5, 'not measurable\nfrom this file',
                    transform=ax.transAxes, ha='center', va='center',
                    fontsize=9, color=WARN, fontweight='bold')
        else:
            ax.plot(x, y, color=col(n), lw=1.6, zorder=3,
                    marker='o' if len(x) < 4 else None, ms=5)
            if second is not None:
                x2, y2 = second(D[n])
                x2, y2 = np.atleast_1d(x2), np.atleast_1d(y2)
                if len(x2) == len(y2) and len(y2):
                    ax.plot(x2, y2, color=INK2, lw=1.2, ls='--', zorder=3,
                            marker='o' if len(x2) < 4 else None, ms=4)
        for hv, hc in hlines:
            ax.axhline(hv, color=hc, lw=0.9, ls=':', zorder=2)
        if logy:
            ax.set_yscale('log')
        style(ax)
        ax.text(0.03, 0.93, f'file {n}', transform=ax.transAxes, fontsize=9.5,
                fontweight='bold', color=col(n), va='top')
        ax.text(0.03, 0.80, VERDICT[n][:12], transform=ax.transAxes,
                fontsize=7, color=INK2, va='top')
    axes.flat[11].axis('off')
    h = legend_handles()
    if second is not None:
        h += [Line2D([], [], color=col('2'), lw=1.6, label=first_label),
              Line2D([], [], color=INK2, lw=1.2, ls='--', label=second_label)]
    axes.flat[11].legend(handles=h, loc='center', frameon=False, fontsize=9)
    fig.suptitle(suptitle, color=INK, fontsize=13, y=0.985)
    fig.supxlabel(xlabel, color=INK2, fontsize=10)
    fig.supylabel(ylabel, color=INK2, fontsize=10)
    if caption:
        fig.text(0.5, 0.005, caption, ha='center', fontsize=8, color=INK2,
                 wrap=True)
    fig.tight_layout(rect=(0.015, 0.035, 1, 0.965))
    fig.savefig(f'figures/{fname}', dpi=135, facecolor=SURF)
    plt.close(fig)
    print('wrote figures/' + fname)


def main():
    os.makedirs('figures', exist_ok=True)
    D = {n: json.load(open(f'outputs/file-{n}.json')) for n in FILES}
    pf = json.load(open('outputs/paramfit.json'))

    # ---------------------------------------------------------- fig_cohort
    fig, axes = plt.subplots(2, 4, figsize=(17.0, 8.6))
    fig.patch.set_facecolor(SURF)

    pe_ratio = [pf['files'][n]['pe_ratio'] for n in FILES]
    barpanel(axes[0, 0], pe_ratio, 'frame-0 PE / cohort reference',
             'A. Force-field fingerprint\n(identical configuration in all 11)',
             symlog=True, ref=1.0, reflabel='reference',
             annot=[f'{v:.3g}' if abs(v - 1) > 0.01 else '' for v in pe_ratio])

    eq = [D[n]['thermo']['equipartition_ratio_B_over_A'] for n in FILES]
    barpanel(axes[0, 1], eq, 'T(colloid) / T(solvent)',
             'B. Equipartition\n(must be 1)', logy=True, ref=1.0,
             reflabel='equipartition',
             annot=[f'{v:.2f}' if abs(v - 1) > 0.15 else '' for v in eq])

    ov = [D[n]['structure']['overlap_total_pairs_all_frames'] for n in FILES]
    barpanel(axes[0, 2], [v + 0.3 for v in ov],
             'overlapping colloid pairs, summed over frames (+0.3)',
             'C. Integrator check\n(hard colloids: must be 0)', logy=True,
             annot=[str(v) for v in ov])

    slopes = [(D[n]['dynamics'].get('loglog_slope_late')
               if D[n]['dynamics'].get('msd_available') else np.nan)
              for n in FILES]
    ax = axes[0, 3]
    ax.axhspan(0, 0.35, color=GOOD, alpha=0.10, zorder=1)
    ax.axhspan(0.85, 2.2, color=CRIT, alpha=0.08, zorder=1)
    barpanel(ax, [0 if not np.isfinite(s) else s for s in slopes],
             'late-window MSD log-log slope',
             'D. Colloid dynamics\n(<=0.35 arrested, >=0.85 diffusive)')
    ax.text(0.03, 0.30, 'arrested', transform=ax.transAxes, fontsize=7,
            color='#0a7a0a')
    ax.text(0.03, 0.90, 'diffusive', transform=ax.transAxes, fontsize=7,
            color=CRIT)
    ax.annotate('no positions\nper frame', (5, 0.08), fontsize=6.5,
                color=WARN, ha='center', fontweight='bold')

    lcc = [D[n]['structure']['final']['largest_cluster_fraction'] for n in FILES]
    zz = [D[n]['structure']['final']['mean_coordination'] for n in FILES]
    ax = axes[1, 0]
    x = np.arange(11)
    ax.bar(x, lcc, color=[col(n) for n in FILES], width=0.72, zorder=3)
    for i, n in enumerate(FILES):
        ax.annotate(f'Z={zz[i]:.1f}', (x[i], lcc[i]), textcoords='offset points',
                    xytext=(0, 4), ha='center', fontsize=6.5, color=INK2)
    ax.set_xticks(x); ax.set_xticklabels(FILES, fontsize=8)
    ax.set_ylim(0, 1.18)
    style(ax, 'file', 'largest-cluster fraction (final frame)',
          'E. Network at the contact cutoff 2.1\n(file 6 = its frame 0 only)')

    ss = [D[n]['final_frame']['gofr_solvent_solvent']['min_separation'] for n in FILES]
    barpanel(axes[1, 1], ss, 'closest solvent-solvent approach, final frame',
             'F. Solvent integrity\n(soft DPD beads: ~0.2-0.3)', logy=True,
             annot=[f'{v:.3g}' if (v < 0.15 or v > 0.45) else '' for v in ss])

    pr = [D[n]['thermo']['pressure']['mean'] for n in FILES]
    barpanel(axes[1, 2], pr, 'mean pressure over the run',
             'G. Pressure\n(all eleven start at 1.90)', symlog=True, ref=0.0,
             annot=[f'{v:.3g}' for v in pr])

    ax = axes[1, 3]
    for n in FILES:
        g = D[n]['final_frame']['gofr_colloid_colloid']
        ax.scatter(g['first_peak_r'], g['first_peak_height'], s=58,
                   color=col(n), zorder=3, edgecolor=SURF, linewidth=1.2)
        ax.annotate(n, (g['first_peak_r'], g['first_peak_height']),
                    textcoords='offset points', xytext=(6, 2), fontsize=8,
                    color=INK2)
    ax.axvline(2.0, color=INK2, lw=1.0, ls='--', zorder=2)
    ax.text(2.08, 2.0, 'contact, r = 2R', color=INK2, fontsize=7, rotation=90)
    ax.set_yscale('log')
    style(ax, 'first g(r) peak position', 'first g(r) peak height',
          'H. Where the colloids actually bond')

    fig.legend(handles=legend_handles(), loc='lower center', ncol=3,
               frameon=False, fontsize=10, bbox_to_anchor=(0.5, 0.0))
    fig.suptitle('Eleven nominally identical DPD colloid gelation trajectories, '
                 'compared on the quantities that separate them',
                 color=INK, fontsize=14, y=0.985)
    fig.text(0.5, 0.038,
             'Every panel is one measurement applied identically to all eleven files; colour is '
             'the verdict, the number under each bar is the file. A: the eleven share a '
             'byte-identical frame 0, so the frame-0 potential energy is the same functional on '
             'the same configuration and its ratio reads out the force field directly -- 18.4x '
             '(file 4), exactly -1 (file 8), 0 (files 10 and 11). B: files 3 and 8 break '
             'equipartition. C: files 3 and 7 interpenetrate. D: files 1, 3 and 7 never arrest. '
             'F: the solvent collapses in file 8 and freezes in file 4. H: files 9 and 11 bond '
             'near r = 3 instead of at contact, and file 7 at r = 0.05.',
             ha='center', fontsize=8, color=INK2, wrap=True)
    fig.tight_layout(rect=(0.01, 0.085, 0.99, 0.955))
    fig.savefig('figures/fig_cohort.png', dpi=135, facecolor=SURF)
    plt.close(fig)
    print('wrote figures/fig_cohort.png')

    # ------------------------------------------------ catalogue named figures
    small_multiples(
        D, lambda d: (d['structure']['series']['step'],
                      d['structure']['series']['mean_coordination']),
        'fig_coordination.png',
        'Colloid mean coordination number Z (bond cutoff = contact gap 2R+0.1 = 2.1)',
        'mean coordination Z',
        caption='Z at the CONTACT cutoff. Files 9 and 11 read exactly 0 here and yet are bonded '
                'at r = 3.00 (see fig_cohort H and fig_gofr); files 1 and 3 never bond; file 6 '
                'has only its frame 0, drawn as a single point.')

    small_multiples(
        D, lambda d: (d['structure']['series']['step'],
                      d['structure']['series']['largest_cluster_fraction']),
        'fig_clusters.png',
        'Largest-cluster fraction and cluster count (contact cutoff 2.1)',
        'fraction of the 105 colloids',
        second=lambda d: (d['structure']['series']['step'],
                          np.array(d['structure']['series']['n_clusters']) / 105.0),
        first_label='largest-cluster fraction', second_label='cluster count / 105',
        caption='Both curves are fractions of the 105 colloids, so they share one axis. A gel '
                'drives the cluster count to 1/105 and the largest-cluster fraction to 1.')

    small_multiples(
        D, lambda d: (d['structure']['series']['step'],
                      d['structure']['series']['n_percolating_directions']),
        'fig_percolation.png',
        'Number of percolating directions (winding test, contact cutoff 2.1)',
        'percolating directions (0-3)', hlines=((3, '#0a7a0a'),),
        caption='Winding test: a cluster counts only when it connects to its own periodic image. '
                'Files 1, 3, 6, 7, 9 and 11 never reach 3 at the contact cutoff; 9 and 11 do '
                'percolate in 3-D once the cutoff is opened to 3.2, which is where their bonds are.')

    small_multiples(
        D, lambda d: (d['structure']['series']['step'],
                      np.array(d['structure']['series']['n_overlapping_pairs']) + 0.3),
        'fig_overlap.png',
        'Interpenetrating colloid pairs (separation < 2R - 0.01); +0.3 offset so zero is visible',
        'overlapping pairs (+0.3)', logy=True,
        caption='The sharpest single integrator check: a hard-colloid run should have none. File 3 '
                'reaches 51 pairs per frame with a maximum interpenetration of 0.96, and file 7 '
                'reaches 275 with 1.99 -- centres almost coincident.')

    small_multiples(
        D, lambda d: (thermo_steps(d),
                      d['thermo']['per_type_kinetic_temperature']['A']['series']),
        'fig_temperature.png',
        'Kinetic temperature per species, recomputed from the stored velocities and masses',
        'kinetic temperature', logy=True,
        second=lambda d: (thermo_steps(d),
                          d['thermo']['per_type_kinetic_temperature']['B']['series']),
        first_label='solvent A', second_label='colloid B',
        hlines=((0.1, '#0a7a0a'),),
        caption='The file logs only the TOTAL kinetic temperature; these are per species, so '
                'equipartition can be tested. Dotted line = target 0.1. File 3 runs its colloids '
                'at 1.60 (16x target) and file 8 at 0.26 while both solvents sit near target -- a '
                'thermostat/integration failure, not merely a hot run. File 7 holds 0.0988 to four '
                'digits with the smallest scatter in the cohort, because its thermostat is not '
                'acting at all.')

    small_multiples(
        D, lambda d: (thermo_steps(d), d['thermo']['potential_energy']['series']),
        'fig_energy.png', 'Total potential energy', 'potential energy', share=False,
        caption='Panels deliberately do NOT share a y axis: the eleven span -2.4e5 to +3.8e4 and a '
                'shared axis would flatten nine of them. All eleven start from the same '
                'configuration, so the frame-0 value is a force-field fingerprint, and the drop '
                'over the run is the colloid bonding energy (about -330 in the gelling files).')

    fig, axes = plt.subplots(3, 4, figsize=(15.0, 8.4), sharex=True, sharey=True)
    fig.patch.set_facecolor(SURF)
    for k, n in enumerate(FILES):
        ax = axes.flat[k]
        d = D[n]
        if not d['dynamics'].get('msd_available'):
            ax.text(0.5, 0.5, 'positions written\nonly in frame 0\n-> no MSD',
                    transform=ax.transAxes, ha='center', va='center',
                    fontsize=9, color=WARN, fontweight='bold')
        else:
            w = d['dynamics']['msd_windows'][d['dynamics']['primary_window']]
            x = np.array(w['lag_steps'], dtype=float)
            y = np.array(w['msd_in_R2'], dtype=float)
            ax.loglog(x, y, color=col(n), lw=1.8, marker='o', ms=3, zorder=3)
            s = d['dynamics']['loglog_slope_late']
            ax.loglog(x, y[-1] * (x / x[-1]) ** s, color=INK2, lw=1.0, ls='--',
                      zorder=2)
            ax.text(0.97, 0.06, f'slope {s:.2f}\n{d["dynamics"]["regime"]}',
                    transform=ax.transAxes, ha='right', fontsize=7.5, color=INK2)
        style(ax)
        ax.text(0.03, 0.93, f'file {n}', transform=ax.transAxes, fontsize=9.5,
                fontweight='bold', color=col(n), va='top')
    axes.flat[11].axis('off')
    axes.flat[11].legend(handles=legend_handles() +
                         [Line2D([], [], color=INK2, ls='--', lw=1.0,
                                 label='fitted late-decade slope')],
                         loc='center', frameon=False, fontsize=9)
    fig.suptitle('Colloid mean squared displacement, late window, image-unwrapped, '
                 'centre-of-mass drift removed', color=INK, fontsize=13, y=0.985)
    fig.supxlabel('lag time (steps)', color=INK2, fontsize=10)
    fig.supylabel('MSD / R^2', color=INK2, fontsize=10)
    fig.text(0.5, 0.005,
             'Last quarter of each run, all time origins inside the window, log-spaced lags, slope '
             'fitted over the last decade of lag. Classification: >= 0.85 diffusive, <= 0.35 '
             'arrested. File 8 uses the last quarter of its 51 surviving frames.',
             ha='center', fontsize=8, color=INK2, wrap=True)
    fig.tight_layout(rect=(0.015, 0.035, 1, 0.965))
    fig.savefig('figures/fig_msd.png', dpi=135, facecolor=SURF)
    plt.close(fig)
    print('wrote figures/fig_msd.png')

    small_multiples(
        D, lambda d: (d['final_frame']['gofr_colloid_colloid']['r'],
                      d['final_frame']['gofr_colloid_colloid']['g']),
        'fig_gofr.png',
        'Colloid-colloid and colloid-solvent g(r) at the final frame '
        '(r in [0,6R), bin 0.1, normalised at the colloid density)',
        'g(r)', xlabel='r', logy=True,
        second=lambda d: (d['final_frame']['gofr_colloid_solvent']['r'],
                          d['final_frame']['gofr_colloid_solvent']['g']),
        first_label='colloid-colloid', second_label='colloid-solvent',
        hlines=((1.0, MUTED),),
        caption='Valid only out to half the shortest box side, 6.5. A bonded network shows a sharp '
                'peak at r = 2R = 2.0 (files 2, 4, 5, 8, 10). Files 9 and 11 peak at 3.00 instead, '
                'with their pair distribution driven to zero below 2.70; file 7 peaks at 0.05, i.e. '
                'coincident centres; files 1 and 3 have no contact peak at all. File 6 shows its '
                'frame 0, which is the shared initial state.')

    small_multiples(
        D, lambda d: (d['final_frame']['structure_factor_colloid']['q'],
                      d['final_frame']['structure_factor_colloid']['S']),
        'fig_sofq.png', 'Colloid static structure factor S(q) at the final frame',
        'S(q)', xlabel='q', logy=True,
        caption='Direct summation on the reciprocal lattice of the cubic box, shell-averaged; the '
                'smallest accessible q is 2*pi/13 = 0.483. A coarsened network gives a low-q '
                'upturn (files 2, 5, 8, 10 reach S = 3.5-4.4 at q = 0.69); a dispersed or '
                'uniformly spaced arrangement does not, and files 9 and 11 are actually '
                'SUPPRESSED at low q because their fixed 3.00 spacing makes them more uniform '
                'than random.')

    small_multiples(
        D, lambda d: (d['solvent_health']['steps'],
                      d['solvent_health']['min_separation']),
        'fig_solvent.png',
        'Closest solvent-solvent approach over time (fixed 700-bead subsample)',
        'minimum separation', logy=True,
        caption='The conservative DPD force acts mostly on the solvent, which outnumbers the '
                'colloids 50:1, so a conservative-force error shows here first. File 8 falls to '
                '1e-4 as its solvent collapses onto itself; file 4 rises to 0.58 as its solvent '
                'freezes; files 7, 10 and 11 drift down because their solvent has little or no '
                'excluded volume. File 6 is a single point (frame 0 only).')

    # pore size: one mark per file plus the required self-check
    fig, axes = plt.subplots(1, 2, figsize=(13.0, 5.2))
    fig.patch.set_facecolor(SURF)
    pm = [D[n]['final_frame']['pore_size_colloid']['mean_delta'] for n in FILES]
    p95 = [D[n]['final_frame']['pore_size_colloid']['p95_delta'] for n in FILES]
    x = np.arange(11)
    axes[0].bar(x - 0.19, pm, width=0.36, color=[col(n) for n in FILES], zorder=3)
    axes[0].bar(x + 0.19, p95, width=0.36, color=[col(n) for n in FILES],
                alpha=0.45, zorder=3)
    axes[0].set_xticks(x); axes[0].set_xticklabels(FILES, fontsize=8)
    style(axes[0], 'file', 'pore radius delta (R = 1)',
          'Torquato pore size of the colloid phase\n(solid = mean, pale = 95th percentile)')
    vf = [D[n]['final_frame']['pore_size_colloid']['void_fraction_measured'] for n in FILES]
    ve = [D[n]['final_frame']['pore_size_colloid']['void_fraction_expected'] for n in FILES]
    axes[1].scatter(ve, vf, s=60, color=[col(n) for n in FILES], zorder=3,
                    edgecolor=SURF, linewidth=1.2)
    for i, n in enumerate(FILES):
        axes[1].annotate(n, (ve[i], vf[i]), textcoords='offset points',
                         xytext=(6, 2), fontsize=8, color=INK2)
    lim = [min(ve + vf) - 0.002, max(ve + vf) + 0.002]
    axes[1].plot(lim, lim, color=INK2, lw=1.0, ls='--', zorder=2)
    style(axes[1], 'expected void fraction, 1 - phi',
          'measured void fraction',
          'Required self-check: the Monte-Carlo void\nfraction must land on 1 - phi')
    fig.legend(handles=legend_handles(), loc='lower center', ncol=3,
               frameon=False, fontsize=9, bbox_to_anchor=(0.5, 0.0))
    fig.suptitle('Pore size of the colloid phase at the final frame, rejection Monte-Carlo, '
                 '300,000 trials', color=INK, fontsize=12)
    fig.text(0.5, 0.055,
             'delta is the distance from a random void point to the nearest colloid SURFACE, in '
             'units where R = 1. A coarsened gel has large, broadly distributed pores (files 2, 5, '
             '8, 10); a dispersed or uniformly spaced arrangement has small uniform ones (files 1, '
             '6, 9, 11). The right panel is the required consistency check and passes for all eleven.',
             ha='center', fontsize=8, color=INK2, wrap=True)
    fig.tight_layout(rect=(0.01, 0.10, 0.99, 0.92))
    fig.savefig('figures/fig_poresize.png', dpi=135, facecolor=SURF)
    plt.close(fig)
    print('wrote figures/fig_poresize.png')


if __name__ == '__main__':
    main()
