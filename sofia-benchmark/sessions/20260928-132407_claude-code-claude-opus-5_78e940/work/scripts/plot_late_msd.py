#!/usr/bin/env python
"""Supporting (not task-required) figure: late-window colloid MSD.

Evidence for the dynamical half of the gelation verdict, which the six
required figures do not cover.  Same colour convention as the rest:
gel = blue solid, equilibrium run = orange dashed.
"""
import json

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

GEL, EQ, GREY = "#0072B2", "#E69F00", "#555555"
plt.rcParams.update({"figure.dpi": 160, "savefig.dpi": 220, "font.size": 10,
                     "axes.grid": True, "grid.alpha": 0.25,
                     "savefig.bbox": "tight", "savefig.facecolor": "white"})

d = json.load(open("outputs/late-msd.json"))


def pick(k):
    return [x for x in d[k] if x["com_drift_removed"]][0]


g, g0, e = pick("gel_late"), pick("gel_early"), pick("equilibrium_late")
s = d["summary"]["com_removed_True"]

fig, ax = plt.subplots(figsize=(6.6, 4.6), layout="constrained")
for r, col, ls, lab in (
        (e, EQ, "--", f"equilibrium run (D$_0$ = 0), steps "
                      f"{e['first_step']:,}-{e['last_step']:,}"),
        (g0, GEL, ":", f"gel, EARLY window, steps {g0['first_step']:,}-"
                       f"{g0['last_step']:,} (still dispersed)"),
        (g, GEL, "-", f"gel, LATE window, steps {g['first_step']:,}-"
                      f"{g['last_step']:,} (percolated)")):
    lag, msd = np.array(r["lag_time"]), np.array(r["msd"])
    m = lag > 0
    ax.loglog(lag[m], msd[m], color=col, ls=ls, lw=1.8, label=lab)

lag = np.array(g["lag_time"])[1:]
ax.loglog(lag, 0.25 * lag, color=GREY, lw=1.1, ls="-.", label="slope 1 (guide)")
ax.set_xlabel("lag time  $\\tau$   (DPD time units; frame spacing 10 $\\tau$)")
ax.set_ylabel("colloid MSD  $\\langle\\Delta r^2\\rangle$   ($R^2$)")
ax.set_title("Late-time colloid mean-squared displacement\n"
             f"D(equilibrium)/D(gel, late) = {s['D_ratio_equilibrium_over_gel_late']:.1f}"
             "  ->  arrested by the D-ratio test", pad=8)
ax.legend(loc="upper left", fontsize=8)
ax.text(0.98, 0.04, "colloids only, unwrapped,\ncolloid centre-of-mass drift removed",
        transform=ax.transAxes, ha="right", fontsize=8, color=GREY)
fig.savefig("figures/fig_msd_late.png")
print("wrote figures/fig_msd_late.png")
