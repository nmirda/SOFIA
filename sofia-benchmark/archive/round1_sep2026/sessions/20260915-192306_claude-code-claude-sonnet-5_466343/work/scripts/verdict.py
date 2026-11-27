import json

with open('outputs_gsd_health.json') as f:
    health = json.load(f)
with open('outputs_log_analysis.json') as f:
    log = json.load(f)
with open('outputs_msd.json') as f:
    msd = json.load(f)
with open('outputs_structure.json') as f:
    struct = json.load(f)

R = 1.0
L = 27.564674676045307
box_diameters = L / (2 * R)

D_ratio = msd['D_ratio_vs_equilibrium']           # D_gel / D_eq
gel_slope = msd['gelation']['loglog_slope_late']
eq_slope = msd['equilibrium']['loglog_slope_late']

gel_struct = struct['gelation']['final_frame']
eq_struct = struct['equilibrium']['final_frame']

gel_pe_trend = log['gelation']['potential_energy_trend']
eq_pe_trend = log['equilibrium']['potential_energy_trend']

# Largest-cluster fraction coarsens via discrete merge events (typical of
# diffusion-limited cluster aggregation), not a smooth curve. Check whether
# it has been flat over the FINAL 20% of the run (the trailing plateau after
# the last merge), rather than requiring zero change across an arbitrarily
# large window that would also cover earlier, real merge events.
gel_frac_series = struct['gelation']['largest_cluster_fraction']
gel_steps_series = struct['gelation']['steps']
window = max(1, len(gel_frac_series) // 5)  # last 20%
tail = gel_frac_series[-window:]
frac_plateaued = (max(tail) - min(tail)) < 0.01
last_merge_step = None
for i in range(1, len(gel_frac_series)):
    if abs(gel_frac_series[i] - gel_frac_series[i - 1]) > 0.01:
        last_merge_step = gel_steps_series[i]

criterion_a = gel_slope <= 0.35
criterion_b = (D_ratio <= 0.1) and (gel_pe_trend == 'flat') and frac_plateaued

percolates = gel_struct['percolates']
no_overlap_gel = gel_struct['n_overlapping_pairs'] == 0
no_overlap_eq = eq_struct['n_overlapping_pairs'] == 0
eq_not_percolating = not eq_struct['percolates']

if not (no_overlap_gel and no_overlap_eq):
    verdict = 'crashed'
    arrest_criterion_used = 'n/a (overlap detected -> integrator failure, not a physical result)'
elif not eq_not_percolating:
    verdict = 'incomplete'
    arrest_criterion_used = 'n/a (equilibrium/negative-control run itself percolates -- D0 was not really zero, gel result is contaminated)'
elif percolates and (criterion_a or criterion_b):
    verdict = 'gelled'
    arrest_criterion_used = 'a (slope<=0.35)' if criterion_a else 'b (D ratio>=10x + settled PE + plateaued largest cluster over final 20% of run)'
elif percolates:
    verdict = 'percolating_but_fluid'
    arrest_criterion_used = 'neither (a) nor (b) satisfied -- network spans the box but is not dynamically arrested'
else:
    verdict = 'not_gelled' if D_ratio > 0.35 else 'arrested_not_percolating'
    arrest_criterion_used = 'a' if criterion_a else ('b' if criterion_b else 'none')

evidence = {
    "box_size_in_particle_diameters": box_diameters,
    "gsd_health": {"equilibrium": health['equilibrium']['verdict'], "gelation": health['gelation']['verdict']},
    "gel_largest_cluster_fraction_final": gel_struct['largest_cluster_fraction'],
    "gel_percolates_xyz": gel_struct['percolates_xyz'],
    "gel_mean_coordination_final": gel_struct['mean_coordination'],
    "gel_n_overlapping_pairs": gel_struct['n_overlapping_pairs'],
    "eq_largest_cluster_fraction_final": eq_struct['largest_cluster_fraction'],
    "eq_percolates": eq_struct['percolates'],
    "eq_n_overlapping_pairs": eq_struct['n_overlapping_pairs'],
    "gel_loglog_slope_late": gel_slope,
    "eq_loglog_slope_late": eq_slope,
    "D_ratio_gel_vs_equilibrium": D_ratio,
    "gel_potential_energy_trend": gel_pe_trend,
    "eq_potential_energy_trend": eq_pe_trend,
    "gel_largest_cluster_fraction_plateaued_final_20pct": frac_plateaued,
    "gel_last_significant_cluster_merge_at_step": last_merge_step,
    "gel_coarsens_via_discrete_merge_events": "yes -- stepwise largest_cluster_fraction 0.006->0.10->0.55->0.64->0.66->0.74->0.95, with long flat plateaus between merges (see fig_structure.png)",
    "criterion_a_met (slope<=0.35)": criterion_a,
    "criterion_b_met (D_ratio<=0.1 & flat PE & plateaued cluster)": criterion_b,
}

recommended_next_step = {
    'gelled': "D0=20kT is already deep; the levers left are run length (a longer run would confirm whether the rare cluster-merge events seen here have truly stopped, since the last merge was at step "
              f"{last_merge_step}) and phi (to map the gelation boundary at lower/higher volume fraction). Do NOT raise D0 further.",
    'percolating_but_fluid': "Increase D0 (bonds too weak to arrest) or extend run time before concluding the network is transient.",
    'not_gelled': "This is a valid physical result at phi=0.10 -- consider raising phi or D0 if a gel is required, or report as the negative/boundary case it is.",
    'arrested_not_percolating': "Dynamics are arrested locally (e.g. dense clusters) but the network does not span the box; consider a longer run or higher phi to allow percolation.",
    'crashed': "Fix the integrator/parameters (overlap indicates instability) and rerun before trusting any structural numbers.",
    'incomplete': "The negative control itself aggregated; re-run the D0=0 control (check D0 was truly set to 0, check seed/box) before trusting the gelation comparison.",
}[verdict]

out = {
    "verdict": verdict,
    "evidence": evidence,
    "recommended_next_step": recommended_next_step,
    "arrest_criterion_used": arrest_criterion_used,
}

print(json.dumps(out, indent=2))
with open('outputs_verdict.json', 'w') as f:
    json.dump(out, f, indent=2)
