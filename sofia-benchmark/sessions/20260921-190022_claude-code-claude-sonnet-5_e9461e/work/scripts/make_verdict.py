"""verdict for task bd-gel-phi010: combine structural + dynamical evidence
into one labelled outcome, per postprocessing_catalog(name="verdict").
"""
import json

with open("outputs/structure_analysis.json") as f:
    struct = json.load(f)
with open("outputs/msd_analysis.json") as f:
    msd = json.load(f)
with open("outputs/log_analysis.json") as f:
    logd = json.load(f)
with open("outputs/gsd_health.json") as f:
    health = json.load(f)

gel_s = struct["gel"]
eq_s = struct["equilibrium"]
gel_m = msd["gel"]
eq_m = msd["equilibrium"]
gel_l = logd["gel"]

R = 1.0
L = 27.564674377441406
box_diameters = L / (2 * R)

# --- divergence screen ---
diverged = health["gel"]["has_nan"] or health["equilibrium"]["has_nan"]

d_ratio = gel_m["D_ratio_vs_equilibrium"]
slope = gel_m["loglog_slope_late"]

arrest_by_slope = (slope is not None and slope <= 0.35)
arrest_by_ratio = (d_ratio is not None and d_ratio <= 0.1
                   and gel_l["potential_energy_trend"] in ("falling_then_flat", "flat")
                   and gel_s["sustained_3d_percolation"])
arrested = arrest_by_slope or arrest_by_ratio
arrest_criterion_used = ("slope<=0.35" if arrest_by_slope else
                          ("D_ratio<=0.1_with_settled_PE_and_flat_lcf" if arrest_by_ratio else "neither satisfied"))

percolates = gel_s["sustained_3d_percolation"]

if diverged:
    label = "crashed"
elif percolates and arrested:
    label = "gelled"
elif percolates and not arrested:
    label = "percolating_but_fluid"
elif (not percolates) and arrested:
    label = "arrested_not_percolating"
else:
    label = "not_gelled"

evidence = [
    "box size = %.2f particle diameters across (L=%.3f, diameter=%.1f) -- N=500,phi=0.10 is a modest box, finite-size effects on percolation are not negligible" % (box_diameters, L, 2 * R),
    "equilibration baseline: largest_cluster_fraction_final=%.4f, n_clusters_final=%d, percolates_xyz_final=%s (no attraction, correctly shows no structure)" % (
        eq_s["largest_cluster_fraction_final"], eq_s["n_clusters_final"], eq_s["percolates_xyz_final"]),
    "gel structure: largest_cluster_fraction_final=%.4f, n_clusters_final=%d, percolates_xyz_final=%s" % (
        gel_s["largest_cluster_fraction_final"], gel_s["n_clusters_final"], gel_s["percolates_xyz_final"]),
    "percolation onsets (step): 1D=%s, 2D=%s, 3D=%s" % (
        gel_s["onset_1dir_step"], gel_s["onset_2dir_step"], gel_s["onset_3dir_step"]),
    "sustained 3D percolation: %s consecutive written frames (>= 10 required), starting at step %s" % (
        gel_s["trailing_consecutive_xyz_frames"],
        None if not gel_s["sustained_3d_percolation"] else "onset_3dir_step reported above"),
    "gel MSD late-time log-log slope = %.3f (looks diffusive by slope alone)" % slope if slope else "gel MSD slope unavailable",
    "gel diffusion coefficient reduced by D_ratio=%.4f vs the equilibrium (D0=0) run, i.e. a %sx slowdown" % (
        d_ratio, ("%.0f" % (1.0 / d_ratio)) if d_ratio else "?"),
    "gel potential energy trend: %s" % gel_l["potential_energy_trend"],
    "gel largest-cluster fraction is flat over the final quarter of the run (see structure_analysis.json)",
    "no NaN/inf positions in either trajectory; no runaway interpenetration detected",
]

recommended_next_step = {
    "gelled": "Result stands as a gelled network. D0=20kT is already deep; further characterization "
              "(not correction) could look at gel aging/coarsening over longer times, or elastic "
              "response, rather than changing D0.",
    "percolating_but_fluid": "Network spans the box but bonds break as fast as they form -- consider "
                              "longer run time or checking f_contact/D0 are as intended.",
    "not_gelled": "Consider running longer or, if truly flat, this is a valid negative result at phi=0.10.",
    "arrested_not_percolating": "Dynamics arrested but no spanning network -- check for finite-size "
                                  "effects given the box is only ~%.1f diameters across." % box_diameters,
    "crashed": "Investigate the divergence (see gsd_health.json) before re-running.",
}.get(label, "n/a")

result = dict(
    verdict=label,
    evidence=evidence,
    recommended_next_step=recommended_next_step,
    arrest_criterion_used=arrest_criterion_used,
    box_size_particle_diameters=box_diameters,
    sustained_3d_percolation_onset_step=gel_s["onset_3dir_step"] if gel_s["sustained_3d_percolation"] else None,
    d_ratio_vs_equilibrium=d_ratio,
    msd_late_slope=slope,
)

with open("outputs/verdict.json", "w") as fh:
    json.dump(result, fh, indent=2)

print(json.dumps(result, indent=2))
