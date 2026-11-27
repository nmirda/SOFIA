#!/usr/bin/env python
"""Fourth pass on the task figures: fig_poresize legend placement.

 1 panel (b)  the legend in the lower left sits on the tail of the Torquato
              curve -> move it to the upper right, which the two complementary
              cumulatives leave empty.
 2 panel (b)  the "median 5.93" label lands on the Bhattacharya-Gubbins curve
              -> offset it clear of the line.
 3 panel (c)  the legend sits over the lower/upper brackets -> lower left,
              which is empty once the x axis is inverted.
"""
P = 'scripts/make_figures.py'
s = open(P).read()


def sub(old, new, why):
    global s
    if old not in s:
        raise SystemExit(f'PATCH FAILED ({why}): pattern not found')
    s = s.replace(old, new, 1)
    print(f'ok: {why}')


sub('''    offs = {(GEL, 50): (8, 10), (GEL, 95): (10, 8),
            (RED, 50): (6, -18), (RED, 95): (-70, 4)}''',
    '''    offs = {(GEL, 50): (-6, 12), (GEL, 95): (8, 10),
            (RED, 50): (10, 14), (RED, 95): (8, 10)}''',
    'fig_poresize (b) percentile labels clear of the curves')

sub('''    a1.set_title("(b) complementary cumulative\\n$F(s)$")
    a1.legend(loc="lower left", bbox_to_anchor=(0.0, 0.10))''',
    '''    a1.set_title("(b) complementary cumulative\\n$F(s)$")
    a1.legend(loc="upper right")''',
    'fig_poresize (b) legend into the empty upper right')

sub('''    a2.invert_xaxis()
    a2.legend(loc="center left", fontsize=8)''',
    '''    a2.invert_xaxis()
    a2.legend(loc="lower left", fontsize=8)''',
    'fig_poresize (c) legend off the brackets')

open(P, 'w').write(s)
print('\nwrote', P)
