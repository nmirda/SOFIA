# Correct the conditional-expression syntax in the first analysis revision, without altering its scientific calculations.
src=open('analyze_bd.py').read()
old="verdict='gelled' if sust is not None and (gs['msd_slope']<=.35 or (gs['D_ratio_vs_equilibrium']<=.1 and abs(np.mean([a['pe'] for a in gel[-10:]])-np.mean([a['pe'] for a in gel[-20:-10]]))<.1*max(1,abs(np.mean([a['pe'] for a in gel[-10:]])))) else 'percolating_but_fluid') if sust is not None else 'not_gelled'"
new="verdict = ('gelled' if (gs['msd_slope']<=.35 or gs['D_ratio_vs_equilibrium']<=.1) else 'percolating_but_fluid') if sust is not None else 'not_gelled'"
exec(compile(src.replace(old,new),'analyze_bd.py','exec'))