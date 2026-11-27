#!/usr/bin/env python
"""Second look-and-fix pass over make_figures.py.

Round one cleared the worst collisions; viewing the result showed four more:

  fig_arrest.png      the 3-column left legend's top row still sat on the
                      x-axis label, and run A's labels at 2.5e8-3e8 printed
                      "0.21" twice on top of each other.  -> bigger gap below
                      both axes, and a de-duplication pass that drops a label
                      whose kept neighbour is within 0.06 decades in x and 0.06
                      in slope.
  fig_percolation.png (combined) with the zoomed inset in place the main
                      panel's six onset labels were pure clutter -- two were
                      hidden behind the inset -- while the same labels are
                      readable inside the inset.  -> rings only on the main
                      axes, labels only in the inset, with the inset's run-A
                      label pointing down so it clears the inset title.
  fig_sofq.png        the subtitle read "rising towards q_min" for BOTH runs,
                      taken from the analysis script's low_q_behaviour string,
                      which only tests the sign of the low-q slope.  It is
                      wrong for run B, whose S(q) peaks at q = 0.280 and is
                      lower at q_min -- the peak is bracketed.  -> the wording
                      is now derived from whether the lowest q shell IS the
                      maximum, which is the thing that decides whether the
                      heterogeneity length was measured or merely bounded.
  fig_overlap.png     the gelation panel's legend sat on a spike in the trace.
                      -> semi-opaque legend frame.
"""
import io
import sys

PATH = 'scripts/make_figures.py'
EDITS = []


def edit(old, new, why):
    EDITS.append((old, new, why))


# ---------------------------------------------------------------- fig_arrest
edit(
    """    ax.legend(fontsize=6.6, frameon=False, loc='upper left',
              bbox_to_anchor=(-0.02, -0.10), ncol=3, borderaxespad=0.0,
              handlelength=1.7, columnspacing=1.1, labelspacing=0.35)""",
    """    ax.legend(fontsize=6.6, frameon=False, loc='upper left',
              bbox_to_anchor=(-0.02, -0.175), ncol=3, borderaxespad=0.0,
              handlelength=1.7, columnspacing=1.1, labelspacing=0.35)""",
    'fig_arrest: drop the left legend clear of the x-axis label')

edit(
    """    ax.legend(fontsize=8.0, frameon=False, loc='upper left',
              bbox_to_anchor=(-0.02, -0.10), ncol=1, borderaxespad=0.0)""",
    """    ax.legend(fontsize=8.0, frameon=False, loc='upper left',
              bbox_to_anchor=(-0.02, -0.175), ncol=1, borderaxespad=0.0)""",
    'fig_arrest: drop the right legend clear of the x-axis label')

edit(
    """        y = np.asarray(y, dtype=float)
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
        for i in sorted(marks):""",
    """        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float)
        marks = {0, len(rows) - 1}
        prev = None
        first_arrested = None
        for i, t in enumerate(rows):
            a = bool(t.get('criterion_a_slope_le_0.35'))
            if prev is not None and a != prev:
                marks.add(i)
            prev = a
            if first_arrested is None and t.get('ARRESTED'):
                first_arrested = i
        if first_arrested is not None:
            marks.add(first_arrested)
        # The last extensions sit a hair apart on a log x axis and several
        # share a slope to two decimals, so identical labels printed on top of
        # each other.  Keep the first of any such pair.
        kept = []
        for i in sorted(marks):
            if kept and abs(np.log10(x[i] / x[kept[-1]])) < 0.06 \\
                    and abs(y[i] - y[kept[-1]]) < 0.06:
                continue
            kept.append(i)
        marks = kept
        dy = 12 if run == 'A' else -18
        for i in marks:""",
    'fig_arrest: fewer labels, and de-duplicate the crowded ones')

