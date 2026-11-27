#!/usr/bin/env python
"""
postprocessing_catalog('structure') -- clusters, coordination, percolation,
overlap.

Reports largest_cluster_fraction, n_clusters, mean_coordination,
percolates_xyz, n_overlapping_pairs, max_interpenetration -- as a per-frame
series (fig_structure.png needs it) plus the full cluster-size distribution of
the final frame (fig_clusters.png needs that).

Conventions applied, exactly as the catalog states them:
  * the bond cutoff is a CONTACT GAP, 2R + 0.1 = 2.1 -- NOT 2R + r_cut. The
    Morse cutoff is where a force is still computed, not where two particles
    are bonded. Using 2R + r_cut would report the purely repulsive control as
    ~77% aggregated instead of a few percent.
  * percolation is a WINDING test (anlib.percolation_winding): a cluster counts
    only when it connects to its own periodic image. A bounding box that
    happens to span the cell is not percolation.
  * measured across many frames, not only the last one, so we can see whether
    the structure is still changing.
  * overlap = pairs closer than 2R minus a small tolerance. Note that in THIS
    build the Morse minimum sits exactly at r = 2R, so bonded pairs rest at
    contact and thermal noise puts a few a hair inside; that is the potential's
    equilibrium, not a failure. anlib therefore also counts
    n_serious_overlaps (deeper than 5% of a diameter), which is what an
    actually-failed integrator produces, and that is what integrator_ok uses.

Usage:
  an_structure.py --gsd Gelation-BD.gsd --R 1 --bond-gap 0.1 --label gel \
      --n-samples 100 --out outputs/structure_gel.json
"""

import argparse

import numpy as np

