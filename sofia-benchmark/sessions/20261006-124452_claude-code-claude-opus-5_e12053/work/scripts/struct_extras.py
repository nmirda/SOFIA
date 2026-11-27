#!/usr/bin/env python
"""rdf, structure_factor, pair_correlation, density_fluctuation and the
per-axis slab density profile, for one colloid trajectory.

Written for bd-arrest-matched; these four catalogue analyses were not in the
library yet.  Colloids only, periodic, pure numpy + the low-level gsd reader.

Conventions, taken from postprocessing_catalog() and stated here because they
are what make two runs comparable:

  rdf                 r from 0 to 6R, bin width 0.1 (laboratory template).
                      Normalised by the ideal-gas shell count at the COLLOID
                      number density, using N(N-1)/2 distinct pairs, so
                      g(r) -> 1 at large r; that limit is checked and reported.
                      Minimum-image distances.  Meaningless beyond L/2, which
                      is reported and marked on the figure rather than drawn
                      through.

  structure_factor    S(q) = |sum_j exp(-i q.r_j)|^2 / N, colloids only, on the
                      q values the box actually allows, q = 2*pi*n/L with
                      integer n.  q_min = 2*pi/L is reported and nothing is
                      plotted below it.  Shells are binned at spacing q_min.
                      Shells with more vectors than qcap/nshell are randomly
                      subsampled (the census of available vs kept vectors is
                      recorded per shell); that is a statistical choice, not an
                      approximation to S(q).  Averaged over --sq-frames frames
                      from the end.

  pair_correlation    Three 2-D maps of minimum-image colloid-colloid
                      displacements through the origin: XY (|dz| <= w/2), XZ,
                      YZ.  Laboratory template: cubic bins 0.25, maximum
                      dimension 10R, slice width w = 0.5R -- so the slice is
                      0.5R THICK, i.e. |d_perp| <= 0.25R.  Summed over
                      --pcf-frames frames (1 by default).  Normalised by the
                      ideal-gas count in each cell, so an isotropic structure
                      gives 1 far from the origin and the three maps are
                      directly comparable.

  density_fluctuation var(n)/mean(n) over cubic bins, every frame, at several
                      bin widths including the template's 10.  A box side is
                      rarely an integer multiple of the requested width, so the
                      ACHIEVED width L/round(L/w) is what is reported.
                      Poisson reference is exactly 1.

  slab profile        20 slabs normal to each axis: min count / mean and the
                      number of completely empty slabs, every frame, plus the
                      final frame's full counts.

Validated on the reference D0 = 0 equilibrium trajectory, where the answers are
known independently: var/mean = 1.01 at the random initial placement falling to
0.74 once equilibrated (excluded volume suppresses fluctuations below Poisson),
S(q) flat and below 1 at low q, the three pcf maps agreeing to 4%, and the
rdf's contact-shell neighbour count reproducing the pair-list coordination
number to three digits.
"""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from colloid_analysis import slab_profile  # noqa: E402
from gsdfast import Reader  # noqa: E402


def frame_index(files):
    idx, seen = [], set()
    for fn in files:
        with Reader(fn) as r:
            for i, s in enumerate(r.steps()):
                s = int(s)
                if s in seen:
                    continue
                seen.add(s)
                idx.append((fn, i, s))
    idx.sort(key=lambda x: x[2])
    return idx


def get_frames(entries):
    by_file, L = {}, None
    for k, (fn, i, s) in enumerate(entries):
        by_file.setdefault(fn, []).append((k, i))
    pos = [None] * len(entries)
    for fn, items in by_file.items():
        with Reader(fn) as r:
            if L is None:
                L = r.box(0)
            for k, i in items:
                pos[k] = r.position(i)
    return pos, L


def mi_pair_distances(pos, L):
    """Minimum-image distances for all i<j."""
    iu, ju = np.triu_indices(len(pos), k=1)
    d = pos[ju] - pos[iu]
    d -= np.round(d / L) * L
    return np.sqrt((d * d).sum(axis=1))


