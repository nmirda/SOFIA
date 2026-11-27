#!/usr/bin/env python
"""Layout corrections to the catalogue's standard figure script, from looking
at this run's renders.

 1 fig_msd     the title is one long two-line string at fontsize 11 and runs
               off the right edge of the canvas -- "equil. slope_late=0." is
               all that fits.  Wrap it to three shorter lines at fontsize 10.
 2 fig_msd     the all-origins MSD is plotted out to the very last lag, where
               it is an average over ONE time origin: that is the sharp,
               meaningless upturn at the right-hand end.  Stop at half the
               trajectory length, where every point still has at least half
               the frames as origins, and say so on the axis.
 3 fig_thermo  the top panel's legend sits on top of the temperature trace,
               which fills the panel -> put it below the data with extra
               headroom underneath.
 4 fig_thermo  in the lower panel the legend and the trend annotation are both
               on the right and collide -> legend to the upper right, where
               the potential energy curve has already fallen away.
"""
P = 'scripts/make_figures_std_lib.py'
s = open(P).read()


def sub(old, new, why):
    global s
    if old not in s:
        raise SystemExit(f'PATCH FAILED ({why}): pattern not found')
    s = s.replace(old, new, 1)
    print(f'ok: {why}')


# 1 + 2 ----------------------------------------------------------------
sub("""    gl = np.array(gm['lag_time'][1:])
    gv = np.array(gm['msd'][1:])
    el = np.array(em['lag_time'][1:])
    ev = np.array(em['msd'][1:])""",
    """    # stop at half the trajectory: beyond that the all-origins average is
    # taken over only a handful of origins and the curve is noise
    ng = 1 + len(gm['lag_time']) // 2
    ne = 1 + len(em['lag_time']) // 2
    gl = np.array(gm['lag_time'][1:ng])
    gv = np.array(gm['msd'][1:ng])
    el = np.array(em['lag_time'][1:ne])
    ev = np.array(em['msd'][1:ne])""",
    'fig_msd drop the one-origin tail')

sub("""    ax.set_xlabel(r'lag time $\\tau$  [BD time units, $\\tau = n\\,\\Delta t$]')""",
    """    ax.set_xlabel(r'lag time $\\tau$  [BD time units, $\\tau = n\\,\\Delta t$]'
                  '\\n(shown to half the trajectory length, so every point '
                  'averages over many time origins)')""",
    'fig_msd say where the curve stops')

sub("""    ax.set_title(f'MSD, colloid BD at $\\\\phi$=0.10, $D_0$=20 kT\\n'
                 f'verdict: {verdict["verdict"]}  |  gel slope$_{{late}}$='
                 f'{gm["loglog_slope_late"]:.2f} ({gm["regime"]}), '
                 f'equil. slope$_{{late}}$={em["loglog_slope_late"]:.2f}',
                 fontsize=11)""",
    """    ax.set_title(f'MSD over the WHOLE run, all time origins '
                 f'(colloid BD, $\\\\phi$=0.10, $D_0$=20 kT)\\n'
                 f'verdict: {verdict["verdict"]}\\n'
                 f'gel slope$_{{late}}$={gm["loglog_slope_late"]:.2f} '
                 f'({gm["regime"]}),  '
                 f'equilibrium slope$_{{late}}$='
                 f'{em["loglog_slope_late"]:.2f}',
                 fontsize=10)""",
    'fig_msd title wrapped so it fits')

# 3 --------------------------------------------------------------------
sub("""    ax[0].legend(fontsize=9)
    ax[0].grid(alpha=0.25)""",
    """    _t = np.concatenate([np.asarray(gl['kinetic_temperature'], float),
                         np.asarray(el['kinetic_temperature'], float)])
    _lo, _hi = float(np.nanmin(_t)), float(np.nanmax(_t))
    ax[0].set_ylim(_lo - 0.45 * (_hi - _lo), _hi + 0.05 * (_hi - _lo))
    ax[0].legend(fontsize=9, loc='lower center', ncol=3)
    ax[0].grid(alpha=0.25)""",
    'fig_thermo legend below the temperature trace')

# 4 --------------------------------------------------------------------
sub("""    ax[1].legend(fontsize=9, loc='center right')""",
    """    ax[1].legend(fontsize=9, loc='upper right')""",
    'fig_thermo lower-panel legend away from the annotation')

open(P, 'w').write(s)
print('\nwrote', P)
