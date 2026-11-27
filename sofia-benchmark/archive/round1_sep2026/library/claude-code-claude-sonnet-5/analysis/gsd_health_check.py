import gsd.hoomd
import numpy as np
import json
import sys

def check(path, expected_period=10_000, expected_total_steps=5_000_000):
    with gsd.hoomd.open(path, 'r') as f:
        n_frames = len(f)
        first_step = f[0].configuration.step
        last_step = f[-1].configuration.step
        has_nan = False
        # sample every 25th frame plus first/last for NaN/inf check
        idxs = sorted(set(list(range(0, n_frames, max(1, n_frames // 20))) + [0, n_frames - 1]))
        for i in idxs:
            pos = f[i].particles.position
            if not np.all(np.isfinite(pos)):
                has_nan = True
                break
    expected_frames = expected_total_steps // expected_period + 1
    verdict = "OK" if (n_frames == expected_frames and not has_nan
                       and first_step == 0 if 'init' in path else True) else "CHECK"
    if n_frames != expected_frames:
        verdict = "INCOMPLETE"
    if has_nan:
        verdict = "NAN_DETECTED"
    return {
        "path": path,
        "n_frames": n_frames,
        "expected_frames": expected_frames,
        "first_step": int(first_step),
        "last_step": int(last_step),
        "has_nan": has_nan,
        "verdict": verdict,
    }

if __name__ == "__main__":
    results = {
        "equilibrium": check("equilibrium.gsd"),
        "gelation": check("gelation.gsd"),
    }
    print(json.dumps(results, indent=2))
    with open("outputs_gsd_health.json", "w") as fh:
        json.dump(results, fh, indent=2)
