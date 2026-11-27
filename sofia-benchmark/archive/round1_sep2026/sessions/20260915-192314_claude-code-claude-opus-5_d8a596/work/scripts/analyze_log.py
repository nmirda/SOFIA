#!/usr/bin/env python3
"""Catalog analysis: log_analysis. Thermodynamic trace over time.

Reads the quantities the simulation logged into the GSD and checks that the
thermostat actually held kT and that the potential energy settled. Log keys are
discovered at runtime rather than hard-coded, so a trajectory that logged
different quantities reports what is missing instead of crashing.

Per the catalog pitfall, the FULL per-frame series is emitted, not just the
summary statistics -- fig_thermo.png needs the whole trace.
"""
import argparse, json
import numpy as np
import gsd.hoomd

p = argparse.ArgumentParser()
p.add_argument("--input_gsd", required=True)
p.add_argument("--kT", type=float, default=None, help="requested kT")
p.add_argument("--max_kT_drift", type=float, default=0.25)
p.add_argument("--label", default="")
a = p.parse_args()

series, steps = {}, []
with gsd.hoomd.open(a.input_gsd, mode="r") as traj:
    if len(traj) == 0:
        print(json.dumps({"error": "no frames"}))
        raise SystemExit(0)
    available = sorted((traj[0].log or {}).keys())
    for fr in traj:
        steps.append(int(fr.configuration.step))
        for k, v in (fr.log or {}).items():
            arr = np.asarray(v).ravel()
            if arr.size == 1:
                series.setdefault(k, []).append(float(arr[0]))

steps = np.asarray(steps)


def pick(*needles):
    for k in series:
        if any(nd in k.lower() for nd in needles):
            return k
    return None


def stats(key):
    if key is None:
        return None
    v = np.asarray(series[key])
    half = max(1, len(v) // 2)
    return {"key": key, "mean": round(float(v.mean()), 6),
            "std": round(float(v.std()), 6),
            "first": round(float(v[0]), 6), "last": round(float(v[-1]), 6),
            "mean_second_half": round(float(v[half:].mean()), 6)}


kt_key = pick("kinetic_temperature")
pe_key = pick("potential_energy")
ke_key = pick("kinetic_energy")
pr_key = pick("pressure")
tps_key = pick("tps")

out = {
    "file": a.input_gsd,
    "label": a.label,
    "n_frames": int(len(steps)),
    "step_range": [int(steps[0]), int(steps[-1])],
    "logged_quantities_available": available,
    "kinetic_temperature_mean": (stats(kt_key) or {}).get("mean"),
    "pressure_mean": (stats(pr_key) or {}).get("mean"),
    "tps": (stats(tps_key) or {}).get("last"),
    "kinetic_temperature": stats(kt_key),
    "potential_energy": stats(pe_key),
    "kinetic_energy": stats(ke_key),
    "pressure": stats(pr_key),
    "tps_stats": stats(tps_key),
    "missing": [n for n, k in [("kinetic_temperature", kt_key),
                               ("potential_energy", pe_key),
                               ("kinetic_energy", ke_key),
                               ("pressure", pr_key)] if k is None],
}

checks, verdict = [], "ok"
if kt_key and a.kT:
    meas = out["kinetic_temperature"]["mean_second_half"]
    drift = abs(meas - a.kT) / a.kT
    ok = drift <= a.max_kT_drift
    checks.append({"check": "kT_held", "pass": bool(ok),
                   "requested_kT": a.kT, "measured_kT": meas,
                   "relative_drift": round(drift, 4)})
    out["kT_drift_vs_target"] = round(drift, 4)
    if not ok:
        verdict = "temperature_off"

if pe_key:
    v = np.asarray(series[pe_key])
    q = max(1, len(v) // 4)
    early, late = float(v[:q].mean()), float(v[-q:].mean())
    dropped = late < early
    # still falling at the end -> structure has not finished forming
    tail_slope = float(np.polyfit(np.arange(q), v[-q:], 1)[0]) if q > 2 else 0.0
    rel_tail = abs(tail_slope) * q / max(abs(late), 1e-12)
    checks.append({"check": "potential_energy_settled",
                   "pass": bool(rel_tail < 0.02),
                   "early_mean": round(early, 4), "late_mean": round(late, 4),
                   "dropped": bool(dropped),
                   "tail_relative_change": round(rel_tail, 5)})
    out["potential_energy_trend"] = (
        "settled" if rel_tail < 0.02 else ("still_falling" if tail_slope < 0 else "still_rising"))
    out["potential_energy_tail_relative_change"] = round(rel_tail, 5)
    if rel_tail >= 0.02 and verdict == "ok":
        verdict = "still_evolving"

# FULL per-frame series -- fig_thermo.png is built from this, not from the means
out["series"] = {"timestep": [int(s) for s in steps]}
for name, key in [("kinetic_temperature", kt_key), ("potential_energy", pe_key),
                  ("kinetic_energy", ke_key), ("pressure", pr_key), ("tps", tps_key)]:
    if key is not None:
        out["series"][name] = [round(float(x), 8) for x in series[key]]

out["checks"] = checks
out["verdict"] = verdict
print(json.dumps(out, indent=1))
