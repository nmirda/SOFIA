"""fig_percolation.png -- the task-specific sixth required figure for
bd-gel-phi010: largest-cluster fraction vs gelation timestep, with the
first 1D/2D/3D percolation onset marked, and the sustained-3D window
shaded.
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

GEL_COLOR = "#0072B2"

with open("outputs/structure_analysis.json") as f:
    struct = json.load(f)

gel = struct["gel"]
series = gel["series"]
steps = np.array([s["step"] for s in series])
lcf = np.array([s["largest_cluster_fraction"] for s in series])
n_dirs = np.array([int(s["percolates_x"]) + int(s["percolates_y"]) + int(s["percolates_z"]) for s in series])

onset_1 = gel["onset_1dir_step"]
onset_2 = gel["onset_2dir_step"]
onset_3 = gel["onset_3dir_step"]
trailing = gel["trailing_consecutive_xyz_frames"]
sustained = gel["sustained_3d_percolation"]

fig, ax = plt.subplots(figsize=(8.5, 5.8))
ax.plot(steps, lcf, "-", color=GEL_COLOR, label="gel: largest cluster fraction")

if sustained and trailing > 0:
    window_start_step = steps[-trailing]
    window_end_step = steps[-1]
    ax.axvspan(window_start_step, window_end_step, color="green", alpha=0.15,
               label="sustained 3D window (%d consecutive frames, from step %d)" % (trailing, window_start_step))

markers = [
    (onset_1, "1D percolation", "o", "#56B4E9", (8, 8)),
    (onset_2, "2D percolation", "s", "#009E73", (8, -16)),
    (onset_3, "3D percolation", "^", "#D55E00", (8, 8)),
]
for step_val, name, marker, color, offset in markers:
    if step_val is not None:
        idx = int(np.argmin(np.abs(steps - step_val)))
        ax.plot(steps[idx], lcf[idx], marker, color=color, markersize=10,
                label="%s onset at step %d" % (name, step_val))
        ax.annotate("step %d" % step_val, (steps[idx], lcf[idx]),
                    textcoords="offset points", xytext=offset, fontsize=8)
    else:
        ax.plot([], [], marker, color=color, markersize=10, label="%s: NEVER REACHED" % name)

ax.set_xlabel("gelation timestep (integration steps)")
ax.set_ylabel("largest cluster fraction (of N)")
ax.set_ylim(0, 1.12)
sustained_txt = ("sustained 3D percolation from step %d (%d consecutive frames >= required 10)" % (
    steps[-trailing], trailing)) if sustained else "sustained 3D percolation NOT reached"
ax.set_title("fig_percolation: %s" % sustained_txt, fontsize=10)
ax.legend(fontsize=8, loc="lower right")
fig.tight_layout()
fig.savefig("figures/fig_percolation.png", dpi=150)
print("Wrote figures/fig_percolation.png")
print("onset_1=%s onset_2=%s onset_3=%s sustained=%s trailing=%d" % (
    onset_1, onset_2, onset_3, sustained, trailing))