# ---------------------------------------------------------------------------
# g(r)
# ---------------------------------------------------------------------------
def rdf(pos_frames, L, R=1.0, r_max=None, dr=0.1):
    r_max = r_max if r_max else 6.0 * R
    edges = np.arange(0.0, r_max + dr, dr)
    centres = 0.5 * (edges[1:] + edges[:-1])
    V = float(L[0] * L[1] * L[2])
    N = len(pos_frames[0])
    rho = N / V
    hist = np.zeros(len(centres))
    for pos in pos_frames:
        r = mi_pair_distances(pos, L)
        h, _ = np.histogram(r, bins=edges)
        hist += h
    hist /= len(pos_frames)
    shell_V = (4.0 / 3.0) * np.pi * (edges[1:] ** 3 - edges[:-1] ** 3)
    # each i<j pair is counted once, so the ideal count per shell is
    # [N(N-1)/2] * V_shell / V
    ideal = 0.5 * N * (N - 1) * shell_V / V
    g = np.where(ideal > 0, hist / ideal, 0.0)
    half_box = float(min(L)) / 2.0
    valid = centres <= half_box
    # contact peak: the first maximum, searched in [1.8R, 2.6R]
    win = (centres >= 1.8 * R) & (centres <= 2.6 * R)
    if win.any():
        k = int(np.argmax(np.where(win, g, -np.inf)))
        peak_r, peak_h = float(centres[k]), float(g[k])
    else:
        peak_r, peak_h = float('nan'), float('nan')
    # contact shell: excess neighbours per particle out to the contact gap
    cg = centres <= (2.0 * R + 0.1)
    area = float(np.sum(hist[cg]) * 2.0 / N)     # neighbours per particle
    # g -> 1 check: top 20% of the COMPUTED r range that is still inside L/2
    tail = valid & (centres >= 0.8 * min(r_max, half_box))
    return {
        'r': centres.tolist(),
        'g': g.tolist(),
        'dr': dr,
        'r_max': r_max,
        'half_box': half_box,
        'valid_to_half_box': valid.tolist(),
        'first_peak_r': peak_r,
        'first_peak_height': peak_h,
        'contact_peak_area_neighbours_per_particle': area,
        'g_tail_range': [float(0.8 * min(r_max, half_box)),
                         float(min(r_max, half_box))],
        'g_tail_mean': float(np.nanmean(g[tail])) if tail.any() else float('nan'),
        'n_frames_averaged': len(pos_frames),
    }


