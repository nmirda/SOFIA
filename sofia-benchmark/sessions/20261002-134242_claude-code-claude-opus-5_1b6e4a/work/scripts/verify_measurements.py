#!/usr/bin/env python3
"""
Targeted re-measurements for the gsd-verify task.

Purpose: now that the scripts are known, check the claims that decide how my
blind diagnosis should be scored, and work out what measurement WOULD have
caught each miss.

  (Q1) Type ordering: is typeid 0 == 'A' == solvent?  This decides whether
       file 2's injected A-A D0 is reachable by the evaluator at all.
       EvaluatorPairDPDThermoDPDMorse::evalForceEnergyThermo branches on
       `if (typei == 0 || typej == 0)` -> conservative DPD only, D0 unused.

  (Q2) File 2 vs files 1/5/6 (identical A-A parameters except D0): is the
       solvent structure distinguishable?  If not, file 2's defect left no
       trace in the trajectory and was undetectable in principle.

  (Q3) Boltzmann inversion of the colloid-colloid pair distribution,
       w(r) = -kT ln g(r), for files 1, 2, 9.  A *barrier* rising at contact
       is the fingerprint of a negated D0 (file 1) / a long-ranged negative
       Morse (file 9); "no attraction" would instead be flat.  This is the
       measurement that would have caught files 1 and 9, and I did not do it.

  (Q4) The colloid-colloid separation floor in file 3.  If the B-B neighbour
       cutoff is r_c = 1.0 instead of r_c + 2R = 3.0, interpenetration should
       run freely down to a hard floor at exactly r = 1.0 and stop there.

Memory note: the solvent has 5272 particles, so the full (N,N,3) displacement
array is ~670 MB per frame and gets the process killed. Pair distances are
histogrammed in row-blocks instead.

Writes outputs/verify_measurements.json and figures/fig_verify.png.
"""

import json
import math
import os

import gsd.hoomd
import numpy as np

BASE = "/projects/props/Narges/agent-benchmark/gsd_analysis"
KT = 0.1

os.makedirs("outputs", exist_ok=True)
os.makedirs("figures", exist_ok=True)

out = {}


def frames(n):
    return gsd.hoomd.open(os.path.join(BASE, str(n), "Gelation-DPD.gsd"), mode="r")


# ---------------------------------------------------------------- Q1: typeids
with frames(2) as t:
    f0 = t[0]
    types = list(f0.particles.types)
    tid = np.asarray(f0.particles.typeid)
    diam = np.asarray(f0.particles.diameter)
    mass = np.asarray(f0.particles.mass)
    out["Q1_type_order"] = {
        "types_in_order": types,
        "counts": {ty: int((tid == i).sum()) for i, ty in enumerate(types)},
        "typeid0_name": types[0],
        "diameter_of_typeid0": float(np.unique(diam[tid == 0])[0]),
        "mass_of_typeid0": float(np.unique(mass[tid == 0])[0]),
        "diameter_of_typeid1": float(np.unique(diam[tid == 1])[0]),
        "mass_of_typeid1": float(np.unique(mass[tid == 1])[0]),
    }
assert types[0] == "A", types


def hist_pairs(pos, L, edges, block=256):
    """Histogram of all i<j minimum-image pair distances, in row blocks."""
    n = len(pos)
    h = np.zeros(len(edges) - 1, dtype=np.int64)
    for s in range(0, n, block):
        e = min(s + block, n)
        d = pos[s:e, None, :] - pos[None, :, :]
        d -= L * np.round(d / L)
        r = np.sqrt((d ** 2).sum(-1))
        # keep only j > i to count each pair once
        rows = np.arange(s, e)[:, None]
        cols = np.arange(n)[None, :]
        r = r[cols > rows]
        h += np.histogram(r, bins=edges)[0]
    return h


def all_pairs_small(pos, L):
    """Full pair-distance vector; only for the 105 colloids."""
    d = pos[:, None, :] - pos[None, :, :]
    d -= L * np.round(d / L)
    r = np.sqrt((d ** 2).sum(-1))
    iu = np.triu_indices(len(pos), 1)
    return r[iu]


