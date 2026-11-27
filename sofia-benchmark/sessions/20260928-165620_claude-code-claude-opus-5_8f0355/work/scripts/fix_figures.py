#!/usr/bin/env python
"""Apply the layout corrections that looking at the first render exposed.

Kept as a script rather than done by hand so the edit is reproducible and the
reason for each change is recorded next to it.  Run once:

    python scripts/fix_figures.py

Findings from view_figure on the first pass, and what is done about each:

 1 fig_coordination  the lower-right legend sits on top of the two horizontal
                     reference lines -> move it to centre right, which is empty.
 2 fig_energy        the two long y-axis labels collide with each other and
                     with the suptitle -> shorten to "potential energy  U" and
                     move the units into the suptitle.
 3 fig_energy        the equilibration annotation is struck through by the
                     U = 0 dashed line, and its text claims a non-zero U at
                     step 0 that the data do not show (HOOMD's write_at_start
                     logs the thermo before the first force evaluation, so
                     even the step-0 frame records U = 0) -> reposition and
                     rewrite it to say what is actually true.
 4 fig_temperature   the per-panel legends cover the data at the bottom of
                     each panel -> one figure-level legend below both panels,
                     and take the y limit from the real maximum so the rare
                     spikes are not clipped.
 5 fig_overlap       the gelation panel inherited the equilibration panel's
                     inset and "cleared by step N" text, which are meaningless
                     there: the gel's ~10 overlapping pairs are not left-over
                     initial placement, they are bonded pairs rattling a few
                     thousandths of R inside the 1.99 threshold.  The inset was
                     empty and covered the data -> inset and that text only on
                     the equilibration panel; the gel panel gets the
                     interpenetration magnitude instead.
 6 fig_arrest        the top of the viridis range is pale yellow and vanishes
                     on white -> stop at 0.72.  Also shade the decade the
                     slope is actually fitted over, and state the slowdown
                     factor on the panel.
"""
import re

P = 'scripts/make_figures.py'
s = open(P).read()


def sub(old, new, why):
    global s
    if old not in s:
        raise SystemExit(f'PATCH FAILED ({why}): pattern not found')
    s = s.replace(old, new, 1)
    print(f'ok: {why}')


# 1 --------------------------------------------------------------------
sub('    ax.legend(loc="lower right")\n    add_time_axis(ax)',
    '    ax.legend(loc="center right")\n    add_time_axis(ax)',
    'fig_coordination legend off the reference lines')

# 2 --------------------------------------------------------------------
sub('        ax.set_ylabel("potential energy  U   (simulation energy units)")',
    '        ax.set_ylabel("potential energy  U")',
    'fig_energy shorter y label')

sub('    fig.suptitle("Potential energy of the colloid system (500 colloids, "\n'
    '                 "Morse + contact force, no explicit solvent)\\n"\n'
    '                 "criterion (c) for arrest requires this to be flat over the "\n'
    '                 "late window", fontsize=10)',
    '    fig.suptitle("Potential energy U of the colloid system, in simulation "\n'
    '                 "energy units\\n(500 colloids, Morse + contact force, no "\n'
    '                 "explicit solvent; criterion (c) for arrest requires U "\n'
    '                 "flat over the late window)", fontsize=10)',
    'fig_energy units into the suptitle')

# 3 --------------------------------------------------------------------
sub('''    axes[0].text(0.30, 0.55,
                 f"U = {y[0]:,.0f} at step 0 (overlaps in the random initial\\n"
                 "placement).  With D$_0$ = 0 the only interaction is the\\n"
                 "contact force, so once the overlaps clear U is identically\\n"
                 "zero -- flat U here is NOT evidence of equilibration.",
                 transform=axes[0].transAxes, fontsize=8.5, color=EQ,
                 va="center")''',
    '''    axes[0].text(0.5, 0.80,
                 "U is identically 0.000 at every one of the "
                 f"{len(y)} written frames.\\n"
                 "With D$_0$ = 0 the only interaction is the contact force, "
                 "which acts\\nonly on overlapping pairs, so U carries no "
                 "information here:\\nflat U is NOT evidence of equilibration "
                 "-- the overlap count is.\\n(Even the step-0 frame reads 0: "
                 "write_at_start logs the thermo\\nbefore the first force "
                 "evaluation.)",
                 transform=axes[0].transAxes, fontsize=8.5, color=EQ,
                 ha="center", va="center")''',
    'fig_energy equilibration annotation rewritten and moved off the line')

