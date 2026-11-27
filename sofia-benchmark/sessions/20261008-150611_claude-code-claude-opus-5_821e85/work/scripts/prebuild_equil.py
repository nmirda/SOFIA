"""Build every cached equilibrium start-configuration up front, in ONE job.

The sweep is run as several parallel shards that share seeds, so if each shard
built the cache lazily they would race on the same file.  This job builds them
all first; afterwards every shard finds the file present and only reads it.
"""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import hoomd  # noqa: E402

import dpd_solvent  # noqa: E402

CACHE = "outputs/equil"
EQUIL_TIME = 500.0

# (N, seeds) pairs covering every study
WANTED = [
    (300, [2000 + 97 * s for s in range(5)]),    # main sweep
    (300, [3000 + 97 * s for s in range(3)]),    # timestep study
    (300, [4000 + 97 * s for s in range(3)]),    # finite-size study, N=300
    (600, [4000 + 97 * s for s in range(3)]),
    (1200, [4000 + 97 * s for s in range(3)]),
    (2400, [4000 + 97 * s for s in range(3)]),
    (4800, [4000 + 97 * s for s in range(3)]),
    (300, [5000 + 97 * s for s in range(3)]),    # DPDMorse vs DPD
    (300, [6000 + 97 * s for s in range(3)]),    # long runs
    (300, [7000 + 97 * s for s in range(3)]),    # equilibration check
]


def main():
    os.makedirs(CACHE, exist_ok=True)
    dev = hoomd.device.CPU()
    tau = dpd_solvent.struct_relax_time(dpd_solvent.EQUIL_KT)
    print(f"equilibrating at kT={dpd_solvent.EQUIL_KT} for {EQUIL_TIME} time "
          f"units = {EQUIL_TIME/tau:.0f} structural relaxation times "
          f"(tau_struct = {tau:.4f})", flush=True)
    n = 0
    for N, seeds in WANTED:
        for s in seeds:
            p = dpd_solvent.equil_cache_path(N, s, CACHE, EQUIL_TIME)
            if os.path.exists(p):
                print(f"  cached  {p}", flush=True)
                continue
            t0 = time.time()
            dpd_solvent.equilibrate(N, s, p, EQUIL_TIME,
                                    dpd_solvent.EQUIL_KT,
                                    dpd_solvent.EQUIL_DT,
                                    dpd_solvent.EQUIL_PAIR, dev)
            n += 1
            print(f"  built   {p}  ({time.time()-t0:.1f}s)", flush=True)
    print(f"done, {n} new configurations", flush=True)


if __name__ == "__main__":
    main()
