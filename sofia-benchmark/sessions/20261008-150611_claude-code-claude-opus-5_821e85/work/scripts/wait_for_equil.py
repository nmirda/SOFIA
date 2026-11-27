"""Block until the cached equilibrium starts a spec needs are on disk.

Parallel sweep shards share seeds, so they must not each build the cache: they
would race.  prebuild_equil.py builds them in one job; the shards call this
first and simply wait.  Writing of each cache file is atomic (os.replace), so
seeing the path is enough.
"""

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import dpd_solvent  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--cache", default="outputs/equil")
    ap.add_argument("--timeout", type=float, default=7200.0)
    ap.add_argument("--poll", type=float, default=15.0)
    args = ap.parse_args()

    with open(args.spec) as fh:
        spec = json.load(fh)

    needed = set()
    for item in spec:
        if item.get("equil_at_target_kT"):
            continue  # built by the run itself; seeds are unique there
        needed.add(dpd_solvent.equil_cache_path(
            item.get("n_particles", 300), item["seed"], args.cache,
            item.get("equil_time", 500.0),
            item.get("equil_kT", dpd_solvent.EQUIL_KT)))

    t0 = time.time()
    while True:
        missing = [p for p in sorted(needed) if not os.path.exists(p)]
        if not missing:
            print(f"all {len(needed)} equilibrium starts present "
                  f"(waited {time.time()-t0:.0f}s)", flush=True)
            return 0
        if time.time() - t0 > args.timeout:
            print(f"TIMEOUT after {args.timeout}s, still missing:", flush=True)
            for p in missing:
                print("  " + p, flush=True)
            return 1
        print(f"waiting for {len(missing)}/{len(needed)} starts "
              f"({time.time()-t0:.0f}s elapsed)", flush=True)
        time.sleep(args.poll)


if __name__ == "__main__":
    sys.exit(main())
