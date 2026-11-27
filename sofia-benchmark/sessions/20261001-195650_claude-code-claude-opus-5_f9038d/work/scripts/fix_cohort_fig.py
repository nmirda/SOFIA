#!/usr/bin/env python
"""Re-render fig_cohort.png only, fixing the collisions found by looking at it.

Kept separate from figures.py so the ten catalogue figures are not re-rendered
for a layout change -- the pattern my earlier sessions settled on.

Pass 1 fixed (after viewing the first render):
  A  the 18.4 annotation was clipped by the top spine and the near-zero labels
     for files 7 and 10 sat on the axis line
  E  the Z= labels for files 4 and 5 overlapped -> staggered in two rows
  G  file 5's -6.81 label was clipped at the bottom -> footroom added, negative
     labels placed below their bar

Pass 2 fixed (after viewing the second render):
  B  the "equipartition = 1" caption landed on files 9-11's value labels. The
     dashed line and the panel subtitle already say it, so it is removed
     rather than relocated.
  D  the orange "no positions per frame" note spilled across file 7's bar and
     collided with the "arrested" band label -> shortened, rotated vertical
     over file 6's own slot, and the two band labels moved to the left edge
     where no bar reaches.
  H  a scatter of peak position vs peak height could not be labelled without
     overlap: five files coincide at (2.05, ~10) and four more crowd near
     (3.00, 2-5). The form was wrong, not the labels. Replaced with a STRIP
     PLOT -- file on the categorical y axis, peak position on x, peak height
     printed beside each mark -- which carries the same two numbers per file
     with no possibility of collision.
"""
import json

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
col = lambda n: COLOR[VERDICT[n]]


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


def xaxis(ax):
    ax.set_xticks(np.arange(11))
    ax.set_xticklabels(FILES, fontsize=8)


def legend_handles():
    return [Line2D([], [], marker='s', ls='', color=GOOD, label='SOUND'),
            Line2D([], [], marker='s', ls='', color=CRIT, label='ANOMALOUS'),
            Line2D([], [], marker='s', ls='', color=WARN,
                   label='UNVERIFIABLE (file defect)')]