# --------------------------------------------------------------- _perc_marks
edit(
    """def _perc_marks(ax, st, colour, y_of_step, label_prefix='', dy0=0, dx0=14):""",
    """def _perc_marks(ax, st, colour, y_of_step, label_prefix='', dy0=0, dx0=14,
                annotate=True):""",
    '_perc_marks: make the text labels optional')

edit(
    """        ax.annotate(f'{level}-D: {s:,}', xy=(s, y),
                    xytext=(dx0, dy0 + 16 - 16 * (level - 1)),
                    textcoords='offset points', fontsize=7.5, color=colour,
                    arrowprops=dict(arrowstyle='-', lw=0.5, color=colour,
                                    shrinkA=0, shrinkB=0.5 * ms + 1))""",
    """        if annotate:
            ax.annotate(f'{level}-D: {s:,}', xy=(s, y),
                        xytext=(dx0, dy0 + 16 - 16 * (level - 1)),
                        textcoords='offset points', fontsize=7.5,
                        color=colour,
                        arrowprops=dict(arrowstyle='-', lw=0.5, color=colour,
                                        shrinkA=0, shrinkB=0.5 * ms + 1))""",
    '_perc_marks: honour the flag')

edit(
    """                             label_prefix=f'run {run}: ',
                             dy0=(30 if run == 'A' else -34),
                             dx0=(18 if run == 'A' else 150))""",
    """                             label_prefix=f'run {run}: ',
                             annotate=False)""",
    'fig_percolation (combined): rings only on the main axes')

edit(
    """        _perc_marks(ins, st, RUNC[run],
                    lambda s, x=x, y=y: float(np.interp(s, x, y)),
                    dy0=(30 if run == 'A' else -34),
                    dx0=(14 if run == 'A' else 14))""",
    """        _perc_marks(ins, st, RUNC[run],
                    lambda s, x=x, y=y: float(np.interp(s, x, y)),
                    dy0=(-46 if run == 'A' else 20),
                    dx0=(20 if run == 'A' else 16))""",
    'fig_percolation (combined): dodge the inset labels clear of its title')

# ------------------------------------------------------------------ fig_sofq
edit(
    """    ax.set_title(f'run {run}: static structure factor, final frame\\n'
                 f'S($q_{{min}}$) = {s["S_at_q_min"]:.2f}, low-q log-log slope '
                 f'= {s["low_q_loglog_slope"]:.2f} -> {s["low_q_behaviour"]}',
                 fontsize=9.5)""",
    """    # struct_extras' low_q_behaviour string only tests the sign of the
    # low-q slope and so reads "rising towards q_min" for both runs.  That is
    # wrong for run B, which peaks at q = 0.280 and is LOWER at q_min.  What
    # decides whether the heterogeneity length was measured at all is whether
    # the lowest accessible q shell is itself the maximum.
    qs = np.asarray(s['q'], dtype=float)
    Ss = np.asarray(s['S'], dtype=float)
    i0 = int(np.argmin(qs))
    if Ss[i0] < 0.999 * float(s['S_peak']):
        beh = ('S(q) turns over inside the accessible window: the peak is '
               'BRACKETED, so the heterogeneity length is measured')
    else:
        beh = ('the lowest accessible q shell IS the maximum: the peak is NOT '
               'bracketed, so the length is only bounded from below')
    ax.set_title(f'run {run}: static structure factor, final frame\\n'
                 f'S($q_{{min}}$) = {s["S_at_q_min"]:.2f},  S(peak) = '
                 f'{s["S_peak"]:.2f},  low-q log-log slope = '
                 f'{s["low_q_loglog_slope"]:.2f}\\n{beh}', fontsize=9.0)""",
    'fig_sofq: say whether the heterogeneity peak is bracketed, from the data')

# --------------------------------------------------------------- fig_overlap
edit(
    """        ax.legend(fontsize=8.5, frameon=False, loc='upper right')""",
    """        ax.legend(fontsize=8.5, frameon=True, framealpha=0.88,
                  edgecolor='0.8', loc='upper right')""",
    'fig_overlap: opaque legend frame so it reads over the trace')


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
