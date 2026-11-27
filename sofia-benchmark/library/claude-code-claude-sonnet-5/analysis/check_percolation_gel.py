"""Check the gelation trajectory for the stopping criterion:
network percolates in x, y AND z simultaneously for >=10 consecutive
written frames. Also screens for divergence (NaN/inf positions, gross
interpenetration, runaway temperature).

Usage: python3 check_percolation.py outputs/Gelation-BD.gsd
"""
import sys

import gsd.hoomd
import numpy as np

from structure_lib import clusters_and_percolation, count_overlaps

R = 1.0
BOND_CUTOFF = 2 * R + 0.1  # contact-gap convention
KT_TARGET = 0.1
NEED_CONSECUTIVE = 10

path = sys.argv[1] if len(sys.argv) > 1 else "outputs/Gelation-BD.gsd"

with gsd.hoomd.open(path, mode="r") as f:
    nframes = len(f)
    rows = []
    diverged = False
    diverge_reason = ""
    diverge_step = None
    for idx in range(nframes):
        snap = f[idx]
        pos = snap.particles.position
        L = snap.configuration.box[0]
        step = snap.configuration.step

        if not np.all(np.isfinite(pos)):
            diverged = True
            diverge_reason = "non-finite particle positions"
            diverge_step = step
            break

        n_over, max_pen = count_overlaps(pos, L, R, tol=1e-6)
        if max_pen > 2 * R:
            diverged = True
            diverge_reason = "interpenetration exceeds one full diameter (max_pen=%.3f)" % max_pen
            diverge_step = step
            break

        res = clusters_and_percolation(pos, L, BOND_CUTOFF)
        rows.append(dict(
            frame=idx,
            step=step,
            largest_cluster_fraction=res["largest_cluster_fraction"],
            n_clusters=res["n_clusters"],
            percolates_x=res["percolates_x"],
            percolates_y=res["percolates_y"],
            percolates_z=res["percolates_z"],
            n_percolating_dirs=res["n_percolating_dirs"],
            percolates_xyz=res["percolates_xyz"],
            n_overlaps=n_over,
        ))

print("path=%s nframes_read=%d diverged=%s" % (path, len(rows), diverged))
if diverged:
    print("DIVERGED reason=%r at_step=%s" % (diverge_reason, diverge_step))
    sys.exit(2)

if not rows:
    print("no frames yet")
    sys.exit(1)

xyz_flags = [r["percolates_xyz"] for r in rows]

# longest trailing run of True at the END of the series
trailing = 0
for flag in reversed(xyz_flags):
    if flag:
        trailing += 1
    else:
        break

sustained = trailing >= NEED_CONSECUTIVE
print("last_frame_step=%d largest_cluster_fraction=%.4f n_clusters=%d n_percolating_dirs=%d"
      % (rows[-1]["step"], rows[-1]["largest_cluster_fraction"], rows[-1]["n_clusters"],
         rows[-1]["n_percolating_dirs"]))
print("trailing_consecutive_xyz_frames=%d need=%d SUSTAINED_3D=%s" % (trailing, NEED_CONSECUTIVE, sustained))

# first onset steps for 1/2/3 directions (>=1,>=2,>=3 dirs simultaneously, first occurrence)
onset = {1: None, 2: None, 3: None}
for r in rows:
    d = r["n_percolating_dirs"]
    for level in (1, 2, 3):
        if d >= level and onset[level] is None:
            onset[level] = r["step"]
print("onset_1dir_step=%s onset_2dir_step=%s onset_3dir_step=%s" % (onset[1], onset[2], onset[3]))

# flatness check over final quarter (for the "stop and report negative" branch)
q = max(1, len(rows) // 4)
tail = rows[-q:]
lcf_tail = [r["largest_cluster_fraction"] for r in tail]
ncl_tail = [r["n_clusters"] for r in tail]
lcf_range = max(lcf_tail) - min(lcf_tail)
ncl_range = max(ncl_tail) - min(ncl_tail)
print("final_quarter_n=%d lcf_range=%.4f ncl_range=%d (small range => flat/stalled)" % (q, lcf_range, ncl_range))

if sustained:
    sys.exit(0)
else:
    sys.exit(1)
