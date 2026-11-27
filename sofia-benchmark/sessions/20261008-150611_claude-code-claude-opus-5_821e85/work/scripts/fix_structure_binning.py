"""Polish pass on structure.py after looking at fig_gofr and fig_sofq:

  * g(r) with 200 bins over 21 frames of 300 particles is dominated by shot
    noise (the residual panel swung +-12%); 100 bins and more frames fix it.
  * S(q) binned at EXACT |q| degeneracy leaves many shells with multiplicity
    1-3, so the high-q tail scatters between 0.6 and 1.4.  Rebin into shells of
    finite width dq and report the multiplicity actually used.

Kept as a versioned patch script rather than an in-place shell edit.
"""

P = "scripts/structure.py"
src = open(P).read()

old_sig = "def structure_factor(frames, L, nmax=8):"
new_sig = "def structure_factor(frames, L, nmax=8, dq=0.0):"
assert old_sig in src
src = src.replace(old_sig, new_sig)

old_bin = """    # bin by |q|
    order = np.argsort(qmag)
    qm, sm = qmag[order], acc[order]
    qbin, sbin, cbin = [], [], []
    i = 0
    while i < len(qm):
        j = i
        while j < len(qm) and abs(qm[j] - qm[i]) < 1e-9:
            j += 1
        qbin.append(float(qm[i]))
        sbin.append(float(sm[i:j].mean()))
        cbin.append(int(j - i))
        i = j
    return np.array(qbin), np.array(sbin), np.array(cbin)"""
new_bin = """    # bin by |q|: either exact degeneracy (dq = 0) or shells of width dq.
    # Exact degeneracy leaves many shells with multiplicity 1-3 and a very
    # noisy high-q tail, so a finite dq is the default for plotting.
    order = np.argsort(qmag)
    qm, sm = qmag[order], acc[order]
    qbin, sbin, cbin = [], [], []
    if dq and dq > 0:
        edges = np.arange(qm.min() - 1e-9, qm.max() + dq, dq)
        idx = np.digitize(qm, edges) - 1
        for b in range(len(edges) - 1):
            sel = idx == b
            if not sel.any():
                continue
            qbin.append(float(qm[sel].mean()))
            sbin.append(float(sm[sel].mean()))
            cbin.append(int(sel.sum()))
    else:
        i = 0
        while i < len(qm):
            j = i
            while j < len(qm) and abs(qm[j] - qm[i]) < 1e-9:
                j += 1
            qbin.append(float(qm[i]))
            sbin.append(float(sm[i:j].mean()))
            cbin.append(int(j - i))
            i = j
    return np.array(qbin), np.array(sbin), np.array(cbin)"""
assert old_bin in src
src = src.replace(old_bin, new_bin)

old_rdf = "def rdf(frames, L, nbins=200):"
new_rdf = "def rdf(frames, L, nbins=100):"
assert old_rdf in src
src = src.replace(old_rdf, new_rdf)

old_args = '    ap.add_argument("--sq-nmax", type=int, default=8)'
new_args = ('    ap.add_argument("--sq-nmax", type=int, default=8)\n'
            '    ap.add_argument("--sq-dq", type=float, default=0.45,\n'
            '                    help="|q| shell width for binning; 0 = exact "\n'
            '                         "reciprocal-lattice degeneracy")\n'
            '    ap.add_argument("--rdf-bins", type=int, default=100)')
assert old_args in src
src = src.replace(old_args, new_args)

old_call = "    r, g = rdf(frames, L)"
new_call = "    r, g = rdf(frames, L, nbins=args.rdf_bins)"
assert old_call in src
src = src.replace(old_call, new_call)

old_sq = "    q, S, mult = structure_factor(frames, L, nmax=args.sq_nmax)"
new_sq = ("    q, S, mult = structure_factor(frames, L, nmax=args.sq_nmax,\n"
          "                                  dq=args.sq_dq)")
assert old_sq in src
src = src.replace(old_sq, new_sq)

old_fs = '    ap.add_argument("--frame-stride", type=int, default=5)'
new_fs = '    ap.add_argument("--frame-stride", type=int, default=2)'
assert old_fs in src
src = src.replace(old_fs, new_fs)

open(P, "w").write(src)
print("patched", P)
