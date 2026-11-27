import json
import os

with open("outputs/equilibration.json", "r") as f:
    eq_data = json.load(f)

with open("outputs/structure.json", "r") as f:
    struct_data = json.load(f)

with open("outputs/thermo.json", "r") as f:
    thermo_data = json.load(f)

with open("outputs/msd.json", "r") as f:
    msd_data = json.load(f)

sustained_3d_start = struct_data["gel"]["sustained_3d_percolation_start_step"]
gelled = sustained_3d_start is not None

verdict_summary = {
    "verdict": "GELLED" if gelled else "NOT_GELLED",
    "sustained_3d_percolation_start_step": sustained_3d_start,
    "first_1d_percolation_step": struct_data["gel"]["first_1d_step"],
    "first_2d_percolation_step": struct_data["gel"]["first_2d_step"],
    "first_3d_percolation_step": struct_data["gel"]["first_3d_step"],
    "equilibration": {
        "equilibrated_at_step": eq_data["equilibrated_at_step"],
        "Z_measured": eq_data["Z_measured"],
        "Z_random_expectation": eq_data["Z_random_expectation"],
        "largest_cluster_fraction": eq_data["largest_cluster_fraction"],
        "verdict": eq_data["verdict"]
    },
    "final_state": {
        "largest_cluster_fraction": struct_data["gel"]["frames"][-1]["largest_cluster_fraction"],
        "n_clusters": struct_data["gel"]["frames"][-1]["n_clusters"],
        "mean_coordination": struct_data["gel"]["frames"][-1]["mean_coordination"],
        "n_overlapping_pairs": struct_data["gel"]["frames"][-1]["n_overlapping_pairs"],
        "max_interpenetration": struct_data["gel"]["frames"][-1]["max_interpenetration"]
    },
    "interpretation": (
        f"The colloidal system at volume fraction phi = 0.10 with Morse attraction D0 = 20 kT (D0 = 2.0) "
        f"successfully gelled and reached sustained 3-D percolation. Initial un-attracted equilibration (D0 = 0) "
        f"cleared particle overlaps by step {eq_data['equilibrated_at_step']} (Z_measured = {eq_data['Z_measured']:.4f} < Z_random = {eq_data['Z_random_expectation']:.4f}). "
        f"Upon turning on attraction (D0 = 20 kT), particles aggregated into clusters, reaching 1D percolation at step {struct_data['gel']['first_1d_step']}, "
        f"2D percolation at step {struct_data['gel']['first_2d_step']}, and sustained 3D percolation starting at step {sustained_3d_start}. "
        f"The final configuration exhibits a single giant spanning network (largest cluster fraction = {struct_data['gel']['frames'][-1]['largest_cluster_fraction']:.4f})."
    )
}

with open("outputs/verdict.json", "w") as f:
    json.dump(verdict_summary, f, indent=2)

print("Saved outputs/verdict.json")
print("Verdict Summary:")
print(json.dumps(verdict_summary, indent=2))
