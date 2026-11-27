"""gsd_health check for task bd-gel-phi010: did the run actually write usable
frames? Run on both the equilibration (D0=0) and gelation (D0=20kT) trajectories.
"""
import json
import sys

import gsd.hoomd
import numpy as np

FILES = {
    "equilibrium": dict(path="outputs/Equilibrium-BD.gsd", period=5000),
    "gel": dict(path="outputs/Gelation-BD.gsd", period=20000),
}

results = {}
for label, info in FILES.items():
    path = info["path"]
    period = info["period"]
    with gsd.hoomd.open(path, mode="r") as f:
        n_frames = len(f)
        first_step = int(f[0].configuration.step)
        last_step = int(f[-1].configuration.step)
        expected_frames = (last_step - first_step) // period + 1
        has_nan = False
        sample_idxs = sorted(set([0, n_frames // 4, n_frames // 2, (3 * n_frames) // 4, n_frames - 1]))
        for idx in sample_idxs:
            pos = f[idx].particles.position
            if not np.all(np.isfinite(pos)):
                has_nan = True
                break
    ok = (n_frames == expected_frames) and not has_nan
    results[label] = dict(
        path=path, n_frames=n_frames, expected_frames=int(expected_frames),
        first_step=first_step, last_step=last_step, has_nan=has_nan,
        verdict="OK" if ok else "PROBLEM (frame count mismatch or NaN found)",
    )

with open("outputs/gsd_health.json", "w") as fh:
    json.dump(results, fh, indent=2)

print(json.dumps(results, indent=2))
