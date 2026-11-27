"""Post-hoc equilibration analysis for outputs/Equilibrium-BD.gsd, task
bd-gel-phi010. Follows postprocessing_catalog(name="equilibration"):
stopping criterion is overlap count == 0 sustained for >=10 consecutive
written frames; coordination number is checked against the random-placement
expectation for the run's own density; kinetic temperature is a
correctness check only.
"""
import json

import gsd.hoomd
import numpy as np

from structure_lib import count_overlaps, mean_coordination, clusters_and_percolation
from log_lib import LOG_KT, get_scalar

R = 1.0
BOND_CUTOFF = 2 * R + 0.1
NEED_CONSECUTIVE = 10
PATH = "outputs/Equilibrium-BD.gsd"


def native(x):
    if isinstance(x, (np.floating,)):
        return float(x)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    if isinstance(x, dict):
        return {k: native(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [native(v) for v in x]
    return x


rows = []
with gsd.hoomd.open(PATH, mode="r") as f:
    nframes = len(f)
    L = None
    for idx in range(nframes):
        snap = f[idx]
        pos = snap.particles.position
        L = snap.configuration.box[0]
        step = snap.configuration.step
        n_over, max_pen = count_overlaps(pos, L, R, tol=1e-6)
        Z, _ = mean_coordination(pos, L, BOND_CUTOFF)
        res = clusters_and_percolation(pos, L, BOND_CUTOFF)
        kT_meas = get_scalar(snap, LOG_KT)

        rows.append(dict(
            frame=idx, step=int(step), n_overlaps=n_over, max_pen=float(max_pen),
            Z=Z, largest_cluster_fraction=res["largest_cluster_fraction"],
            n_clusters=res["n_clusters"], kT_meas=kT_meas,
        ))

N = 500
V1 = (4.0 / 3.0) * np.pi * R ** 3
number_density = N / (L ** 3)
Z_random = number_density * (4.0 / 3.0) * np.pi * BOND_CUTOFF ** 3

overlap_series = [r["n_overlaps"] for r in rows]

equilibrated_at_step = None
for i in range(len(overlap_series) - NEED_CONSECUTIVE + 1):
    window = overlap_series[i:i + NEED_CONSECUTIVE]
    if all(v == 0 for v in window):
        equilibrated_at_step = rows[i]["step"]
        break

post_rows = [r for r in rows if equilibrated_at_step is not None and r["step"] >= equilibrated_at_step]
Z_measured = float(np.mean([r["Z"] for r in post_rows])) if post_rows else None
lcf_post = [r["largest_cluster_fraction"] for r in post_rows] if post_rows else []
kT_vals = [r["kT_meas"] for r in rows if r["kT_meas"] is not None]

result = dict(
    path=PATH,
    n_frames=len(rows),
    box_L=L,
    number_density=number_density,
    bond_cutoff=BOND_CUTOFF,
    Z_random_expectation=Z_random,
    equilibrated_at_step=equilibrated_at_step,
    Z_measured_post_equilibration=Z_measured,
    largest_cluster_fraction_post_equilibration_mean=float(np.mean(lcf_post)) if lcf_post else None,
    largest_cluster_fraction_post_equilibration_max=float(np.max(lcf_post)) if lcf_post else None,
    kT_target=0.1,
    kT_measured_mean=float(np.mean(kT_vals)) if kT_vals else None,
    kT_measured_min=float(np.min(kT_vals)) if kT_vals else None,
    kT_measured_max=float(np.max(kT_vals)) if kT_vals else None,
    overlap_history=[dict(step=r["step"], n_overlaps=r["n_overlaps"]) for r in rows],
    kT_series=[dict(step=r["step"], kT=r["kT_meas"]) for r in rows],
)

verdict_bits = []
if equilibrated_at_step is not None:
    verdict_bits.append("overlaps reached 0 and stayed 0 for >=%d frames starting at step %d" %
                         (NEED_CONSECUTIVE, equilibrated_at_step))
else:
    verdict_bits.append("overlap criterion NOT satisfied within the run")
if Z_measured is not None and Z_random > 0:
    ratio = Z_measured / Z_random
    verdict_bits.append("Z_measured=%.4f vs Z_random=%.4f (ratio %.2f) -- %s" %
                         (Z_measured, Z_random, ratio,
                          "below random as expected for excluded volume" if ratio < 1 else
                          "AT/ABOVE random -- suspicious, system may not have explored"))
if lcf_post:
    verdict_bits.append("largest_cluster_fraction post-equilibration mean=%.4f max=%.4f (should be small, no attraction)" %
                         (np.mean(lcf_post), np.max(lcf_post)))
if kT_vals:
    verdict_bits.append("kT measured range [%.4f, %.4f] vs target %.2f" % (min(kT_vals), max(kT_vals), 0.1))
result["verdict"] = "; ".join(verdict_bits)

result = native(result)

with open("outputs/equilibration_analysis.json", "w") as fh:
    json.dump(result, fh, indent=2)

print(json.dumps({k: v for k, v in result.items() if k not in ("overlap_history", "kT_series")}, indent=2))
print("Wrote outputs/equilibration_analysis.json")
