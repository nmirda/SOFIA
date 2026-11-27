#!/usr/bin/env python3
"""Diffusion ratio of the three N=500 reference seeds at a truncated run length.

Same convention as ref_arrest_3e8.py, which it imports: D is the secant
msd/(6 tau) at the longest lag of the late window (last quarter), D_eq comes
from the whole equilibrium run. The only change is that the gelation
trajectory is cut at the requested number of steps before D_gel is measured.
1e8 and 3e8 are computed as well, to check against the stored values.
"""
import json
import sys

import numpy as np

B = "/projects/props/Narges/agent-benchmark/reference-bd-arrest"
sys.path.insert(0, B)
import ref_arrest_3e8 as M

out = {}
for s in ("seed101", "seed202", "seed303"):
    G = f"{B}/{s}/3-gelation"
    gs, gp, gi, L, R = M.load(f"{G}/Gelation-BD.gsd,{G}/Gelation-BD-part02.gsd")
    es, ep, ei, _, _ = M.load(f"{B}/{s}/2-equilibrium/Equilibrium-BD.gsd")

    def D_sec(steps, pos, img, frac):
        _, _, tau, msd, _, _ = M.late_slope(steps, pos, img, L, frac=frac)
        return msd[-1] / (6.0 * tau[-1])

    D_eq = D_sec(es, ep, ei, 1.0)
    gel0 = gs[0]
    rec = {}
    for ext in (10, 20, 30):
        k = int(np.searchsorted(gs, gel0 + ext * 10_000_000)) + 1
        if k > len(gs):
            continue
        D_gel = D_sec(gs[:k], gp[:k], gi[:k], 0.25)
        rec[int(gs[k - 1] - gel0)] = {"D_gel": D_gel, "ratio": D_eq / D_gel}
    out[s] = {"D_eq": D_eq, "by_steps": rec}
    print(s, {k: round(v["ratio"], 1) for k, v in rec.items()}, flush=True)

json.dump(out, open(f"{B}/arrest_seeds_D_trunc.json", "w"), indent=1)
print("WROTE", f"{B}/arrest_seeds_D_trunc.json")