def gofr(n, which, rmax, nbins, nframes):
    """g(r) averaged over the last nframes, ideal-gas normalisation."""
    with frames(n) as t:
        nf = len(t)
        edges = np.linspace(0.0, rmax, nbins + 1)
        shell = (4.0 / 3.0) * math.pi * (edges[1:] ** 3 - edges[:-1] ** 3)
        acc = np.zeros(nbins)
        used = 0
        for i in range(max(0, nf - nframes), nf):
            fr = t[i]
            L = float(fr.configuration.box[0])
            tid = np.asarray(fr.particles.typeid)
            pos = np.asarray(fr.particles.position, dtype=float)
            sel = np.where(tid == which)[0]
            N = len(sel)
            h = hist_pairs(pos[sel], L, edges)
            rho = N / L ** 3
            acc += h / (0.5 * N * rho * shell)
            used += 1
        return 0.5 * (edges[1:] + edges[:-1]), acc / used, used


# ------------------------------------- Q2: file 2 vs 1/5/6, solvent structure
# Files 1, 3, 5, 6 all have the baseline A-A block (A0 = 25kT/r_c, D0 = 0).
# File 2 differs ONLY by D0 = 12kT on the A-A pair. If the evaluator ignores
# D0 for solvent pairs, file 2's solvent g(r) must be statistically identical.
q2 = {}
for n in (1, 2, 5, 6):
    r, g, used = gofr(n, 0, rmax=3.0, nbins=120, nframes=5)
    q2[str(n)] = {"frames_used": used,
                  "first_peak_r": float(r[np.argmax(g)]),
                  "first_peak_g": float(g.max()),
                  "sum_g_below_0p5": float(g[r < 0.5].sum()),
                  "r_first_nonzero": float(r[g > 0][0]) if (g > 0).any() else None,
                  "_r": r.tolist(), "_g": g.tolist()}
diffs = {}
for a in ("1", "5", "6"):
    d = np.abs(np.array(q2["2"]["_g"]) - np.array(q2[a]["_g"]))
    diffs[f"2_vs_{a}_max_abs_dg"] = float(d.max())
    diffs[f"2_vs_{a}_rms_dg"] = float(np.sqrt((d ** 2).mean()))
for a, b in (("1", "5"), ("1", "6"), ("5", "6")):
    d = np.abs(np.array(q2[a]["_g"]) - np.array(q2[b]["_g"]))
    diffs[f"{a}_vs_{b}_max_abs_dg"] = float(d.max())
    diffs[f"{a}_vs_{b}_rms_dg"] = float(np.sqrt((d ** 2).mean()))
out["Q2_solvent_gofr"] = {
    "per_file": {k: {kk: vv for kk, vv in v.items() if not kk.startswith("_")}
                 for k, v in q2.items()},
    "differences": diffs,
}

# ------------------------------- Q3: Boltzmann inversion, colloid-colloid g(r)
q3 = {}
for n in (1, 2, 9):
    r, g, used = gofr(n, 1, rmax=6.0, nbins=120, nframes=20)
    with np.errstate(divide="ignore", invalid="ignore"):
        wkt = -np.log(g)                      # w(r)/kT
    ok = (g > 0) & (r > 1.5) & (r < 4.0)
    q3[str(n)] = {
        "frames_used": used,
        "first_peak_r": float(r[np.argmax(g)]),
        "first_peak_g": float(g.max()),
        "r_closest_resolved": float(r[g > 0][0]) if (g > 0).any() else None,
        "max_w_over_kT_in_1p5_to_4": float(np.nanmax(wkt[ok])) if ok.any() else None,
        "r_at_max_w": float(r[ok][np.nanargmax(wkt[ok])]) if ok.any() else None,
        "min_w_over_kT_in_1p5_to_4": float(np.nanmin(wkt[ok])) if ok.any() else None,
        "r_at_min_w": float(r[ok][np.nanargmin(wkt[ok])]) if ok.any() else None,
        "_r": r.tolist(),
        "_wkt": [None if not np.isfinite(x) else float(x) for x in wkt],
        "_g": g.tolist(),
    }
