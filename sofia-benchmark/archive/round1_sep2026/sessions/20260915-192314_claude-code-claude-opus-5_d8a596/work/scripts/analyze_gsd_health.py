#!/usr/bin/env python3
"""Catalog analysis: gsd_health. File integrity before any physics.

Reports n_frames, expected_frames, first/last step, NaN presence, verdict.
A job can exit 0 having written a header and no usable frames, so this runs
before anything else.
"""
import argparse, json
import numpy as np
import gsd.hoomd

p = argparse.ArgumentParser()
p.add_argument("--input_gsd", required=True)
p.add_argument("--expected_steps", type=int, default=None)
p.add_argument("--period", type=int, default=None)
p.add_argument("--sample_frames", type=int, default=12)
p.add_argument("--label", default="")
a = p.parse_args()

out = {"file": a.input_gsd, "label": a.label}
with gsd.hoomd.open(a.input_gsd, mode="r") as traj:
    n = len(traj)
    out["n_frames"] = n
    if n == 0:
        print(json.dumps({**out, "verdict": "crashed",
                          "detail": "no frames written"}, indent=1))
        raise SystemExit(0)

    f0, fN = traj[0], traj[n - 1]
    out["first_step"] = int(f0.configuration.step)
    out["last_step"] = int(fN.configuration.step)
    out["steps_covered"] = out["last_step"] - out["first_step"]
    out["N"] = int(fN.particles.N)
    out["box_L"] = [round(float(x), 4) for x in fN.configuration.box[:3]]
    out["has_image_flags"] = fN.particles.image is not None

    if a.expected_steps and a.period:
        # write_at_start=True adds the initial frame
        expected = a.expected_steps // a.period + 1
        out["expected_frames"] = expected
        out["frames_complete"] = (n >= expected)

    idx = np.unique(np.linspace(0, n - 1, min(a.sample_frames, n)).astype(int))
    bad = []
    for i in idx:
        pos = np.asarray(traj[int(i)].particles.position, dtype=float)
        if not np.isfinite(pos).all():
            bad.append(int(i))
    out["frames_sampled"] = [int(i) for i in idx]
    out["frames_with_nan_or_inf"] = bad
    out["has_nan"] = bool(bad)

ok_frames = out.get("frames_complete", True)
if out["has_nan"]:
    out["verdict"] = "crashed"
elif not ok_frames:
    out["verdict"] = "truncated"
elif not out["has_image_flags"]:
    out["verdict"] = "usable_but_no_image_flags"
else:
    out["verdict"] = "healthy"

print(json.dumps(out, indent=1))
