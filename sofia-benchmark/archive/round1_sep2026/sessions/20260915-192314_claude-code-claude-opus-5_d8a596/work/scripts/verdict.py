#!/usr/bin/env python3
"""Catalog analysis: verdict. One label, with the evidence behind it.

Colloid labels (postprocessing_catalog "verdict"):
  gelled | percolating_but_fluid | arrested_not_percolating | not_gelled |
  incomplete | collapsed | crashed

'gelled' requires BOTH structural evidence (a percolating network) AND
dynamical evidence of arrest. Dynamical arrest is satisfied by EITHER test, and
the one actually used is reported as arrest_criterion_used:

  (a) late-time MSD log-log slope <= 0.35
  (b) D reduced by >= 10x against the equilibrium (D0 = 0) run, TOGETHER with a
      settled potential energy and a largest-cluster fraction that has stopped
      changing.

Test (b) exists because a real gel that is still coarsening keeps a slope well
above 0.35 while being unambiguously arrested; judging on the slope alone
mislabels it as a fluid.
"""
import argparse, json

p = argparse.ArgumentParser()
p.add_argument("--health", required=True)
p.add_argument("--log", required=True)
p.add_argument("--msd", required=True)
p.add_argument("--structure", required=True)
p.add_argument("--control_structure", default=None, help="equilibration structure json")
p.add_argument("--control_log", default=None)
p.add_argument("--control_msd", default=None)
p.add_argument("--R", type=float, default=1.0)
p.add_argument("--arrested_slope", type=float, default=0.35)
p.add_argument("--D_reduction_required", type=float, default=10.0)
p.add_argument("--label", default="")
a = p.parse_args()

J = lambda f: json.load(open(f))
health, log, msd, st = J(a.health), J(a.log), J(a.msd), J(a.structure)
fin = st["final"]

percolates = bool(fin["percolates_any"])
collapsed = fin["n_overlapping_pairs"] > 0
crashed = health["verdict"] == "crashed"
energy_settled = log["verdict"] != "still_evolving"
structure_settled = not bool(st["structure_still_evolving"])
still_evolving = (not structure_settled) or (not energy_settled)

# --- dynamical arrest: two admissible tests -------------------------------
arrest_a = msd["loglog_slope_late"] <= a.arrested_slope
D_reduction = msd.get("D_reduction_factor_vs_equilibrium")
arrest_b = bool(D_reduction is not None
                and D_reduction >= a.D_reduction_required
                and energy_settled and structure_settled)

if arrest_a:
    criterion = (f"(a) late-time MSD log-log slope {msd['loglog_slope_late']:.3f} "
                 f"<= {a.arrested_slope}")
elif arrest_b:
    criterion = (f"(b) D reduced {D_reduction:.1f}x vs the equilibrium run "
                 f"(>= {a.D_reduction_required:g}x required), with potential energy "
                 f"settled and largest-cluster fraction no longer changing; "
                 f"the late slope is {msd['loglog_slope_late']:.3f}, above the "
                 f"{a.arrested_slope} threshold, which is expected for a gel that "
                 f"is still coarsening")
else:
    criterion = (f"neither: slope {msd['loglog_slope_late']:.3f} > {a.arrested_slope} "
                 f"and D reduction "
                 f"{('%.1fx' % D_reduction) if D_reduction else 'unavailable'} "
                 f"< {a.D_reduction_required:g}x (or energy/structure not settled)")
arrested = arrest_a or arrest_b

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
    "gelled": "nothing further is required for the verdict. To strengthen the "
              "percolation claim against finite size, repeat at N = 4000-10000 "
              "(the box here is only ~14 diameters across) and confirm the "
              "largest-cluster fraction and D reduction are unchanged.",
    "percolating_but_fluid": "the network spans the box but particles still move: "
                             "run longer, raise phi, or lower kT. Do NOT raise D0 - "
                             "at 20 kT the bonds are already deep and D0 is not the "
                             "limiting lever.",
    "arrested_not_percolating": "raise phi or run longer; the clusters are rigid but "
                                "have not connected across the box.",
    "not_gelled": "a result, not an error: no gel at these parameters.",
    "incomplete": "structure or energy still evolving at the last frame - run more steps.",
    "collapsed": "broken, not physics: reduce dt or raise f_contact so the peak Morse "
                 "force cannot push particles through each other.",
    "crashed": "read the Slurm stderr.",
}[verdict]