sub('''    axes[1].text(0.30, 0.62,''', '''    axes[1].text(0.34, 0.58,''',
    'fig_energy gel annotation nudged')

# 4 --------------------------------------------------------------------
sub('''        lo = min(0.85 * KT, np.nanmin(y) * 0.98)
        hi = max(1.15 * KT, np.nanpercentile(y, 99.9) * 1.02)
        ax.set_ylim(lo, hi)''',
    '''        lo = min(0.85 * KT, float(np.nanmin(y)) * 0.98)
        hi = max(1.15 * KT, float(np.nanmax(y)) * 1.02)
        ax.set_ylim(lo, hi)''',
    'fig_temperature stop clipping the rare spikes')

sub('''        ax.legend(loc="lower right", ncol=3)
        res[dd] = dict(kT_mean=m, kT_std=sd,''',
    '''        handles, labels = ax.get_legend_handles_labels()
        res[dd] = dict(kT_mean=m, kT_std=sd,''',
    'fig_temperature drop the per-panel legends')

sub('''    fig.suptitle("Kinetic temperature against the Brownian-dynamics target\\n"''',
    '''    fig.legend(handles=handles, labels=labels, loc="outside lower center",
               ncol=3, fontsize=8.5)
    fig.suptitle("Kinetic temperature against the Brownian-dynamics target\\n"''',
    'fig_temperature one figure-level legend below the panels')

# 5 --------------------------------------------------------------------
sub('''        res[dd] = dict(max_overlaps=int(y.max()), final=int(y[-1]))
        if y.max() > 0:''',
    '''        interp = np.asarray(s["max_interpenetration"], dtype=float)
        res[dd] = dict(max_overlaps=int(y.max()), final=int(y[-1]),
                       max_interpenetration=float(interp.max()))
        if dd == "gelation":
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
    'fig_overlap gelation panel gets its own, correct annotation')

sub('''            res[dd]["cleared_at_step"] = cleared
            ins = ax.inset_axes([0.46, 0.34, 0.50, 0.50])''',
    '''            res[dd]["cleared_at_step"] = cleared
            ins = ax.inset_axes([0.46, 0.30, 0.50, 0.48])''',
    'fig_overlap equilibration inset nudged')

# 6 --------------------------------------------------------------------
sub('    cols = [cmap(0.08 + 0.84 * i / max(1, n - 1)) for i in range(n)]',
    '    cols = [cmap(0.05 + 0.67 * i / max(1, n - 1)) for i in range(n)]',
    'fig_arrest avoid the pale yellow end of viridis')

sub('''    a0.set_xscale("log")
    a0.set_yscale("log")''',
    '''    # shade the decade the reported slope is actually fitted over
    d_lo, d_hi = last["fit_decade_time"]
    a0.axvspan(d_lo, d_hi, color=GEL, alpha=0.09, zorder=0,
               label=f"decade fitted at the final extension: "
                     f"{d_lo:.0f}-{d_hi:.0f}")
    a0.set_xscale("log")
    a0.set_yscale("log")''',
    'fig_arrest show where the slope is measured')

sub('''    a0.legend(loc="upper left", fontsize=8, ncol=1)''',
    '''    rr = last["D_ratio_eq_over_gel"]
    a0.text(0.97, 0.06,
            f"at the top of that decade the gel has moved\\n"
            f"{rr:.0f}x less than free diffusion",
            transform=a0.transAxes, fontsize=8.5, color=GREY,
            ha="right", va="bottom")
    a0.legend(loc="upper left", fontsize=8, ncol=1)''',
    'fig_arrest state the slowdown factor on the panel')

open(P, 'w').write(s)
print('\nwrote', P)
