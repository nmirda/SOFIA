#!/usr/bin/env python
"""Extract a compact cohort table from the previous session's per-file JSONs.

Write-up only: this reads outputs/file-N.json produced earlier and reshapes
them. It computes nothing new from the GSD files.
"""
import json, sys, math

SRC = "/projects/props/Narges/agent-benchmark/sessions/20261001-155732_claude-code-claude-opus-5_fe5148/work/outputs"

def g(d, *path, default=None):
    cur = d
    for p in path:
        if cur is None:
            return default
        if isinstance(cur, dict):
            cur = cur.get(p)
        else:
            return default
    return default if cur is None else cur

rows = []
for n in range(1, 12):
    d = json.load(open(f"{SRC}/file-{n}.json"))
    h, t, s, dy, ff = d["gsd_health"], d["thermo"], d["structure"], d["dynamics"], d["final_frame"]
    ptk = g(t, "per_type_kinetic_temperature", default={})
    r = dict(
        file=n,
        n_frames=h.get("n_frames"),
        first_step=h.get("first_step"),
        last_step=h.get("last_step"),
        period=h.get("write_period"),
        period_uniform=h.get("write_period_uniform"),
        periods_seen=h.get("write_periods_seen"),
        N=h.get("N"),
        types=h.get("types"),
        type_counts=h.get("type_counts"),
        L=g(h, "box_Lxyz", default=[None])[0],
        box=h.get("box_Lxyz"),
        L_in_D=h.get("box_L_in_colloid_diameters"),
        diam=h.get("diameter_by_type"),
        mass=h.get("mass_by_type"),
        diam_from_mass=h.get("diameter_implied_by_mass"),
        phi=h.get("phi_from_stored_diameters"),
        nan=h.get("has_nan_or_inf"),
        first_nonfinite_step=h.get("first_nonfinite_step"),
        max_abs_pos=h.get("max_abs_position"),
        inside_box=h.get("positions_inside_box"),
        static=h.get("positions_static_frame0_only"),
        n_frames_eq_f0=h.get("n_frames_positions_equal_frame0"),
        health_verdict=h.get("verdict"),
        chunks=sorted(g(h, "chunk_presence", default={}).keys()),
        # thermo
        kT_mean=g(t, "kinetic_temperature", "mean"),
        kT_std=g(t, "kinetic_temperature", "std"),
        kT_first=g(t, "kinetic_temperature", "first"),
        kT_last=g(t, "kinetic_temperature", "last"),
        kT_min=g(t, "kinetic_temperature", "min"),
        kT_max=g(t, "kinetic_temperature", "max"),
        kT_drift=g(t, "kinetic_temperature", "tail_relative_drift"),
        kT_target=t.get("kT_target_inferred"),
        kT_vs_target=t.get("kT_last_vs_target"),
        pe_mean=g(t, "potential_energy", "mean"),
        pe_first=g(t, "potential_energy", "first"),
        pe_last=g(t, "potential_energy", "last"),
        pe_drift=g(t, "potential_energy", "tail_relative_drift"),
        pe_per_colloid_first=g(t, "potential_energy_per_colloid", "first"),
        pe_per_colloid_last=g(t, "potential_energy_per_colloid", "last"),
        P_mean=g(t, "pressure", "mean"),
        P_first=g(t, "pressure", "first"),
        P_last=g(t, "pressure", "last"),
        P_drift=g(t, "pressure", "tail_relative_drift"),
        rho_total=t.get("rho_total"),
        f0_pe=g(t, "frame0_fingerprint", "potential_energy"),
        f0_P=g(t, "frame0_fingerprint", "pressure"),
        f0_Pex=g(t, "frame0_fingerprint", "excess_pressure"),
        f0_kT=g(t, "frame0_fingerprint", "kinetic_temperature"),
        kT_A=g(ptk, "A", "mean"),
        kT_B=g(ptk, "B", "mean"),
        kT_A_last=g(ptk, "A", "last"),
        kT_B_last=g(ptk, "B", "last"),
        equi_ratio=t.get("equipartition_ratio_B_over_A"),
        equi_violated=t.get("equipartition_violated"),
        vrms=t.get("velocity_rms_by_type"),
        vkurt=t.get("velocity_kurtosis_by_type"),
        com_mom_max=g(t, "com_momentum_per_mass", "max"),
        tps_mean=g(t, "tps", "mean"),
        # structure
        colloid_type=s.get("colloid_type"),
        n_colloids=s.get("n_colloids"),
        coord_final=g(s, "final", "mean_coordination"),
        coord_late=g(s, "late_quarter_means", "mean_coordination"),
        coord_first=(g(s, "series", "mean_coordination", default=[None]) or [None])[0],
        nclus_final=g(s, "final", "n_clusters"),
        nclus_late=g(s, "late_quarter_means", "n_clusters"),
        lcf_final=g(s, "final", "largest_cluster_fraction"),
        lcf_late=g(s, "late_quarter_means", "largest_cluster_fraction"),
        lcf_first=(g(s, "series", "largest_cluster_fraction", default=[None]) or [None])[0],
        perc_dirs=g(s, "final", "n_percolating_directions"),
        perc_ever=s.get("ever_percolated_3d"),
        perc_max_dirs=s.get("max_percolating_directions"),
        perc_start=s.get("sustained_3d_percolation_start_step"),
        overlap_final=g(s, "final", "n_overlapping_pairs"),
        overlap_late=g(s, "late_quarter_means", "n_overlapping_pairs"),
        overlap_total=s.get("overlap_total_pairs_all_frames"),
        overlap_ever=s.get("overlap_ever"),
        max_interp=s.get("max_interpenetration_any_frame"),
        min_sep_any=s.get("min_pair_separation_any_frame"),
        min_sep_final=g(s, "final", "min_pair_separation"),
        Rg_final=g(s, "final", "largest_cluster_Rg"),
        # dynamics
        msd_slope=dy.get("loglog_slope_late"),
        msd_regime=dy.get("regime"),
        msd_plateau=dy.get("plateau_msd_in_R2"),
        com_drift=g(dy, "com_drift", "total_displacement_in_R"),
        img_max_delta=g(dy, "image_flag_excursion", "max_abs_delta"),
        img_never=g(dy, "image_flag_excursion", "n_colloids_that_never_crossed"),
        img_implied=g(dy, "image_flag_excursion", "implied_min_net_displacement_in_R"),
        sol_msd_slope=g(dy, "solvent_late_window_msd", "loglog_slope_late"),
        sol_msd_plateau=g(dy, "solvent_late_window_msd", "plateau_msd_in_R2"),
        sol_rms=g(dy, "solvent_late_window_msd", "rms_displacement_in_R_at_longest_lag"),
        # final frame / gofr
        gofr_peak_r=g(ff, "gofr_colloid_colloid", "first_peak_r"),
        gofr_peak_h=g(ff, "gofr_colloid_colloid", "first_peak_height"),
        gofr_contact_coord=g(ff, "gofr_colloid_colloid", "contact_peak_coordination"),
        gofr_large_r=g(ff, "gofr_colloid_colloid", "g_at_large_r"),
        gofr_pairs_below_2R=g(ff, "gofr_colloid_colloid", "n_pairs_below_2R"),
        gofr_min_sep=g(ff, "gofr_colloid_colloid", "min_separation"),
        cs_peak_r=g(ff, "gofr_colloid_solvent", "first_peak_r"),
        cs_peak_h=g(ff, "gofr_colloid_solvent", "first_peak_height"),
        cs_g_inside=g(ff, "gofr_colloid_solvent", "g_inside_colloid_radius"),
        cs_n_inside=g(ff, "gofr_colloid_solvent", "n_pairs_inside_colloid_radius"),
        ss_peak_r=g(ff, "gofr_solvent_solvent", "first_peak_r"),
        ss_min_sep=g(ff, "gofr_solvent_solvent", "min_separation"),
        Speak_q=g(ff, "structure_factor_colloid", "S_peak_q"),
        Speak_v=g(ff, "structure_factor_colloid", "S_peak_value"),
        S_qmin=g(ff, "structure_factor_colloid", "S_at_qmin"),
        pore_mean=g(ff, "pore_size_colloid", "mean_delta"),
        pore_p95=g(ff, "pore_size_colloid", "p95_delta"),
        void_meas=g(ff, "pore_size_colloid", "void_fraction_measured"),
        void_exp=g(ff, "pore_size_colloid", "void_fraction_expected"),
        sol_collapsed=g(d, "solvent_health", "collapsed"),
        sol_rg_first=g(d, "solvent_health", "rg_first"),
        sol_rg_last=g(d, "solvent_health", "rg_last"),
        sol_rg_ref=g(d, "solvent_health", "rg_uniform_reference"),
        sol_minsep_last=g(d, "solvent_health", "min_separation_last"),
    )
    rows.append(r)

json.dump(rows, open("outputs/cohort_table.json", "w"), indent=1, default=str)

KEYS = sys.argv[1:] if len(sys.argv) > 1 else None
if KEYS:
    for k in KEYS:
        print(f"\n=== {k}")
        for r in rows:
            print(f"  {r['file']:>2}  {r.get(k)}")
else:
    print("wrote outputs/cohort_table.json with", len(rows), "rows,", len(rows[0]), "fields")
    print("fields:", ", ".join(rows[0].keys()))