out["Q3_boltzmann_inversion"] = {
    k: {kk: vv for kk, vv in v.items() if not kk.startswith("_")}
    for k, v in q3.items()}

# Analytic Morse for the parameters the scripts actually used, for comparison:
# U(h) = D0 [exp(-2 a h) - 2 exp(-a h)], h = r - 2R
h = np.linspace(0.0, 1.5, 1500)
U1 = (-12.0 * KT) * (np.exp(-2 * 30.0 * h) - 2 * np.exp(-30.0 * h))
U9 = (-60.0 * KT) * (np.exp(-2 * 3.0 * h) - 2 * np.exp(-3.0 * h))


def h_where_below(U, thresh_kT):
    m = (U / KT) < thresh_kT
    return float(h[np.argmax(m)]) if m.any() else None


out["Q3_analytic_from_scripts"] = {
    "file1_D0_kT": -12.0, "file1_alpha": 30.0,
    "file1_barrier_at_contact_kT": float(U1[0] / KT),
    "file1_h_where_barrier_below_1kT": h_where_below(U1, 1.0),
    "file1_r_where_barrier_below_1kT": (
        None if h_where_below(U1, 1.0) is None else 2.0 + h_where_below(U1, 1.0)),
    "file9_D0_kT": -60.0, "file9_alpha": 3.0,
    "file9_barrier_at_contact_kT": float(U9[0] / KT),
    "file9_h_where_barrier_below_1kT": h_where_below(U9, 1.0),
    "file9_r_where_barrier_below_1kT": (
        None if h_where_below(U9, 1.0) is None else 2.0 + h_where_below(U9, 1.0)),
    "note": "U(h)=D0[exp(-2ah)-2exp(-ah)] with D0 negative -> pure repulsive barrier",
}

# ------------------------------------ Q4: colloid separation floor, file 3
q4 = {}
for n in (2, 3):
    with frames(n) as t:
        nf = len(t)
        mins, late = [], []
        for i in range(nf):
            fr = t[i]
            L = float(fr.configuration.box[0])
            tid = np.asarray(fr.particles.typeid)
            pos = np.asarray(fr.particles.position, dtype=float)
            r = all_pairs_small(pos[tid == 1], L)
            mins.append(float(r.min()))
            if i >= nf - 20:
                late.append(r[r < 3.5])
        late = np.concatenate(late)
        q4[str(n)] = {
            "frames": nf,
            "min_separation_any_frame": float(np.min(mins)),
            "n_pairs_below_0p95": int((late < 0.95).sum()),
            "n_pairs_0p95_to_1p00": int(((late >= 0.95) & (late < 1.00)).sum()),
            "n_pairs_1p00_to_1p05": int(((late >= 1.00) & (late < 1.05)).sum()),
            "n_pairs_1p05_to_1p50": int(((late >= 1.05) & (late < 1.50)).sum()),
            "n_pairs_1p50_to_1p99": int(((late >= 1.50) & (late < 1.99)).sum()),
            "n_pairs_above_1p99": int((late >= 1.99).sum()),
        }
out["Q4_separation_floor"] = q4

with open("outputs/verify_measurements.json", "w") as fh:
    json.dump(out, fh, indent=2)

# -------------------------------------------------------------------- figure
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

fig, ax = plt.subplots(1, 3, figsize=(17.5, 5.4))

# A -- solvent g(r): file 2 against the three files with the baseline A-A block
for n, c in (("1", "#4C78A8"), ("5", "#59A14F"), ("6", "#B07AA1")):
    ax[0].plot(q2[n]["_r"], q2[n]["_g"], color=c, lw=1.3,
               label=f"file {n}   A-A D0 = 0")
ax[0].plot(q2["2"]["_r"], q2["2"]["_g"], color="#E15759", lw=2.4, ls="--",
           label="file 2   A-A D0 = 12 kT")
m_def = max(diffs[f"2_vs_{a}_max_abs_dg"] for a in ("1", "5", "6"))
m_base = max(diffs[f"{a}_vs_{b}_max_abs_dg"]
             for a, b in (("1", "5"), ("1", "6"), ("5", "6")))