import anlib


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--gsd', required=True)
    ap.add_argument('--R', type=float, default=1.0)
    ap.add_argument('--bond-gap', type=float, default=0.1,
                    help='contact gap; bond cutoff = 2R + gap')
    ap.add_argument('--label', required=True)
    ap.add_argument('--n-samples', type=int, default=100,
                    help='approximate number of frames to analyse')
    ap.add_argument('--start-step', type=int, default=None)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()

    tr = anlib.load_traj(args.gsd, stride=1, start_step=args.start_step)
    pos_all, steps, box = tr['pos'], tr['steps'], tr['box']
    n_frames = len(steps)
    stride = max(1, n_frames // max(1, args.n_samples))
    idx = list(range(0, n_frames, stride))
    if idx[-1] != n_frames - 1:
        idx.append(n_frames - 1)

    r_bond = 2.0 * args.R + args.bond_gap
    print(f'[{args.label}] {n_frames} frames, analysing {len(idx)} of them; '
          f'bond cutoff = {r_bond} (= 2R + {args.bond_gap})')

    series = []
    final = None
    for k in idx:
        s = anlib.frame_structure(pos_all[k], box, args.R, args.bond_gap)
        s['frame'] = int(k)
        s['step'] = int(steps[k])
        if k == idx[-1]:
            final = dict(s)
        series.append({kk: vv for kk, vv in s.items()
                       if kk != 'cluster_sizes'})

    lcf = np.array([s['largest_cluster_fraction'] for s in series])
    n_ov = np.array([s['n_overlapping_pairs'] for s in series])
    n_ser = np.array([s['n_serious_overlaps'] for s in series])
    max_int = np.array([s['max_interpenetration'] for s in series])
    ser_steps = np.array([s['step'] for s in series], dtype=float)

    # is the structure still changing? use the tail slope of the LCF, projected
    # over the whole run, rather than eyeballing the last frame
    n_tail = max(2, len(lcf) // 4)
    lcf_tail_slope = float(np.polyfit(ser_steps[-n_tail:], lcf[-n_tail:], 1)[0])
    lcf_projected = abs(lcf_tail_slope) * (steps[-1] - steps[0])
    lcf_settled = bool(lcf_projected < 0.02)

    sizes = np.array(final['cluster_sizes'])
    order = np.argsort(sizes)[::-1]

    out = dict(
        analysis='structure', label=args.label, file=args.gsd,
        conventions=dict(
            bond_cutoff=r_bond,
            bond_cutoff_rule='2R + 0.1 contact gap (NOT 2R + r_cut)',
            percolation='winding test against own periodic image',
            overlap_tolerance=anlib.OVERLAP_TOL,
            serious_overlap_threshold=anlib.SERIOUS_OVERLAP,
            R=args.R),
        box_L=box.tolist(),
        box_L_in_diameters=float(box[0] / (2.0 * args.R)),
        n_frames_analysed=len(idx),
        # headline numbers = final frame
        final_frame=dict(
            frame=final['frame'], step=final['step'],
            largest_cluster_fraction=final['largest_cluster_fraction'],
            largest_cluster_size=final['largest_cluster_size'],
            n_clusters=final['n_clusters'],
            mean_coordination=final['mean_coordination'],
            percolates_xyz=final['percolates_xyz'],
            percolates_any=final['percolates_any'],
            n_overlapping_pairs=final['n_overlapping_pairs'],
            n_serious_overlaps=final['n_serious_overlaps'],
            max_interpenetration=final['max_interpenetration'],
            n_bonds=final['n_bonds'],
        ),
        cluster_size_distribution_final=sizes[order].tolist(),
        # stability of the structure
        largest_cluster_fraction_mean_last_quarter=float(
            np.mean(lcf[-n_tail:])),
        largest_cluster_fraction_tail_slope_per_step=lcf_tail_slope,
        largest_cluster_fraction_projected_further_change=float(lcf_projected),
        largest_cluster_fraction_settled=lcf_settled,
        n_frames_percolating=int(sum(1 for s in series
                                     if s['percolates_any'])),
        fraction_of_frames_percolating=float(
            sum(1 for s in series if s['percolates_any']) / len(series)),
        overlap_summary=dict(
            max_n_overlapping_pairs_any_frame=int(n_ov.max()),
            mean_n_overlapping_pairs=float(n_ov.mean()),
            max_n_serious_overlaps_any_frame=int(n_ser.max()),
            max_interpenetration_any_frame=float(max_int.max()),
            max_interpenetration_as_fraction_of_diameter=float(
                max_int.max() / (2.0 * args.R)),
            integrator_ok=bool(n_ser.max() == 0 and
                               max_int.max() < anlib.SERIOUS_OVERLAP),
            note=('the Morse minimum is at r = 2R in this build, so contacts '
                  'sit AT 2R and thermal noise puts a few marginally inside; '
                  'integrator_ok keys off serious (>5% of a diameter) '
                  'interpenetration instead')),
        series=series,
    )

    anlib.dump(out, args.out)
    ff = out['final_frame']
    ov = out['overlap_summary']
    print(f'[{args.label}] FINAL frame {ff["frame"]} (step {ff["step"]}):')
    print(f'  largest_cluster_fraction = {ff["largest_cluster_fraction"]:.4f} '
          f'({ff["largest_cluster_size"]} of 500 particles)')
    print(f'  n_clusters               = {ff["n_clusters"]}')
    print(f'  mean_coordination        = {ff["mean_coordination"]:.3f}')
    print(f'  percolates_xyz           = {ff["percolates_xyz"]}')
    print(f'  n_overlapping_pairs      = {ff["n_overlapping_pairs"]} '
          f'(serious: {ff["n_serious_overlaps"]})')
    print(f'  max_interpenetration     = {ff["max_interpenetration"]:.4g} '
          f'({ov["max_interpenetration_as_fraction_of_diameter"]:.2%} '
          f'of a diameter, any frame)')
    print(f'  integrator_ok            = {ov["integrator_ok"]}')
    print(f'  frames percolating       = {out["n_frames_percolating"]}'
          f'/{len(series)}')
    print(f'  LCF settled              = {lcf_settled} '
          f'(projected further change {lcf_projected:.4f})')


if __name__ == '__main__':
    main()
