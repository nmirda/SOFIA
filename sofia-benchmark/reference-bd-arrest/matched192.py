import sys, numpy as np, gsd.hoomd
sys.path.insert(0, "/projects/props/Narges/agent-benchmark/reference-bd-arrest")
from ref_arrest import late_slope
B = "/projects/props/Narges/agent-benchmark/reference-bd-arrest"
N_GEL = 193        # frames 0..192 = 1.92e6 gelation steps, the length of the DPD run
def load(p, n=None):
    with gsd.hoomd.open(p, "r") as t:
        k = len(t) if n is None else min(n, len(t))
        L = float(t[0].configuration.box[0])
        st = np.array([t[i].configuration.step for i in range(k)])
        pos = np.stack([t[i].particles.position for i in range(k)])
        img = np.stack([t[i].particles.image for i in range(k)])
    return st, pos, img, L
for s in ("seed101", "seed202", "seed303"):
    gs, gp, gi, L = load(f"{B}/{s}/3-gelation/Gelation-BD.gsd", N_GEL)
    es, ep, ei, _ = load(f"{B}/{s}/2-equilibrium/Equilibrium-BD.gsd")
    sl, _, tau, msd, norig, nfit = late_slope(gs, gp, gi, L)
    _, _, te, me, _, _ = late_slope(es, ep, ei, L, frac=1.0)
    Dg = msd[-1] / (6 * tau[-1]); De = me[-1] / (6 * te[-1])
    print("%s gelsteps=%d slope=%.3f pts=%d origins=%d Dratio=%.1f" % (
        s, gs[-1] - gs[0], sl, nfit, norig, De / Dg), flush=True)
