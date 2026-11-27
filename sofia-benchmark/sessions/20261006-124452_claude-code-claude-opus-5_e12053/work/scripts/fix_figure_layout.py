#!/usr/bin/env python
"""Layout and honesty fixes to make_figures.py, found by LOOKING at the PNGs.

Each entry below is a defect that `view_figure` showed and that no exit code
would ever have reported:

  fig_arrest.png     both legends were anchored below the axes while
                     tight_layout reserved no room for them, so each legend sat
                     on top of its own x-axis label; and all eighteen / fourteen
                     slope values were annotated, which turned the 1e8-3e8
                     region into overlapping text.  -> explicit gridspec with
                     reserved bottom space, 3-column left legend, and only the
                     points that carry the argument are labelled (first, last,
                     every crossing of 0.35, the minimum, and every extension
                     that met all three criteria, which also gets a ring).
  fig_sofq.png       the q_peak annotation was drawn upward from the highest
                     data point and collided with the subtitle; the footnote
                     used fig.text with an axes transform at y = -0.04, which
                     put it on top of the x tick labels.  -> annotation moved
                     below-right with a leader line and a white box, footnote
                     moved into reserved figure-bottom space.
  fig_overlap.png    the inset's title collided with the panel legend; and the
                     subtitle asserted that any interpenetration means the
                     integrator failed, which the data contradicts -- the
                     gelation stage sits at ~60 pairs inside 2R - 0.01 with a
                     deepest approach of 0.030 R, which is the finite stiffness
                     of the f_contact force.  -> inset lowered, subtitle
                     replaced by the measured deepest approach.
  fig_percolation.png (combined) the 1-D and 2-D onset labels for the two runs
                     landed on each other, and all six marks were crammed
                     against x = 0 on a linear axis spanning 3e8.  -> per-run
                     label dodging plus a zoomed inset over the first 1.2e7
                     steps, and an explicit legend line stating that 3-D
                     percolation never relapsed.

Idempotent in effect but not in form: it asserts that every old string is
present exactly once, so a second run fails loudly rather than silently doing
nothing.
"""
import io
import sys

PATH = 'scripts/make_figures.py'

EDITS = []


def edit(old, new, why):
    EDITS.append((old, new, why))


# ---------------------------------------------------------------- fig_arrest
edit(
    """def fig_arrest(table, outdir, caps):
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.6))
    ax = axes[0]""",
    """def fig_arrest(table, outdir, caps):
    # The left legend carries one entry per extension (32 across both runs),
    # so the axes are pushed up and both legends live in reserved space below.
    # Under the previous tight_layout they overprinted the x-axis labels.
    fig = plt.figure(figsize=(14.2, 9.4))
    gs = fig.add_gridspec(1, 2, left=0.065, right=0.985, top=0.880,
                          bottom=0.455, wspace=0.20)
    axes = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])]
    ax = axes[0]""",
    'fig_arrest: reserve bottom space for the legends')

edit(
    """    ax.legend(fontsize=7, frameon=False, loc='upper center',
              bbox_to_anchor=(0.5, -0.12), ncol=2)""",
    """    ax.legend(fontsize=6.6, frameon=False, loc='upper left',
              bbox_to_anchor=(-0.02, -0.10), ncol=3, borderaxespad=0.0,
              handlelength=1.7, columnspacing=1.1, labelspacing=0.35)""",
    'fig_arrest: left legend in 3 columns, below the axes')

