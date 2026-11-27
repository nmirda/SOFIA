#!/usr/bin/env python
"""Add the whole-run 'dynamical' block back to the verdict evidence.

The catalogue's standard fig_msd.png plots the WHOLE-RUN, all-time-origins MSD
that run_analysis.py produces, and annotates it with D(gel)/D(equilibrium)
taken from verdict['evidence']['dynamical'].  My arrest-task verdict replaced
that block with the LATE-WINDOW numbers, which are a different measurement,
so the figure script raised KeyError: 'dynamical'.

The fix is not to rename the late-window numbers -- the two are genuinely
different and conflating them is exactly the error the task is about.  Both
blocks are emitted, each labelled with which measurement it is:

  evidence['dynamical']            whole run, all origins  (what fig_msd shows)
  evidence['arrest_task_test']     last quarter only       (what decides arrest)

The gap between them is itself a result: the whole-run average mixes the fast
early aggregation into the answer and understates the slowdown.
"""
P = 'scripts/verdict.py'
s = open(P).read()


def sub(old, new, why):
    global s
    if old not in s:
        raise SystemExit(f'PATCH FAILED ({why}): pattern not found')
    s = s.replace(old, new, 1)
    print(f'ok: {why}')


sub("""    gs, gl, gh = G['structure'], G['log_analysis'], G['gsd_health']
    em = E['msd']""",
    """    gs, gl, gh = G['structure'], G['log_analysis'], G['gsd_health']
    gm, em = G['msd'], E['msd']""",
    'keep the whole-run gel MSD block')

sub("""        'equilibration_baseline': {""",
    """        'dynamical': {
            'measurement': ('WHOLE RUN, all time origins -- this is what the '
                            'catalogue standard fig_msd.png plots.  It is NOT '
                            'the arrest number: averaging over the whole run '
                            'mixes the fast early aggregation stage into the '
                            'answer and understates the slowdown.  The arrest '
                            'number is in evidence["arrest_task_test"], '
                            'measured on the last quarter only.'),
            'gel_loglog_slope_late': gm['loglog_slope_late'],
            'gel_regime': gm['regime'],
            'gel_D_effective': gm['D_effective'],
            'equilibrium_D': em['D_effective'],
            'D_ratio_gel_over_equilibrium': (
                gm['D_effective'] / em['D_effective']
                if em['D_effective'] else None),
            'msd_ratio_at_max_common_lag': (
                gm['msd_at_max_common_lag'] / em['msd_at_max_common_lag']
                if em['msd_at_max_common_lag'] else None),
            'equilibrium_loglog_slope_late': em['loglog_slope_late'],
            'equilibrium_regime': em['regime'],
        },
        'equilibration_baseline': {""",
    'emit the whole-run dynamical block alongside the late-window one')

open(P, 'w').write(s)
print('\nwrote', P)
