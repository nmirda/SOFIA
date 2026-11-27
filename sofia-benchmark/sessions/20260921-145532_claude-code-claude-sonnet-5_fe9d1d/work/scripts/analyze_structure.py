"""structure analysis for task bd-gel-phi010, both trajectories.
Per postprocessing_catalog(name="structure"): bond cutoff is the CONTACT
GAP 2R+0.1 (not 2R+r_cut); percolation is a periodic winding test;
report the per-frame series, not just the last frame.
"""
import json

import gsd.hoomd
import numpy as np

from structure_lib import count_overlaps, mean_coordination, clusters_and_percolation, cluster_size_distribution

R = 1.0
BOND_CUTOFF = 2 * R + 0.1
FILES = dict(equilibrium="outputs/Equilibrium-BD.gsd", gel="outputs/Gelation-BD.gsd")

results = {}
for label, path in FILES.items():
    rows = []
    final_sizes = None
    with gsd.hoomd.open(path, mode="r") as f:
        n_frames = len(f)
        for idx in range(n_frames):
            snap = f[idx]
            pos = snap.particles.position
            L = snap.configuration.box[0]
            step = int(snap.configuration.step)
            n_over, max_pen = count_overlaps(pos, L, R, tol=1e-6)
            Z, _ = mean_coordination(pos, L, BOND_CUTOFF)
            res = clusters_and_percolation(pos, L, BOND_CUTOFF)
            rows.append(dict(
                step=step, n_overlaps=n_over, max_interpenetration=float(max_pen),
                mean_coordination=Z, n_clusters=res["n_clusters"],
                largest_cluster_fraction=res["largest_cluster_fraction"],
                percolates_x=res["percolates_x"], percolates_y=res["percolates_y"],
                percolates_z=res["percolates_z"], percolates_xyz=res["percolates_xyz"],
            ))
            if idx == n_frames - 1:
                final_sizes = cluster_size_distribution(res["sizes"]).tolist()

    xyz_flags = [r["percolates_xyz"] for r in rows]
    trailing = 0
    for flag in reversed(xyz_flags):
        if flag:
            trailing += 1
        else:
            break

    onset = {1: None, 2: None, 3: None}
    for r in rows:
        d = int(r["percolates_x"]) + int(r["percolates_y"]) + int(r["percolates_z"])
        for level in (1, 2, 3):
            if d >= level and onset[level] is None:
                onset[level] = r["step"]

    results[label] = dict(
        path=path,
        bond_cutoff=BOND_CUTOFF,
        n_overlapping_pairs_final=rows[-1]["n_overlaps"],
        max_interpenetration_final=rows[-1]["max_interpenetration"],
        mean_coordination_final=rows[-1]["mean_coordination"],
        largest_cluster_fraction_final=rows[-1]["largest_cluster_fraction"],
        n_clusters_final=rows[-1]["n_clusters"],
        percolates_xyz_final=rows[-1]["percolates_xyz"],
        trailing_consecutive_xyz_frames=trailing,
        sustained_3d_percolation=(trailing >= 10),
        onset_1dir_step=onset[1], onset_2dir_step=onset[2], onset_3dir_step=onset[3],
        cluster_size_distribution_final_frame=final_sizes,
        series=rows,
    )

with open("outputs/structure_analysis.json", "w") as fh:
    json.dump(results, fh, indent=2)

for label in results:
    r = results[label]
    print(label, "lcf_final=%.4f n_clusters_final=%d percolates_xyz_final=%s sustained=%s onsets(1/2/3)=%s/%s/%s" % (
        r["largest_cluster_fraction_final"], r["n_clusters_final"], r["percolates_xyz_final"],
        r["sustained_3d_percolation"], r["onset_1dir_step"], r["onset_2dir_step"], r["onset_3dir_step"]))
print("Wrote outputs/structure_analysis.json")