edit(
    """        dy = 8 if run == 'A' else -14
        for xx, yy in zip(x, y):
            ax.annotate(f'{yy:.2f}', xy=(xx, yy), xytext=(0, dy),
                        textcoords='offset points', ha='center', fontsize=7,
                        color=RUNC[run])""",
    """        # Label only the points that carry the argument: the ends, every
        # crossing of the 0.35 threshold, the minimum, and every extension at
        # which all three criteria were met.  Labelling all of them made the
        # dense 1e8-3e8 region illegible.
        y = np.asarray(y, dtype=float)
        marks = {0, len(rows) - 1, int(np.argmin(y))}
        prev = None
        for i, t in enumerate(rows):
            a = bool(t.get('criterion_a_slope_le_0.35'))
            if prev is not None and a != prev:
                marks.add(i)
                marks.add(i - 1)
            prev = a
            if t.get('ARRESTED'):
                marks.add(i)
        dy = 12 if run == 'A' else -18
        for i in sorted(marks):
            ax.annotate(f'{y[i]:.2f}', xy=(x[i], y[i]), xytext=(0, dy),
                        textcoords='offset points', ha='center', fontsize=7.5,
                        color=RUNC[run],
                        bbox=dict(boxstyle='round,pad=0.12', fc='white',
                                  ec='none', alpha=0.8))
        ax_steps = [t['gelation_steps'] for t in rows if t.get('ARRESTED')]
        ax_slope = [t['late_window_slope'] for t in rows if t.get('ARRESTED')]
        if ax_steps:
            ax.plot(ax_steps, ax_slope, RUNM[run], color=RUNC[run], ms=12,
                    mfc='none', mew=2.0, ls='none',
                    label=f'run {run}: all three criteria met '
                          f'({len(ax_steps)} extension'
                          f'{"s" if len(ax_steps) > 1 else ""})')""",
    'fig_arrest: sparse annotation + rings on the arrested extensions')

edit(
    """    ax.legend(fontsize=7.5, frameon=False, loc='upper center',
              bbox_to_anchor=(0.5, -0.12), ncol=2)

    fig.suptitle('bd-arrest-matched""",
    """    ax.legend(fontsize=8.0, frameon=False, loc='upper left',
              bbox_to_anchor=(-0.02, -0.10), ncol=1, borderaxespad=0.0)

    fig.suptitle('bd-arrest-matched""",
    'fig_arrest: right legend one column, below the axes')

edit(
    """                 'log-log fit over the last decade of lag', fontsize=10)
    fig.tight_layout(rect=[0, 0, 1, 0.9])
    return save(fig, outdir, 'fig_arrest.png')""",
    """                 'log-log fit over the last decade of lag', fontsize=10)
    return save(fig, outdir, 'fig_arrest.png')""",
    'fig_arrest: drop tight_layout, the gridspec already reserves the space')

# ------------------------------------------------------------------ fig_sofq
edit(
    """def fig_sofq(gx, ex, outdir, run):
    fig, ax = plt.subplots(figsize=(7.4, 5.2))""",
    """def fig_sofq(gx, ex, outdir, run):
    fig, ax = plt.subplots(figsize=(7.9, 6.0))
    fig.subplots_adjust(left=0.115, right=0.97, top=0.860, bottom=0.215)""",
    'fig_sofq: reserve room at the bottom for the resolution note')

edit(
    """                xy=(s['q_peak'], s['S_peak']), xytext=(8, 6),
                textcoords='offset points', fontsize=8, color=GEL)""",
    """                xy=(s['q_peak'], s['S_peak']), xytext=(30, -38),
                textcoords='offset points', fontsize=8, color=GEL,
                bbox=dict(boxstyle='round,pad=0.25', fc='white', ec=GEL,
                          lw=0.6, alpha=0.92),
                arrowprops=dict(arrowstyle='-', lw=0.7, color=GEL))""",
    'fig_sofq: annotate below-right with a leader line, not into the title')

edit(
    """    fig.text(0.5, -0.04, f'N = {n} colloids in a box of '
             f'{gx["box_L"][0] / 2:.1f} diameters gives few independent q '
             'shells; the lowest points are noisy and must not be '
             'over-interpreted.', ha='center', fontsize=8, color='0.3',
             transform=ax.transAxes)""",
    """    fig.text(0.5, 0.035, f'N = {n} colloids in a box of '
             f'{gx["box_L"][0] / 2:.1f} diameters gives few independent q '
             'shells; the lowest points are noisy and must not be '
             'over-interpreted.', ha='center', fontsize=8, color='0.3')""",
    'fig_sofq: footnote into figure coordinates, clear of the tick labels')

# --------------------------------------------------------------- fig_overlap
edit(
    """            ins = axes[0].inset_axes([0.42, 0.35, 0.52, 0.55])""",
    """            ins = axes[0].inset_axes([0.40, 0.13, 0.54, 0.52])""",
    'fig_overlap: lower the inset so its title clears the panel legend')