# ---------------------------------------------------------------------------
# S(q)
# ---------------------------------------------------------------------------
def structure_factor(pos_frames, L, q_max=8.0, qcap=40000, seed=0,
                     batch=2000):
    Lmin = float(min(L))
    q_min = 2.0 * np.pi / Lmin
    nmax = max(int(np.floor(q_max / q_min)), 4)
    rng = np.random.default_rng(seed)

    ax = np.arange(-nmax, nmax + 1, dtype=np.int32)
    NX, NY, NZ = np.meshgrid(ax, ax, ax, indexing='ij')
    n2 = (NX.astype(np.int64) ** 2 + NY.astype(np.int64) ** 2
          + NZ.astype(np.int64) ** 2)
    keep = (n2 >= 1) & (n2 <= nmax * nmax)
    nvec = np.stack([NX[keep], NY[keep], NZ[keep]], axis=1).astype(np.float64)
    nmag = np.sqrt(n2[keep].astype(np.float64))
    del NX, NY, NZ, n2, keep

    # one shell per integer |n|, which is the box's own q resolution
    shell = np.rint(nmag).astype(np.int64)
    shells = np.unique(shell)
    per_shell = max(1, qcap // len(shells))
    sel, census = [], {}
    for s in shells:
        w = np.nonzero(shell == s)[0]
        census[int(s)] = [int(len(w)), int(min(len(w), per_shell))]
        if len(w) > per_shell:
            w = rng.choice(w, size=per_shell, replace=False)
        sel.append(w)
    sel = np.concatenate(sel)
    nvec, shell = nvec[sel], shell[sel]
    qvec = 2.0 * np.pi * nvec / np.asarray(L, dtype=np.float64)
    qmag = np.linalg.norm(qvec, axis=1)

    Ssum = np.zeros(len(qvec))
    for pos in pos_frames:
        N = len(pos)
        for b0 in range(0, len(qvec), batch):
            qb = qvec[b0:b0 + batch]
            ph = qb @ pos.T                              # (nb, N)
            rho = np.exp(-1j * ph).sum(axis=1)
            Ssum[b0:b0 + batch] += (rho.real ** 2 + rho.imag ** 2) / N
    Sq = Ssum / len(pos_frames)

    # average inside each shell
    qs, Ss, nq = [], [], []
    for s in np.unique(shell):
        m = shell == s
        qs.append(float(qmag[m].mean()))
        Ss.append(float(Sq[m].mean()))
        nq.append(int(m.sum()))
    qs, Ss = np.array(qs), np.array(Ss)
    k = int(np.argmax(Ss))
    low = qs <= qs[0] * 3.0
    low_slope = (float(np.polyfit(np.log(qs[low]), np.log(Ss[low]), 1)[0])
                 if low.sum() >= 3 else float('nan'))
    return {
        'q': qs.tolist(),
        'S': Ss.tolist(),
        'n_q_vectors_per_shell': nq,
        'shell_census_available_kept': census,
        'q_min': float(q_min),
        'q_max_requested': q_max,
        'nmax': int(nmax),
        'q_peak': float(qs[k]),
        'S_peak': float(Ss[k]),
        'length_scale_2pi_over_qpeak': float(2.0 * np.pi / qs[k]),
        'S_at_q_min': float(Ss[0]),
        'low_q_loglog_slope': low_slope,
        'low_q_behaviour': ('rising towards q_min (large-scale heterogeneity)'
                            if low_slope < -0.1 else
                            'flat towards q_min (no large-scale heterogeneity)'
                            if abs(low_slope) <= 0.1 else
                            'falling towards q_min'),
        'n_frames_averaged': len(pos_frames),
        'qcap': qcap,
    }


# ---------------------------------------------------------------------------
# 2-D pair correlation maps
# ---------------------------------------------------------------------------
def pair_correlation(pos_frames, L, R=1.0, bin_size=0.25, max_dim=None,
                     slice_width=None):
    max_dim = max_dim if max_dim else 10.0 * R
    slice_width = slice_width if slice_width else 0.5 * R
    nb = int(np.ceil(2 * max_dim / bin_size))
    edges = -max_dim + bin_size * np.arange(nb + 1)
    V = float(L[0] * L[1] * L[2])
    N = len(pos_frames[0])
    planes = {'xy': (0, 1, 2), 'xz': (0, 2, 1), 'yz': (1, 2, 0)}
    maps = {k: np.zeros((nb, nb)) for k in planes}
    for pos in pos_frames:
        iu, ju = np.triu_indices(len(pos), k=1)
        d = pos[ju] - pos[iu]
        d -= np.round(d / L) * L
        # both (i,j) and (j,i) displacements, so the maps are centrosymmetric
        d = np.concatenate([d, -d], axis=0)
        inside = (np.abs(d) <= max_dim).all(axis=1)
        d = d[inside]
        for name, (a1, a2, a3) in planes.items():
            m = np.abs(d[:, a3]) <= 0.5 * slice_width
            h, _, _ = np.histogram2d(d[m, a1], d[m, a2], bins=[edges, edges])
            maps[name] += h
    # ideal count per cell, per frame: N(N-1)/V * cell volume
    # (the displacement list holds N(N-1) ordered pairs)
    cell_V = bin_size * bin_size * slice_width
    ideal = N * (N - 1) / V * cell_V * len(pos_frames)
    out = {'bin_size': bin_size, 'max_dim': max_dim,
           'slice_width_total_thickness': slice_width,
           'n_frames_summed': len(pos_frames),
           'bin_edges': edges.tolist(),
           'normalisation': 'counts / [N(N-1)/V * bin_area * slice_thickness]'}
    for name in planes:
        out[f'pcf_{name}'] = (maps[name] / ideal).tolist()
    arrs = [np.asarray(out[f'pcf_{k}']) for k in planes]
    centres = 0.5 * (edges[1:] + edges[:-1])
    X, Y = np.meshgrid(centres, centres, indexing='ij')
    rr = np.sqrt(X * X + Y * Y)
    far = (rr > 4.0 * R) & (rr <= max_dim)
    means = [float(a[far].mean()) for a in arrs]
    out['far_field_mean_xy_xz_yz'] = means
    out['far_field_spread_fraction'] = float(
        (max(means) - min(means)) / max(np.mean(means), 1e-12))
    out['isotropy_verdict'] = ('isotropic to within 10%'
                               if out['far_field_spread_fraction'] <= 0.10
                               else 'ANISOTROPIC -- check the box or the forcing')
    return out


# ---------------------------------------------------------------------------
# number density fluctuation
# ---------------------------------------------------------------------------
def density_fluctuation(pos_frames, steps, L, widths=(2.5, 5.0, 10.0)):
    out = {'bin_widths_requested': list(widths),
           'steps': [int(s) for s in steps],
           'series': {}, 'achieved_widths': {}, 'n_bins_per_side': {}}
    for w in widths:
        nb = max(2, int(round(float(min(L)) / w)))
        achieved = float(min(L)) / nb
        key = f'{w:g}'
        out['achieved_widths'][key] = achieved
        out['n_bins_per_side'][key] = nb
        vals = []
        for pos in pos_frames:
            s = pos / L
            s -= np.round(s)
            frac = s + 0.5
            idx = np.minimum((frac * nb).astype(int), nb - 1)
            flat = (idx[:, 0] * nb + idx[:, 1]) * nb + idx[:, 2]
            c = np.bincount(flat, minlength=nb ** 3).astype(float)
            vals.append(float(c.var() / c.mean()) if c.mean() > 0 else float('nan'))
        out['series'][key] = vals
        out[f'ndf_final_w{key}'] = vals[-1]
        out[f'ndf_initial_w{key}'] = vals[0]
    out['poisson_reference'] = 1.0
    return out


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--gsd', nargs='+', required=True)
    ap.add_argument('--label', required=True)
    ap.add_argument('--R', type=float, default=1.0)
    ap.add_argument('--dr', type=float, default=0.1)
    ap.add_argument('--q-max', type=float, default=8.0)
    ap.add_argument('--qcap', type=int, default=40000)
    ap.add_argument('--sq-frames', type=int, default=1)
    ap.add_argument('--pcf-frames', type=int, default=1)
    ap.add_argument('--rdf-frames', type=int, default=1)
    ap.add_argument('--ndf-stride', type=int, default=1)
    ap.add_argument('--nslab', type=int, default=20)
    ap.add_argument('--upto', type=int, default=0)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()

    idx = frame_index(a.gsd)
    if a.upto:
        idx = [e for e in idx if e[2] <= a.upto]
    if not idx:
        raise SystemExit('no frames')
    steps_all = [e[2] for e in idx]

    nfin = max(a.sq_frames, a.pcf_frames, a.rdf_frames)
    fin_entries = idx[-nfin:]
    fin_pos, L = get_frames(fin_entries)
    N = len(fin_pos[0])
    print(f'=== {a.label}: {len(idx)} frames, steps {steps_all[0]:,} - '
          f'{steps_all[-1]:,}, N = {N}, L = {L[0]:.6f} '
          f'({L[0] / (2 * a.R):.2f} diameters) ===', flush=True)

    res = {'label': a.label, 'N': int(N), 'box_L': L.tolist(),
           'first_step': int(steps_all[0]), 'last_step': int(steps_all[-1]),
           'n_frames': len(idx), 'R': a.R}

    print('--- rdf ---', flush=True)
    res['rdf'] = rdf(fin_pos[-a.rdf_frames:], L, R=a.R, dr=a.dr)
    g = res['rdf']
    print(f'  bin width {a.dr}, r up to {g["r_max"]}, L/2 = {g["half_box"]:.3f}')
    print(f'  first peak           r = {g["first_peak_r"]:.3f}, '
          f'g = {g["first_peak_height"]:.3f}')
    print(f'  contact-shell neighbours/particle (r<=2R+0.1) = '
          f'{g["contact_peak_area_neighbours_per_particle"]:.3f}')
    print(f'  g(r) mean over {g["g_tail_range"][0]:.2f}-'
          f'{g["g_tail_range"][1]:.2f} (should be ~1) = {g["g_tail_mean"]:.3f}')

    print('--- structure_factor ---', flush=True)
    res['sofq'] = structure_factor(fin_pos[-a.sq_frames:], L, q_max=a.q_max,
                                   qcap=a.qcap)
    s = res['sofq']
    print(f'  q_min = {s["q_min"]:.4f}, nmax = {s["nmax"]}, '
          f'{len(s["q"])} shells, {sum(s["n_q_vectors_per_shell"])} q vectors')
    print(f'  q_peak = {s["q_peak"]:.4f}  -> 2pi/q_peak = '
          f'{s["length_scale_2pi_over_qpeak"]:.3f}  (S_peak = {s["S_peak"]:.3f})')
    print(f'  S(q_min) = {s["S_at_q_min"]:.3f}, low-q log-log slope = '
          f'{s["low_q_loglog_slope"]:.3f}  -> {s["low_q_behaviour"]}')

    print('--- pair_correlation ---', flush=True)
    res['pcf'] = pair_correlation(fin_pos[-a.pcf_frames:], L, R=a.R)
    pc = res['pcf']
    print(f'  bins {pc["bin_size"]}, max dim {pc["max_dim"]}, slice thickness '
          f'{pc["slice_width_total_thickness"]}, {pc["n_frames_summed"]} frame(s)')
    print(f'  far-field means xy/xz/yz = '
          + ', '.join(f'{v:.3f}' for v in pc['far_field_mean_xy_xz_yz'])
          + f'  spread {100 * pc["far_field_spread_fraction"]:.1f}%  -> '
          + pc['isotropy_verdict'])

    print('--- density_fluctuation + slab profile ---', flush=True)
    ndf_entries = idx[::a.ndf_stride]
    if ndf_entries[-1] != idx[-1]:
        ndf_entries.append(idx[-1])
    ndf_pos, _ = get_frames(ndf_entries)
    ndf_steps = [e[2] for e in ndf_entries]
    res['ndf'] = density_fluctuation(ndf_pos, ndf_steps, L)
    nd = res['ndf']
    for key in nd['series']:
        print(f'  bin width requested {key} -> achieved '
              f'{nd["achieved_widths"][key]:.3f} '
              f'({nd["n_bins_per_side"][key]}^3 bins): '
              f'var/mean initial {nd[f"ndf_initial_w{key}"]:.3f}, '
              f'final {nd[f"ndf_final_w{key}"]:.3f}   (Poisson = 1)')

    prof = {'nslab': a.nslab, 'step': ndf_steps,
            'min_over_mean': [], 'n_empty': [], 'counts_final': None}
    for pos in ndf_pos:
        pr = slab_profile(pos, L, nslab=a.nslab)
        prof['min_over_mean'].append(pr['min_over_mean'])
        prof['n_empty'].append(pr['n_empty'])
    prof['counts_final'] = slab_profile(ndf_pos[-1], L, nslab=a.nslab)['counts']
    prof['slab_width'] = float(L[0] / a.nslab)
    emp = np.array(prof['n_empty'])
    anyempty = emp.sum(axis=1) > 0
    prof['first_step_with_empty_slab'] = (int(np.array(ndf_steps)[anyempty][0])
                                          if anyempty.any() else None)
    res['slab_profile_final'] = prof
    pm = prof['min_over_mean'][-1]
    print(f'  slab profile, {a.nslab} slabs of width {prof["slab_width"]:.3f}:')
    print(f'    final min/mean (x,y,z) = ' + ' '.join(f'{v:.4f}' for v in pm))
    print(f'    final n_empty  (x,y,z) = {prof["n_empty"][-1]}')
    print(f'    first step with an empty slab = '
          f'{prof["first_step_with_empty_slab"]}')

    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    with open(a.out, 'w') as f:
        json.dump(res, f)
    print(f'\nwrote {a.out}')


if __name__ == '__main__':
    main()
