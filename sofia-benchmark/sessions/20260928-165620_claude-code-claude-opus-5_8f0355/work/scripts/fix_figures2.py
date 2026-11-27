#!/usr/bin/env python
"""Second layout pass, from looking at the corrected renders.

 1 fig_overlap   the gelation panel's six-line explanation, placed inside the
                 axes, now runs over the panel title and the data -- the trace
                 fills the panel, so there is no interior white space to put it
                 in.  Move it out: a shorter three-line note below both panels,
                 as a figure-level footnote, with the figure made taller to
                 make room.
"""
P = 'scripts/make_figures.py'
s = open(P).read()


def sub(old, new, why):
    global s
    if old not in s:
        raise SystemExit(f'PATCH FAILED ({why}): pattern not found')
    s = s.replace(old, new, 1)
    print(f'ok: {why}')


sub('''def fig_overlap(gel, eq, out):
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 6.2), layout="constrained")
    res = {}''',
    '''def fig_overlap(gel, eq, out):
    fig, axes = plt.subplots(2, 1, figsize=(7.6, 7.0), layout="constrained")
    res = {}
    note = None''',
    'fig_overlap taller canvas + a slot for the footnote')

sub('''        if dd == "gelation":
            ax.set_ylim(-0.05 * max(y.max(), 1), 1.32 * max(y.max(), 1))
            ax.text(0.5, 0.86,
                    "These are NOT left-over initial overlaps: the gel starts "
                    "from a frame with zero.\\nA bonded Morse pair sits at the "
                    "potential minimum $r_0$ = 2R = 2.00 and rattles about it "
                    "with\\nrms $\\\\sqrt{k_BT/(2D_0\\\\kappa^2)}$ = 0.005 R, so at "
                    "any instant a few of the ~1,500 bonds fall\\na few "
                    "thousandths of R inside the 1.99 threshold.  Deepest "
                    f"interpenetration over the\\nwhole run = "
                    f"{interp.max():.4f} R = {100 * interp.max():.2f} % of a "
                    "radius -- thermal motion in the bond,\\nnot integrator "
                    "failure, which would show interpenetration growing "
                    "without bound.",
                    transform=ax.transAxes, fontsize=8, color=col,
                    ha="center", va="center")
        elif y.max() > 0:''',
    '''        if dd == "gelation":
            ax.set_ylim(-0.05 * max(y.max(), 1), 1.12 * max(y.max(), 1))
            note = (
                "The gelation counts are NOT left-over initial overlaps -- the "
                "gel starts from a frame with zero of them. A bonded Morse pair "
                "sits at the potential\\nminimum $r_0$ = 2R = 2.00 and rattles "
                "about it with rms $\\\\sqrt{k_BT/(2D_0\\\\kappa^2)}$ = 0.005 R, so "
                "at any instant a few of the ~1,500 bonds sit a few thousandths "
                f"of R\\ninside the 1.99 threshold. Deepest interpenetration "
                f"anywhere in the run = {interp.max():.4f} R, "
                f"{100 * interp.max():.2f} % of a radius: thermal motion inside "
                "the bond, not integrator failure,\\nwhich would instead show "
                "interpenetration growing without bound.")
        elif y.max() > 0:''',
    'fig_overlap gelation note becomes a footnote string')

sub('''    fig.suptitle("Colloid interpenetration: pairs with centre separation "
                 "< 2R - 0.01 = 1.99\\n(R = 1; sustained overlap would mean the "
                 "integrator had failed)", fontsize=10)''',
    '''    fig.suptitle("Colloid interpenetration: pairs with centre separation "
                 "< 2R - 0.01 = 1.99\\n(R = 1; sustained, growing overlap would "
                 "mean the integrator had failed)", fontsize=10)
    if note:
        fig.text(0.5, -0.045, note, ha="center", va="top", fontsize=8,
                 color=GEL)''',
    'fig_overlap footnote drawn below the panels')

open(P, 'w').write(s)
print('\nwrote', P)