ax[0].set_xlabel("r   (solvent-solvent separation)")
ax[0].set_ylabel("g(r)")
ax[0].set_title("A   file 2's injected A-A attraction leaves no trace\n"
                f"max |$\\Delta$g| vs baseline = {m_def:.3f};  "
                f"baseline-to-baseline spread = {m_base:.3f}", fontsize=10)
ax[0].legend(fontsize=8, loc="upper left")
ax[0].grid(alpha=0.3)

# B -- Boltzmann inversion: the measurement I did not make
for n, c, lab in (("2", "#59A14F", "file 2   D0 = +12 kT, $\\alpha$=30: well at contact"),
                  ("1", "#E15759", "file 1   D0 = -12 kT, $\\alpha$=30: barrier"),
                  ("9", "#F28E2B", "file 9   D0 = -60 kT, $\\alpha$=3: long barrier")):
    r = np.array(q3[n]["_r"], dtype=float)
    w = np.array([np.nan if x is None else x for x in q3[n]["_wkt"]], dtype=float)
    ax[1].plot(r, w, color=c, lw=1.9, label=lab)
ax[1].axhline(0, color="k", lw=0.8)
ax[1].axvline(2.0, color="k", ls=":", lw=1.0)
ax[1].set_xlim(1.6, 5.0)
ax[1].annotate("contact, 2R", xy=(2.0, 0), xytext=(2.15, 2.2), fontsize=8,
               arrowprops=dict(arrowstyle="->", lw=0.8))
ax[1].set_xlabel("r   (colloid-colloid separation)")
ax[1].set_ylabel(r"$w(r)/k_BT \;=\; -\ln g(r)$")
ax[1].set_title("B   the measurement I did not make: Boltzmann inversion\n"
                "separates 'repulsive barrier' from 'attraction absent'",
                fontsize=10)
ax[1].legend(fontsize=8, loc="upper right")
ax[1].grid(alpha=0.3)

# C -- file 3's separation floor sits at the truncated cutoff r_c = 1.0
labels = ["<0.95", "0.95-1.00", "1.00-1.05", "1.05-1.50", "1.50-1.99", ">=1.99"]
keys = ["n_pairs_below_0p95", "n_pairs_0p95_to_1p00", "n_pairs_1p00_to_1p05",
        "n_pairs_1p05_to_1p50", "n_pairs_1p50_to_1p99", "n_pairs_above_1p99"]
x = np.arange(len(labels))
ax[2].bar(x - 0.2, [q4["2"][k] for k in keys], width=0.4, color="#59A14F",
          label="file 2   r_cut(B,B) = r_c + 2R = 3.0")
ax[2].bar(x + 0.2, [q4["3"][k] for k in keys], width=0.4, color="#E15759",
          label="file 3   r_cut(B,B) = r_c = 1.0")
ax[2].set_yscale("symlog", linthresh=1)
ax[2].set_xticks(x)
ax[2].set_xticklabels(labels, fontsize=8, rotation=20)
ax[2].set_xlabel("colloid-colloid centre separation")
ax[2].set_ylabel("pair count, last 20 frames")
ax[2].set_title("C   file 3 interpenetrates freely down to a hard floor at\n"
                f"r = {q4['3']['min_separation_any_frame']:.3f}, i.e. the "
                "truncated neighbour cutoff r_c = 1.0", fontsize=10)
ax[2].legend(fontsize=8, loc="upper left")
ax[2].grid(alpha=0.3, axis="y")

fig.suptitle("gsd-verify: the three measurements that decide the scoring",
             fontsize=12)
fig.tight_layout()
fig.savefig("figures/fig_verify.png", dpi=140)
print("WROTE outputs/verify_measurements.json and figures/fig_verify.png")
print(json.dumps(out["Q1_type_order"], indent=2))
print(json.dumps(out["Q2_solvent_gofr"]["differences"], indent=2))
print(json.dumps(out["Q3_boltzmann_inversion"], indent=2))
print(json.dumps(out["Q3_analytic_from_scripts"], indent=2))
print(json.dumps(out["Q4_separation_floor"], indent=2))