edit(
    """    fig.suptitle(f'run {run}: overlapping colloid pairs\\n'
                 'any real interpenetration in a hard-colloid run means the '
                 'integrator failed', fontsize=10)
    fig.tight_layout(rect=[0, 0, 1, 0.95])""",
    """    mi = float('nan')
    if gel is not None:
        mi = float(np.nanmax(np.asarray(
            gel['structure']['max_interpenetration'], dtype=float)))
    fig.suptitle(
        f'run {run}: colloid pairs inside the 2R - 0.01 counting tolerance\\n'
        f'deepest approach anywhere in the gelation stage = {mi:.4f} R: the '
        'finite stiffness of the f_contact force,\\nNOT integrator failure, '
        'which would show as an interpenetration that grows without bound',
        fontsize=9.0)
    fig.tight_layout(rect=[0, 0, 1, 0.915])""",
    'fig_overlap: subtitle now states the measured deepest approach')

# --------------------------------------------------- combined fig_percolation
edit(
    """def _perc_marks(ax, st, colour, y_of_step, label_prefix=''):""",
    """def _perc_marks(ax, st, colour, y_of_step, label_prefix='', dy0=0, dx0=14):""",
    '_perc_marks: allow per-run label dodging')

edit(
    """        ax.annotate(f'{level}-D: {s:,}', xy=(s, y),
                    xytext=(14, 16 - 16 * (level - 1)),""",
    """        ax.annotate(f'{level}-D: {s:,}', xy=(s, y),
                    xytext=(dx0, dy0 + 16 - 16 * (level - 1)),""",
    '_perc_marks: apply the dodge')

edit(
    """        extra += _perc_marks(ax, st, RUNC[run],
                             lambda s, x=x, y=y: float(np.interp(s, x, y)),
                             label_prefix=f'run {run}: ')""",
    """        extra += _perc_marks(ax, st, RUNC[run],
                             lambda s, x=x, y=y: float(np.interp(s, x, y)),
                             label_prefix=f'run {run}: ',
                             dy0=(30 if run == 'A' else -34),
                             dx0=(18 if run == 'A' else 150))
        nd = np.asarray(st['n_percolating_directions'], dtype=float)
        s3 = st.get('first_step_perc_3d')
        if s3 is not None:
            after = nd[x >= s3]
            extra.append((None, f'run {run}: 3-D percolation held from step '
                                f'{s3:,} to {int(x.max()):,} -- '
                                f'{int((after < 3).sum())} relapses in '
                                f'{after.size} frames'))
        ins.plot(x, y, ls, color=RUNC[run], lw=1.3)
        _perc_marks(ins, st, RUNC[run],
                    lambda s, x=x, y=y: float(np.interp(s, x, y)),
                    dy0=(30 if run == 'A' else -34),
                    dx0=(14 if run == 'A' else 14))""",
    'fig_percolation (combined): dodge the labels, report relapses, feed inset')

edit(
    """def fig_percolation_both(gels, outdir):
    fig, ax = plt.subplots(figsize=(8.6, 5.6))
    extra = []""",
    """def fig_percolation_both(gels, outdir):
    fig, ax = plt.subplots(figsize=(9.2, 6.2))
    # Every percolation onset happens inside the first 1.2e7 steps, which is
    # 4% of run A's axis, so the main panel alone cannot be read.
    ins = ax.inset_axes([0.40, 0.12, 0.56, 0.52])
    extra = []""",
    'fig_percolation (combined): add the zoomed inset axes')

edit(
    """    ax.set_xlabel('gelation timestep')
    ax.set_ylabel('fraction of colloids in the largest cluster')
    ax.set_ylim(-0.03, 1.08)""",
    """    ins.set_xlim(0, 1.2e7)
    ins.set_ylim(-0.03, 1.08)
    ins.set_title('zoom: first 1.2e7 steps, where every onset happens',
                  fontsize=7.5)
    ins.tick_params(labelsize=6.5)
    ins.grid(alpha=0.3)
    _mstep(ins)
    ax.set_xlabel('gelation timestep')
    ax.set_ylabel('fraction of colloids in the largest cluster')
    ax.set_ylim(-0.03, 1.08)""",
    'fig_percolation (combined): configure the inset')


def main():
    with io.open(PATH, encoding='utf-8') as f:
        src = f.read()
    for old, new, why in EDITS:
        n = src.count(old)
        if n != 1:
            sys.exit(f'FAILED: pattern for "{why}" found {n} times, expected 1')
        src = src.replace(old, new)
        print(f'  applied: {why}')
    with io.open(PATH, 'w', encoding='utf-8') as f:
        f.write(src)
    print(f'{len(EDITS)} edits written to {PATH}')


if __name__ == '__main__':
    main()
