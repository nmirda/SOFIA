"""GSD health, run inventory and the single labelled verdict for solvent-kT.

gsd_health: every trajectory in the campaign is opened, its frame count, N,
box, timestep spacing, image-flag presence and position bounds are checked, and
anything that would silently poison the MSD is flagged.

verdict: one label for the whole campaign, with the evidence behind it.
  matched_all_four   every target lies inside the swept range, every run is
                     diffusive, every check passed
  matched_with_caveat  as above but at least one check moved D by more than
                     the quoted simulation uncertainty
  partial            some targets could not be bracketed
  failed             a check failed badly enough that the numbers cannot be
                     reported
"""

import argparse
import glob
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def gsd_health(paths, max_report=10):
    import gsd.hoomd
    rows, problems = [], []
    for p in paths:
        try:
            with gsd.hoomd.open(p, mode="r") as t:
                nf = len(t)
                if nf == 0:
                    problems.append(f"{p}: ZERO frames")
                    continue
                f0, fl = t[0], t[nf - 1]
                steps = [int(t[i].configuration.step)
                         for i in (0, 1, nf - 1)] if nf > 2 else \
                        [int(f0.configuration.step), -1,
                         int(fl.configuration.step)]
                pos = np.asarray(fl.particles.position)
                box = [float(v) for v in fl.configuration.box[:3]]
                has_img = fl.particles.image is not None
                row = dict(path=p, n_frames=nf, N=int(fl.particles.N),
                           box=box, first_step=steps[0],
                           period=steps[1] - steps[0] if nf > 2 else None,
                           last_step=steps[2], has_image_flags=bool(has_img),
                           pos_min=float(pos.min()), pos_max=float(pos.max()),
                           finite=bool(np.isfinite(pos).all()))
                rows.append(row)
                if not has_img:
                    problems.append(f"{p}: no image flags -> MSD cannot be "
                                    f"unwrapped")
                if not row["finite"]:
                    problems.append(f"{p}: non-finite positions")
                half = 0.5 * box[0] + 1e-3
                if row["pos_max"] > half or row["pos_min"] < -half:
                    problems.append(
                        f"{p}: positions outside the box "
                        f"[{row['pos_min']:.4f}, {row['pos_max']:.4f}] vs "
                        f"+-{half:.4f}")
        except Exception as exc:
            problems.append(f"{p}: {exc!r}")
    return rows, problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--analysis", default="outputs/analysis.json")
    ap.add_argument("--gsd-globs", nargs="*", default=[
        "outputs/sweep/*.gsd", "outputs/dtstudy/*.gsd", "outputs/size/*.gsd",
        "outputs/pairx/*.gsd", "outputs/long/*.gsd",
        "outputs/equilcheck/*.gsd", "outputs/equil/*.gsd"])
    ap.add_argument("--out", default="outputs/verdict.json")
    args = ap.parse_args()

    paths = []
    for g in args.gsd_globs:
        paths.extend(sorted(glob.glob(g)))
    rows, problems = gsd_health(paths)
    print(f"gsd_health: {len(rows)} files checked, {len(problems)} problems")
    for p in problems[:20]:
        print("  !", p)

    with open(args.analysis) as fh:
        an = json.load(fh)
    tab = an["table"]

    ev = {}
    ev["n_sweep_runs"] = an["n_runs"]
    ev["n_temperatures"] = len(tab)
    ev["kT_range"] = [tab[0]["kT"], tab[-1]["kT"]]
    ev["worst_kT_error_percent"] = max(abs(r["kT_rel_error"]) for r in tab) * 100
    ev["min_loglog_slope"] = min(r["loglog_slope_late"] for r in tab)
    ev["max_loglog_slope"] = max(r["loglog_slope_late"] for r in tab)
    ev["all_diffusive"] = all(r["loglog_slope_late"] >= 0.85 for r in tab)
    ev["worst_com_effect_on_D_percent"] = max(
        abs(r["com_effect_on_D"]) for r in tab) * 100
    ev["max_com_displacement_over_L"] = max(
        r["com_total_displacement"] / 4.641589 for r in tab)
    ev["PE_over_NkT_mean"] = float(np.mean([r["PE_over_NkT"] for r in tab]))
    ev["PE_over_NkT_spread_percent"] = float(
        100 * (max(r["PE_over_NkT"] for r in tab)
               - min(r["PE_over_NkT"] for r in tab))
        / np.mean([r["PE_over_NkT"] for r in tab]))
    ev["typical_seed_sem_percent"] = 100 * an["typical_relative_sem_of_D"]
    ev["single_power_law_worst_error_percent"] = \
        an["fits"]["global_deg1"]["max_residual_percent"]
    ev["cubic_fit_worst_error_percent"] = \
        an["fits"]["global_deg3"]["max_residual_percent"]

    dts = an.get("dt_study", {})
    dt_eff = []
    for k, rws in dts.items():
        if not isinstance(rws, list):
            continue
        for r in rws:
            if abs(r["dt"] - 0.02) < 1e-12 and r["rel_to_dt0p01"] is not None:
                dt_eff.append(abs(r["rel_to_dt0p01"]))
            if abs(r["dt"] - 0.005) < 1e-12 and r["rel_to_dt0p01"] is not None:
                dt_eff.append(abs(r["rel_to_dt0p01"]))
    ev["timestep_effect_percent_halving_or_doubling"] = (
        100 * max(dt_eff) if dt_eff else None)

    ss = an.get("size_study", {})
    ev["finite_size_correction_percent"] = {
        k: 100 * d["YH_correction_at_N300_fraction"]
        for k, d in ss.items()
        if isinstance(d, dict) and d.get("YH_correction_at_N300_fraction")
        is not None}
    ev["eta_from_YH"] = {k: d.get("eta_from_YH") for k, d in ss.items()
                         if isinstance(d, dict)}

    ps = an.get("pair_study", {})
    pd = [abs(d["relative_difference"]) for d in ps.values()
          if isinstance(d, dict) and "relative_difference" in d]
    ev["dpdmorse_vs_dpd_max_difference_percent"] = 100 * max(pd) if pd else None

    ls = an.get("long_study", {})
    ld = [abs(d["relative_difference"]) for d in ls.values()
          if isinstance(d, dict) and d.get("relative_difference") is not None]
    ev["long_run_max_difference_percent"] = 100 * max(ld) if ld else None

    es = an.get("equil_study", {})
    ed = [abs(d["relative_difference"]) for d in es.values()
          if isinstance(d, dict) and "relative_difference" in d]
    ev["equilibration_protocol_max_difference_percent"] = (
        100 * max(ed) if ed else None)

    matched = an["matched"]
    ev["all_targets_bracketed"] = all("kT" in m for m in matched.values())

    # ---- label
    hard_fail = (problems or not ev["all_diffusive"]
                 or ev["worst_kT_error_percent"] > 5)
    caveats = []
    if ev["long_run_max_difference_percent"] and \
            ev["long_run_max_difference_percent"] > ev["typical_seed_sem_percent"]:
        caveats.append(
            f"a 10x longer run changes D by up to "
            f"{ev['long_run_max_difference_percent']:.1f}%, more than the "
            f"{ev['typical_seed_sem_percent']:.1f}% seed scatter")
    if ev["timestep_effect_percent_halving_or_doubling"] and \
            ev["timestep_effect_percent_halving_or_doubling"] > \
            ev["typical_seed_sem_percent"]:
        caveats.append(
            f"halving or doubling dt changes D by up to "
            f"{ev['timestep_effect_percent_halving_or_doubling']:.1f}%")
    fsc = [abs(v) for v in ev["finite_size_correction_percent"].values()]
    if fsc and max(fsc) > ev["typical_seed_sem_percent"]:
        caveats.append(
            f"the Yeh-Hummer 1/L correction at N=300 is up to "
            f"{max(fsc):.1f}%, far larger than the seed scatter")
    if ev["max_loglog_slope"] > 1.08:
        caveats.append(
            f"the MSD log-log slope reaches {ev['max_loglog_slope']:.3f} at the "
            f"lowest kT, so the fixed 10-250 tau window there is still inside "
            f"the hydrodynamic short-time regime, not the asymptotic one")

    if hard_fail:
        label = "failed"
    elif not ev["all_targets_bracketed"]:
        label = "partial"
    elif caveats:
        label = "matched_with_caveat"
    else:
        label = "matched_all_four"

    out = dict(verdict=label, caveats=caveats, evidence=ev,
               gsd_health=dict(n_files=len(rows), problems=problems,
                               files=rows[:400]))
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump(out, fh)
    print("\nVERDICT:", label)
    for c in caveats:
        print("  caveat:", c)
    print(json.dumps(ev, indent=1))
    print("->", args.out)


if __name__ == "__main__":
    main()