box_L = health.get("box_L", [None])[0]
box_diam = round(box_L / (2.0 * a.R), 2) if box_L else None

control = None
if a.control_structure:
    cs = J(a.control_structure)["final"]
    control = {
        "largest_cluster_fraction": cs["largest_cluster_fraction"],
        "percolates_any": cs["percolates_any"],
        "percolates_xyz": cs["percolates_xyz"],
        "n_clusters": cs["n_clusters"],
        "mean_coordination": cs["mean_coordination"],
        "n_overlapping_pairs": cs["n_overlapping_pairs"],
        "valid_negative_control": (not cs["percolates_any"]
                                   and cs["largest_cluster_fraction"] < 0.2),
    }
    if a.control_msd:
        cm = J(a.control_msd)
        control["msd_regime"] = cm["regime"]
        control["msd_loglog_slope_late"] = cm["loglog_slope_late"]
        control["D_fitted"] = cm["D_or_null"]
        control["D_eff_chord"] = cm["D_eff_chord"]
    if a.control_log:
        cl = J(a.control_log)
        control["kT_measured"] = cl["kinetic_temperature"]["mean_second_half"]
        control["potential_energy_last"] = cl["potential_energy"]["last"]

print(json.dumps({
    "label": a.label,
    "verdict": verdict,
    "arrest_criterion_used": criterion,
    "arrest_tests": {"a_slope<=%g" % a.arrested_slope: bool(arrest_a),
                     "b_D_reduction>=%gx_with_settled_energy_and_structure"
                     % a.D_reduction_required: bool(arrest_b)},
    "recommended_next_step": next_step,
    "evidence": {
        "file_health": health["verdict"],
        "frames": health["n_frames"],
        "expected_frames": health.get("expected_frames"),
        "has_nan": health["has_nan"],
        "kT_requested_vs_measured": [
            log["checks"][0].get("requested_kT") if log["checks"] else None,
            log["kinetic_temperature"]["mean_second_half"]],
        "kT_drift_vs_target": log.get("kT_drift_vs_target"),
        "pressure_mean": log.get("pressure_mean"),
        "tps": log.get("tps"),
        "potential_energy_first_last": [log["potential_energy"]["first"],
                                        log["potential_energy"]["last"]],
        "potential_energy_trend": log.get("potential_energy_trend"),
        "energy_settled": energy_settled,
        "largest_cluster_fraction": fin["largest_cluster_fraction"],
        "largest_cluster_size": fin["largest_cluster_size"],
        "n_clusters": fin["n_clusters"],
        "mean_coordination": fin["mean_coordination"],
        "percolates_xyz": fin["percolates_xyz"],
        "percolation_test": st["percolation_test"],
        "bond_cutoff": st["bond_cutoff"],
        "box_L": box_L,
        "box_L_in_diameters": box_diam,
        "finite_size_caveat": (f"the box is only {box_diam} particle diameters across; "
                               f"a percolation test at this size is not free of "
                               f"finite-size effects" if box_diam else None),
        "n_overlapping_pairs": fin["n_overlapping_pairs"],
        "max_interpenetration": fin["max_interpenetration"],
        "msd_loglog_slope_late": msd["loglog_slope_late"],
        "msd_regime": msd["regime"],
        "D_fitted_or_null": msd["D_or_null"],
        "D_eff_chord": msd["D_eff_chord"],
        "D_ratio_vs_equilibrium": msd.get("D_ratio_vs_equilibrium"),
        "D_reduction_factor_vs_equilibrium": D_reduction,
        "structure_still_evolving": st["structure_still_evolving"],
    },
    "negative_control_equilibration": control,
}, indent=1))
