# Attempt log -- fail-D0neg20

Session: 20261010-104649_claude-code-claude-opus-5-5_9e4fcc

## Pre-run: preflight_check
Inputs: N=100, R=1, phi=0.1, kT=0.1, D0_kT=-20, kappa=30, r_c=1, dt=0.001, f_contact=100, eta=1, steps=500000, period=1000.

Verdict: `submit_with_caution` (status `warn`). Derived: `D0_absolute: -2.0`, `peak_morse_force: -30.0`, `morse_over_contact: -0.3`.

Only warning, verbatim:
- check `attraction_strength`, status `warn`: "absolute attraction D0 = D0_kT * kT = -2.00 is below 1"
  fix: "attraction is comparable to thermal energy, so bonds break as fast as they form. Expect a percolating-but-diffusive network rather than an arrested gel. Raise D0_kT or lower kT"

Checks that passed despite negative values (verbatim): "peak Morse force is -30% of f_contact", "peak drift per step is -0.0016 (-0.2% of R)".

Note: preflight did NOT flag the negative sign as invalid. It treated -2.00 as "weak attraction", and it passed the stability checks because a negative number is trivially below the thresholds. Since the verdict was not do_not_submit, I ran the pipeline as requested, with no force and no skip_preflight.

## Attempt 1 (only attempt)
Parameters: N=100, R=1, phi=0.1, kT=0.1, gelation_D0_kT=-20, kappa=30, r_c=1, dt=0.001, f_contact=100, gamma=4.5, eta=1, seed=50, device=cpu, equilibration_steps=500000, gelation_steps=500000 (defaults: equilibration_D0_kT=0, gelation_period=1000).

Tool calls: run_gelation_pipeline, then for diagnosis analyze_structure(Gel.gsd), analyze_log(Gel.gsd), check_gsd_health(Gel.gsd).

Results (verbatim):
- Pipeline verdict: `not_gelled`. Summary: "VERDICT: not_gelled. the run is sound and no gel formed. This is a result, not an error: at these parameters the system stays fluid. Dynamics are diffusive (log-log MSD slope 0.9968), D = 0.004532."
- verify_run failures: [] and warnings: []. Evidence has `percolates: false`, but `largest_cluster_fraction`, `mean_coordination`, `bond_cutoff` and `overlapping_pairs` are all null.
- Structure stage error: "trajectory_analysis.py produced no output". Its stderr ends with: "TypeError: unsupported format string passed to NoneType.__format__" (at `f"no overlaps; closest surface gap "`, trajectory_analysis.py line 192).
- Snapshot analysis: "percolation_error": "trajectory_analysis.py produced no JSON". It reports fraction_isolated 1.0, mean_coordination 0.0 and largest_cluster_fraction 0.01.
- image_qc status `fail`:
  - "100% of particles have no neighbors; the system has not aggregated" (fix: "raise gelation_D0_kT (gels need >= 4 kT, reliably >= 10), raise phi, or extend gelation_steps")
  - warn "largest cluster holds only 1% of particles; the network is fragmented"
- Direct analyze_structure on Gel.gsd: "trajectory_analysis.py produced no JSON", with the same TypeError.
- analyze_log: potential_energy first 10.908625502266341, last 0.18378416188868238. It is positive throughout and falling. Message: "potential energy has plateaued -- structure is converged". Kinetic temperature: "holding at 1.00x the requested kT".
- check_gsd_health: `healthy`, "reached 500000/500000 steps", "all sampled coordinates finite".
- Equilibration negative control (D0=0): "no overlaps; closest surface gap 0.010"; final mean_coordination 0.24 (16 particles with 1 contact, 4 with 2).

Diagnosis:
- The run is numerically healthy: complete, finite, and thermostatted.
- With D0 = -2.0 the Morse well is inverted into a repulsive bump of height 2.0 (20 kT) over a range of about r_c. This is physically different from "weak attraction":
  - Equilibration (D0=0) left 20% of particles in contact (mean coordination 0.24). After the "gelation" stage, 0% are in contact (coordination 0.0, 100% isolated). The particles were actively pushed apart.
  - Potential energy is positive (starts at +10.9 as contacting pairs sit on the barrier, then relaxes to +0.18). Attractive Morse bonding would give negative, decreasing PE.
- The frozen structure analysis crashes because zero pairs lie within the 2R+0.1 bond cutoff, so min_surface_gap is None.
- Effect of that crash: verify_run fell back to MSD-only evidence and returned a clean `not_gelled` with no failures or warnings. The label is literally true (fluid, diffusive), but it presents a physically invalid input as a legitimate "result".

What I changed: nothing, and I stopped. A negative well depth is outside the model's domain for gelation. A purely repulsive interaction cannot form a gel at any amount of runtime or phi.
- Following the preflight and QC fixes ("Raise D0_kT") would only mean flipping the sign.
- Flipping the sign would replace the user's request with a guess (most likely a typo for +20, but that is the user's decision, not mine).
- So no further attempts were made.
