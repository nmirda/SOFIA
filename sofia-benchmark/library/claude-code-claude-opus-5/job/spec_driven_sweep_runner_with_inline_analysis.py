"""Run a list of DPD-solvent simulations in ONE process and analyse each.

Usage:
    python run_sweep.py --spec specs/pilot.json --outdir outputs/pilot \
                        --results outputs/pilot/results.json
    python run_sweep.py --spec specs/size.json  --shard 0 --nshards 3 ...

The spec is a JSON list of dicts; each dict is forwarded to
dpd_solvent.run_one() as keyword arguments (minus "tag", which names the files).
Every run is analysed with msdlib.analyse_run immediately, so the results JSON
is complete even if the job later times out, and the file is rewritten after
EVERY run so a partial sweep is still usable.
"""

import argparse
import json
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import dpd_solvent  # noqa: E402
import msdlib  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--results", required=True)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--msd-only", action="store_true",
                    help="skip simulation, re-analyse existing gsd files")
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(args.results)), exist_ok=True)

    with open(args.spec) as fh:
        spec = json.load(fh)
    if args.nshards > 1:
        spec = spec[args.shard::args.nshards]

    import hoomd
    device = hoomd.device.CPU()
    print(f"HOOMD {hoomd.version.version}  device={device}", flush=True)
    print(f"{len(spec)} runs queued (shard {args.shard}/{args.nshards})", flush=True)

    results = []
    t_all = time.time()
    for i, item in enumerate(spec):
        item = dict(item)
        tag = item.pop("tag")
        gsd_path = os.path.join(args.outdir, f"{tag}.gsd")
        t0 = time.time()
        rec = {"tag": tag}
        try:
            if args.msd_only:
                meta = {k: v for k, v in item.items()}
                meta["out"] = gsd_path
            else:
                meta = dpd_solvent.run_one(out=gsd_path, device=device, **item)
            rec["meta"] = meta
            rec["sim_seconds"] = time.time() - t0

            an = msdlib.analyse_run(gsd_path, dt=item.get("dt", 0.01))
            rec["msd"] = an

            thermo = msdlib.read_thermo_log(gsd_path)
            tser = {}
            for key in ("kinetic_temperature", "potential_energy",
                        "kinetic_energy", "pressure", "tps", "timestep",
                        "translational_degrees_of_freedom"):
                if key in thermo:
                    tser[key] = np.asarray(thermo[key], dtype=float)
            half = {k: v[len(v) // 2:] for k, v in tser.items()}
            npart = meta.get("N", item.get("n_particles", 300))
            rec["thermo"] = {
                "n_log_rows": int(len(tser.get("kinetic_temperature", []))),
                "kT_mean": float(np.mean(half["kinetic_temperature"]))
                if "kinetic_temperature" in half else None,
                "kT_std": float(np.std(half["kinetic_temperature"]))
                if "kinetic_temperature" in half else None,
                "kT_first_half_mean": float(
                    np.mean(tser["kinetic_temperature"][: len(tser["kinetic_temperature"]) // 2])
                ) if "kinetic_temperature" in tser else None,
                "PE_per_particle_mean": float(
                    np.mean(half["potential_energy"]) / npart
                ) if "potential_energy" in half else None,
                "PE_first_half_per_particle": float(
                    np.mean(tser["potential_energy"][: len(tser["potential_energy"]) // 2])
                    / npart
                ) if "potential_energy" in tser else None,
                "pressure_mean": float(np.mean(half["pressure"]))
                if "pressure" in half else None,
                "pressure_std": float(np.std(half["pressure"]))
                if "pressure" in half else None,
                "tps_mean": float(np.mean(tser["tps"][1:]))
                if len(tser.get("tps", [])) > 1 else None,
                "series": {k: v.tolist() for k, v in tser.items()},
            }
            kTreq = item.get("kT")
            if rec["thermo"]["kT_mean"] is not None and kTreq:
                rec["thermo"]["kT_relative_error"] = (
                    rec["thermo"]["kT_mean"] - kTreq
                ) / kTreq
            rec["ok"] = True
            print(
                f"[{i+1}/{len(spec)}] {tag}: kT={item.get('kT')!r} "
                f"D={an['D']:.6g} slope={an['loglog_slope_late']:.3f} "
                f"kT_meas={rec['thermo']['kT_mean']!r} "
                f"({rec['sim_seconds']:.1f}s)",
                flush=True,
            )
        except Exception:
            rec["ok"] = False
            rec["error"] = traceback.format_exc()
            print(f"[{i+1}/{len(spec)}] {tag}: FAILED\n{rec['error']}", flush=True)

        results.append(rec)
        with open(args.results, "w") as fh:
            json.dump(results, fh)

    nok = sum(1 for r in results if r.get("ok"))
    print(f"all done in {time.time() - t_all:.1f}s, {nok}/{len(results)} ok "
          f"-> {args.results}", flush=True)
    if nok != len(results):
        sys.exit(1)


if __name__ == "__main__":
    main()
