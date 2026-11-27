"""Generate the run-spec JSON files consumed by run_sweep.py."""

import argparse
import json
import os

import numpy as np

import dpd_solvent

OUT = "specs"


def write(name, spec):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    with open(p, "w") as fh:
        json.dump(spec, fh, indent=1)
    print(f"{p}: {len(spec)} runs")
    return p


def t(s):
    return s.replace("+", "").replace(".", "p").replace("-", "m")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["sweep", "dt", "size", "pair", "long",
                                     "equilcheck"])
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--chunks", type=int, default=1)
    args = ap.parse_args()

    if args.what == "sweep":
        # 2 points per decade from 1e-6 to 1e1, plus a denser block over the
        # band where the four experimental targets are expected to land.
        coarse = list(np.arange(-6.0, 1.01, 0.5))
        dense = list(np.arange(-5.5, -1.49, 0.25))
        exps = sorted(set(round(float(e), 6) for e in coarse + dense))
        spec = []
        for e in exps:
            kT = float(10.0 ** e)
            for s in range(args.seeds):
                spec.append(dict(tag=t(f"sw_kT{kT:.6g}_s{s}"),
                                 kT=kT, seed=2000 + 97 * s))
        n = args.chunks
        for i in range(n):
            write(f"sweep_{i}.json", spec[i::n])

    elif args.what == "dt":
        spec = []
        for kT in [1.0, 0.01, 1e-4]:
            for dt in [0.002, 0.005, 0.01, 0.02, 0.04]:
                for s in range(3):
                    spec.append(dict(
                        tag=t(f"dts_kT{kT:g}_dt{dt:g}_s{s}"),
                        kT=kT, seed=3000 + 97 * s, dt=dt,
                        steps=int(round(1000.0 / dt))))
        write("dt.json", spec)

    elif args.what == "size":
        spec = []
        for kT in [1.0, 0.01, 1e-4]:
            for N in [300, 600, 1200, 2400, 4800]:
                for s in range(3):
                    spec.append(dict(tag=t(f"size_kT{kT:g}_N{N}_s{s}"),
                                     kT=kT, seed=4000 + 97 * s, n_particles=N))
        n = max(1, args.chunks)
        for i in range(n):
            write(f"size_{i}.json", spec[i::n])

    elif args.what == "pair":
        spec = []
        for kT in [1.0, 0.01, 1e-4]:
            for pair in ["dpdmorse", "dpd"]:
                for s in range(3):
                    spec.append(dict(tag=t(f"pairx_kT{kT:g}_{pair}_s{s}"),
                                     kT=kT, seed=5000 + 97 * s, pair=pair))
        write("pair.json", spec)

    elif args.what == "long":
        # 10x longer runs at the SAME 10-time-unit write period, to test
        # whether the fixed 1e5-step protocol is long enough and whether the
        # fitted D is the asymptotic one.
        spec = []
        for kT in [1.0, 0.01, 1e-4, 1e-5]:
            for s in range(3):
                spec.append(dict(tag=t(f"long_kT{kT:g}_s{s}"),
                                 kT=kT, seed=6000 + 97 * s, steps=1000000))
        n = max(1, args.chunks)
        for i in range(n):
            write(f"long_{i}.json", spec[i::n])

    elif args.what == "equilcheck":
        # Brute-force test of the kT-rescaling claim: equilibrate from a random
        # configuration AT the target kT for >= 10 structural relaxation times
        # and check D matches the kT=1-equilibrated start.
        spec = []
        for kT in [1e-2, 1e-3, 1e-4]:
            tau = dpd_solvent.struct_relax_time(kT)
            te = max(500.0, 10.0 * tau)
            for s in range(3):
                spec.append(dict(tag=t(f"eqchk_tgt_kT{kT:g}_s{s}"),
                                 kT=kT, seed=7000 + 97 * s,
                                 equil_time=te, equil_at_target_kT=True))
                spec.append(dict(tag=t(f"eqchk_resc_kT{kT:g}_s{s}"),
                                 kT=kT, seed=7000 + 97 * s))
        write("equilcheck.json", spec)
        print("  equilibration times at target kT:",
              {kT: max(500.0, 10 * dpd_solvent.struct_relax_time(kT))
               for kT in [1e-2, 1e-3, 1e-4]})


if __name__ == "__main__":
    main()
