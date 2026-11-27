#!/usr/bin/env python
"""Third layout pass.

 1 fig_temperature  the single figure-level legend was built from the handles
                    of the LAST panel only, so it advertised the gel series
                    and silently dropped the equilibrium one -- worse than the
                    per-panel legends it replaced.  Collect handles from both
                    panels, de-duplicated by label.
"""
P = 'scripts/make_figures.py'
s = open(P).read()


def sub(old, new, why):
    global s
    if old not in s:
        raise SystemExit(f'PATCH FAILED ({why}): pattern not found')
    s = s.replace(old, new, 1)
    print(f'ok: {why}')


sub('''def fig_temperature(gel, eq, out):
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 6.2), layout="constrained")
    res = {}''',
    '''def fig_temperature(gel, eq, out):
    fig, axes = plt.subplots(2, 1, figsize=(7.4, 6.4), layout="constrained")
    res = {}
    hmap = {}''',
    'fig_temperature collect handles across both panels')

sub('''        handles, labels = ax.get_legend_handles_labels()
        res[dd] = dict(kT_mean=m, kT_std=sd,''',
    '''        for h, lb in zip(*ax.get_legend_handles_labels()):
            hmap.setdefault(lb, h)
        res[dd] = dict(kT_mean=m, kT_std=sd,''',
    'fig_temperature accumulate by label')

sub('''    fig.legend(handles=handles, labels=labels, loc="outside lower center",
               ncol=3, fontsize=8.5)''',
    '''    fig.legend(handles=list(hmap.values()), labels=list(hmap.keys()),
               loc="outside lower center", ncol=2, fontsize=8.5)''',
    'fig_temperature legend shows every series')

open(P, 'w').write(s)
print('\nwrote', P)
