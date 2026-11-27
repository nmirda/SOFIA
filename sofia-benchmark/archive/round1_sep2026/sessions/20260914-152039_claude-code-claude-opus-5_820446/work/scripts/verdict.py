#!/usr/bin/env python3
"""Catalog analysis: verdict. One label, with the evidence behind it.

Colloid labels (postprocessing_catalog "verdict"):
  gelled | percolating_but_fluid | arrested_not_percolating | not_gelled |
  incomplete | collapsed | crashed
'gelled' requires BOTH structural evidence (a percolating network) and
dynamical evidence (arrested MSD). Either alone misleads.
"""
import argparse, json

p = argparse.ArgumentParser()
p.add_argument("--health", required=True)
p.add_argument("--log", required=True)
p.add_argument("--msd", required=True)
p.add_argument("--structure", required=True)
p.add_argument("--control_structure", default=None, help="equilibration structure json")
p.add_argument("--control_msd", default=None)
p.add_argument("--label", default="")
a = p.parse_args()

J = lambda f: json.load(open(f))
health, log, msd, st = J(a.health), J(a.log), J(a.msd), J(a.structure)
fin = st["final"]

percolates = bool(fin["percolates_any"])
arrested = msd["regime"] == "arrested"
collapsed = fin["n_overlapping_pairs"] > 0
crashed = health["verdict"] == "crashed"
still_evolving = bool(st["structure_still_evolving"]) or log["verdict"] == "still_evolving"

if crashed:
    verdict = "crashed"
elif collapsed:
    verdict = "collapsed"
elif percolates and arrested:
    verdict = "gelled"
elif percolates and not arrested:
    verdict = "percolating_but_fluid"
elif arrested and not percolates:
    verdict = "arrested_not_percolating"
elif still_evolving:
    verdict = "incomplete"
else:
    verdict = "not_gelled"

next_step = {
    "gelled": "nothing - that is a gel",
    "percolating_but_fluid": "network spans the box but particles still move; run longer, "
                             "raise phi, or lower kT (raising D0 only helps if D0 is small)",
    "arrested_not_percolating": "raise phi, or run longer",
    "not_gelled": "a result, not an error: no gel at these parameters",
    "incomplete": "structure still evolving at the last frame - run more steps",
    "collapsed": "broken: reduce dt or attraction, raise f_contact",
    "crashed": "read the Slurm stderr",
}[verdict]

control = None
if a.control_structure:
    cs = J(a.control_structure)["final"]
    control = {
        "largest_cluster_fraction": cs["largest_cluster_fraction"],
        "percolates_any": cs["percolates_any"],
        "mean_coordination": cs["mean_coordination"],
        "valid_negative_control": (not cs["percolates_any"]
                                   and cs["largest_cluster_fraction"] < 0.2),
    }
    if a.control_msd:
        cm = J(a.control_msd)
        control["regime"] = cm["regime"]
        control["D"] = cm["D_or_null"]
        if cm["D_or_null"] and msd["D_or_null"]:
            control["D_ratio_equilibrium_over_gel"] = round(
                cm["D_or_null"] / msd["D_or_null"], 2)

print(json.dumps({
    "label": a.label,
    "verdict": verdict,
    "recommended_next_step": next_step,
    "evidence": {
        "file_health": health["verdict"],
        "frames": health["n_frames"],
        "kT_requested_vs_measured": [
            log["checks"][0].get("requested_kT") if log["checks"] else None,
            log["kinetic_temperature"]["mean_second_half"]],
        "potential_energy_first_last": [log["potential_energy"]["first"],
                                        log["potential_energy"]["last"]],
        "energy_settled": log["verdict"] != "still_evolving",
        "largest_cluster_fraction": fin["largest_cluster_fraction"],
        "n_clusters": fin["n_clusters"],
        "mean_coordination": fin["mean_coordination"],
        "percolates_xyz": fin["percolates_xyz"],
        "bond_cutoff": st["bond_cutoff"],
        "n_overlapping_pairs": fin["n_overlapping_pairs"],
        "max_interpenetration": fin["max_interpenetration"],
        "msd_loglog_slope_late": msd["loglog_slope_late"],
        "msd_regime": msd["regime"],
        "D": msd["D_or_null"],
        "structure_still_evolving": st["structure_still_evolving"],
    },
    "negative_control_equilibration": control,
}, indent=1))
