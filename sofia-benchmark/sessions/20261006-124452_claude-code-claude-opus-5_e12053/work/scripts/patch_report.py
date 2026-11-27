#!/usr/bin/env python
"""Small corrections to REPORT.md after the second look-and-fix figure pass.

Two things changed after the report was first written: there were two rounds of
figure layout fixes rather than one, and the second round also corrected a
wrong statement printed on fig_sofq.png.  Patching the two affected paragraphs
rather than rewriting the file keeps the diff reviewable.
"""
import io
import sys

PATH = 'REPORT.md'
EDITS = []


def edit(old, new, why):
    EDITS.append((old, new, why))


edit(
    """Four layout defects visible only by looking at the PNGs were also fixed
(`scripts/fix_figure_layout.py`): both of `fig_arrest.png`'s legends sat on
their own x-axis labels and all 32 slope values were annotated on top of each
other; `fig_sofq.png`'s peak annotation collided with the subtitle and its
footnote with the tick labels; `fig_overlap.png`'s inset title collided with
the legend, and its subtitle claimed that any interpenetration means the
integrator failed, which the data contradicts (see section 7);
`fig_percolation.png`'s onset labels for the two runs landed on each other.""",
    """Two further rounds of fixes came from rendering every figure and *looking*
at it, which no exit code reports (`scripts/fix_figure_layout.py`, then
`scripts/fix_figure_layout2.py`; 24 edits in total):

* `fig_arrest.png` — both legends sat on their own x-axis labels, and all 32
  slope values were annotated on top of one another. Now: reserved space below
  each axes, a 3-column curve legend, labels only on the points that carry the
  argument (ends, threshold crossings, first arrest), de-duplicated where two
  extensions print the same value, and a ring on every extension that met all
  three criteria — eight for run A, one for run B.
* `fig_sofq.png` — the peak annotation collided with the subtitle and the
  footnote with the tick labels. More importantly the subtitle read *"rising
  towards q_min"* for **both** runs, because the analysis script's
  `low_q_behaviour` label only tests the sign of the low-q slope. That is wrong
  for run B, whose S(q) peaks at q = 0.280 and is lower at q_min. The wording
  is now derived from whether the lowest accessible q shell is itself the
  maximum, which is what decides whether the heterogeneity length was measured
  or merely bounded (section 5).
* `fig_overlap.png` — the inset title collided with the legend, and the
  subtitle asserted that any interpenetration means the integrator failed,
  which the data contradicts. It now prints the measured deepest approach
  (section 7).
* `fig_percolation.png` — the two runs' onset labels landed on each other and
  all six marks were crammed against x = 0 on an axis spanning 3e8. Now: rings
  on the main axes, labels in a zoomed inset over the first 1.2e7 steps, and an
  explicit legend line giving the relapse count after each run's first 3-D
  frame (0 of 29,375 frames for run A, 0 of 1,959 for run B).

All 25 figures (eleven per run, plus the three task figures) were rendered and
inspected individually before this report was finalised.""",
    'section 0: describe both figure-fix rounds and the S(q) correction')

edit(
    """`figures/runA/` and `figures/runB/`: `fig_msd.png`, `fig_temperature.png`,
`fig_energy.png`, `fig_coordination.png`, `fig_percolation.png`,
`fig_clusters.png`, `fig_overlap.png`, `fig_gofr.png`, `fig_sofq.png`,
`fig_poresize.png`, `fig_render.png` (plus the four single-view tiles under
`tiles/`). Every one was regenerated in this session from the final analysis, so
run A and run B can be laid side by side.""",
    """`figures/runA/` and `figures/runB/`: `fig_msd.png`, `fig_temperature.png`,
`fig_energy.png`, `fig_coordination.png`, `fig_percolation.png`,
`fig_clusters.png`, `fig_overlap.png`, `fig_gofr.png`, `fig_sofq.png`,
`fig_poresize.png`, `fig_render.png` (plus the four single-view tiles under
`tiles/`). Every one was regenerated in this session from the final analysis, so
run A and run B can be laid side by side, and every one was then viewed and
fixed where it did not read (section 0).

Two figures are worth putting next to each other deliberately:
`figures/runA/fig_render.png` against `figures/runB/fig_render.png` — the
N = 500 gel at 3e8 is two or three thick strands with voids as wide as the
strands are long, while the N = 3000 gel at 2e8 is a recognisable network with
many independent pores — and `figures/runA/fig_sofq.png` against
`figures/runB/fig_sofq.png`, where the same ~22 R heterogeneity length is
bracketed in one box and not in the other.""",
    'section 8: note the inspection pass and the two side-by-side comparisons')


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