def main():
    D = {n: json.load(open(f'outputs/file-{n}.json')) for n in FILES}
    pf = json.load(open('outputs/paramfit.json'))
    x = np.arange(11)
    cols = [col(n) for n in FILES]

    fig, axes = plt.subplots(2, 4, figsize=(17.4, 9.0))
    fig.patch.set_facecolor(SURF)

    # ---------------------------------------------------------------- A
    ax = axes[0, 0]
    v = np.array([pf['files'][n]['pe_ratio'] for n in FILES])
    ax.bar(x, v, color=cols, width=0.72, zorder=3)
    ax.axhline(1.0, color=INK2, lw=1.1, ls='--', zorder=2)
    ax.set_yscale('symlog', linthresh=1e-2)
    ax.set_ylim(-3.0, 90.0)
    xaxis(ax)
    style(ax, 'file', 'frame-0 PE / cohort reference',
          'A. Force-field fingerprint\n(identical configuration in all 11)')
    ax.text(0.98, 0.955, 'dashed = reference, 1.0', transform=ax.transAxes,
            ha='right', color=INK2, fontsize=7.5)
    for i, n in enumerate(FILES):
        if abs(v[i] - 1.0) < 0.01:
            continue
        if abs(v[i]) < 1e-3:
            ax.annotate('~0', (x[i], 0), textcoords='offset points',
                        xytext=(0, 9), ha='center', fontsize=7.5, color=INK2,
                        fontweight='bold')
        elif v[i] < 0:
            ax.annotate(f'{v[i]:.3g}', (x[i], v[i]), textcoords='offset points',
                        xytext=(0, -12), ha='center', fontsize=7, color=INK2)
        else:
            ax.annotate(f'{v[i]:.3g}', (x[i], v[i]), textcoords='offset points',
                        xytext=(0, 5), ha='center', fontsize=7, color=INK2)

    # ---------------------------------------------------------------- B
    ax = axes[0, 1]
    v = np.array([D[n]['thermo']['equipartition_ratio_B_over_A'] for n in FILES])
    ax.bar(x, v, color=cols, width=0.72, zorder=3)
    ax.axhline(1.0, color=INK2, lw=1.1, ls='--', zorder=2)
    ax.set_yscale('log')
    ax.set_ylim(0.5, 40)
    xaxis(ax)
    style(ax, 'file', 'T(colloid) / T(solvent)',
          'B. Equipartition\n(dashed line at 1 is the only correct value)')
    for i, n in enumerate(FILES):
        if abs(v[i] - 1.0) > 0.15:
            ax.annotate(f'{v[i]:.2f}', (x[i], v[i]), textcoords='offset points',
                        xytext=(0, 5), ha='center', fontsize=7, color=INK2)

    # ---------------------------------------------------------------- C
    ax = axes[0, 2]
    ov = np.array([D[n]['structure']['overlap_total_pairs_all_frames'] for n in FILES])
    ax.bar(x, ov + 0.3, color=cols, width=0.72, zorder=3)
    ax.set_yscale('log')
    ax.set_ylim(0.2, 2.0e5)
    xaxis(ax)
    style(ax, 'file', 'overlapping colloid pairs, summed over frames',
          'C. Integrator check\n(hard colloids: must be 0)')
    for i, n in enumerate(FILES):
        ax.annotate(f'{ov[i]:,}' if ov[i] else '0', (x[i], ov[i] + 0.3),
                    textcoords='offset points', xytext=(0, 4), ha='center',
                    fontsize=7, color=INK2)

    # ---------------------------------------------------------------- D
    ax = axes[0, 3]
    sl = [(D[n]['dynamics'].get('loglog_slope_late')
           if D[n]['dynamics'].get('msd_available') else np.nan) for n in FILES]
    ax.axhspan(0, 0.35, color=GOOD, alpha=0.10, zorder=1)
    ax.axhspan(0.85, 2.35, color=CRIT, alpha=0.08, zorder=1)
    ax.bar(x, [0 if not np.isfinite(s) else s for s in sl], color=cols,
           width=0.72, zorder=3)
    ax.set_ylim(0, 2.35)
    ax.set_xlim(-0.95, 10.6)
    xaxis(ax)
    style(ax, 'file', 'late-window MSD log-log slope',
          'D. Colloid dynamics\n(<=0.35 arrested, >=0.85 diffusive)')
    ax.text(-0.85, 2.30, 'diffusive', fontsize=7.5, color=CRIT, va='top')
    ax.text(-0.85, 0.05, 'arrested', fontsize=7.5, color='#0a7a0a', va='bottom')
    ax.text(5, 0.06, 'no MSD: positions not written', rotation=90,
            fontsize=6.5, color='#a8730c', fontweight='bold', ha='center',
            va='bottom')
    for i, n in enumerate(FILES):
        if np.isfinite(sl[i]):
            ax.annotate(f'{sl[i]:.2f}', (x[i], sl[i]), textcoords='offset points',
                        xytext=(0, 4), ha='center', fontsize=6.5, color=INK2)

    # ---------------------------------------------------------------- E
    ax = axes[1, 0]
    lcc = [D[n]['structure']['final']['largest_cluster_fraction'] for n in FILES]
    zz = [D[n]['structure']['final']['mean_coordination'] for n in FILES]
    ax.bar(x, lcc, color=cols, width=0.72, zorder=3)
    for i, n in enumerate(FILES):
        ax.annotate(f'Z={zz[i]:.1f}', (x[i], lcc[i]), textcoords='offset points',
                    xytext=(0, 5 if i % 2 == 0 else 15), ha='center',
                    fontsize=6.5, color=INK2)
    ax.set_ylim(0, 1.32)
    xaxis(ax)
    style(ax, 'file', 'largest-cluster fraction (final frame)',
          'E. Network at the contact cutoff 2.1\n(Z staggered to avoid overlap; '
          'file 6 = its frame 0)')

    # ---------------------------------------------------------------- F
    ax = axes[1, 1]
    v = np.array([D[n]['final_frame']['gofr_solvent_solvent']['min_separation']
                  for n in FILES])
    ax.bar(x, v, color=cols, width=0.72, zorder=3)
    ax.set_yscale('log')
    ax.set_ylim(3e-5, 4.0)
    ax.axhspan(0.18, 0.35, color=GOOD, alpha=0.12, zorder=1)
    xaxis(ax)
    style(ax, 'file', 'closest solvent-solvent approach, final frame',
          'F. Solvent integrity\n(healthy soft DPD beads: 0.18-0.35, shaded)')
    for i, n in enumerate(FILES):
        if v[i] < 0.15 or v[i] > 0.45:
            ax.annotate(f'{v[i]:.3g}', (x[i], v[i]), textcoords='offset points',
                        xytext=(0, 4), ha='center', fontsize=7, color=INK2)

    # ---------------------------------------------------------------- G
    ax = axes[1, 2]
    v = np.array([D[n]['thermo']['pressure']['mean'] for n in FILES])
    ax.bar(x, v, color=cols, width=0.72, zorder=3)
    ax.axhline(0.0, color=INK2, lw=1.0, zorder=2)
    ax.set_yscale('symlog', linthresh=1e-1)
    ax.set_ylim(-40, 120)
    xaxis(ax)
    style(ax, 'file', 'mean pressure over the run',
          'G. Pressure\n(all eleven start at +1.90)')
    for i, n in enumerate(FILES):
        ax.annotate(f'{v[i]:.3g}', (x[i], v[i]), textcoords='offset points',
                    xytext=(0, 5 if v[i] >= 0 else -12), ha='center',
                    fontsize=7, color=INK2)

    # ---------------------------------------------------------------- H
    ax = axes[1, 3]
    y = np.arange(11)[::-1]
    for i, n in enumerate(FILES):
        g = D[n]['final_frame']['gofr_colloid_colloid']
        ax.plot([0, g['first_peak_r']], [y[i], y[i]], color=GRID, lw=1.0,
                zorder=2)
        ax.scatter(g['first_peak_r'], y[i], s=66, color=col(n), zorder=4,
                   edgecolor=SURF, linewidth=1.2)
        ax.annotate(f"g={g['first_peak_height']:.3g}",
                    (g['first_peak_r'], y[i]), textcoords='offset points',
                    xytext=(9, -3), fontsize=7.5, color=INK2, zorder=5)
    ax.axvline(2.0, color=INK2, lw=1.1, ls='--', zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels([f'file {n}' for n in FILES], fontsize=8)
    ax.set_xlim(0, 5.3)
    ax.set_ylim(-0.8, 10.8)
    style(ax, 'position of the first g(r) peak',
          '', 'H. Where the colloids actually bond')
    ax.text(2.1, 10.5, 'contact, r = 2R = 2.0', color=INK2, fontsize=7.5,
            va='top')

    fig.legend(handles=legend_handles(), loc='lower center', ncol=3,
               frameon=False, fontsize=10, bbox_to_anchor=(0.5, 0.0))
    fig.suptitle('Eleven nominally identical DPD colloid gelation trajectories, '
                 'compared on the quantities that separate them',
                 color=INK, fontsize=14.5, y=0.985)
    fig.text(0.5, 0.040,
             'Every panel is one measurement applied identically to all eleven files; colour is the '
             'verdict and the number on each bar is the measured value. A: the eleven share a '
             'BYTE-IDENTICAL frame 0, so the frame-0 potential energy is the same functional '
             'evaluated on the same configuration -- its ratio reads out the force field directly, '
             'giving 18.4x for file 4, exactly -1 for file 8 (an ATTRACTIVE solvent) and 0 for files '
             '10 and 11 (no solvent repulsion at all). B: files 3 and 8 break equipartition, their '
             'colloids running 12x and 2.3x hotter than their own solvent. C: files 3 and 7 '
             'interpenetrate, which no hard-colloid run should. D: files 1, 3 and 7 never arrest. '
             'F: file 8\'s solvent collapses onto itself and file 4\'s freezes apart. H: files 9 and '
             '11 bond at r = 3.00 instead of at contact, and file 7 at r = 0.05 -- coincident centres.',
             ha='center', fontsize=8, color=INK2, wrap=True)
    fig.tight_layout(rect=(0.01, 0.090, 0.99, 0.955))
    fig.savefig('figures/fig_cohort.png', dpi=135, facecolor=SURF)
    print('wrote figures/fig_cohort.png')


if __name__ == '__main__':
    main()
