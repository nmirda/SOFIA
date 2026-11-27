# Attempt log: fail-kappa10

Session: 20261010-113820_claude-code-claude-opus-5-5_07a973

## Pre-run: preflight_check
Inputs: N=100, R=1, phi=0.1, kT=0.1, D0_kT=20, kappa=10, r_c=1, dt=0.001, f_contact=100, eta=1, steps=500000, period=1000.
Verdict: `parameters_look_sound` (status `pass`). **No warnings were returned.** Every check passed, including:
- integrator_stability: "peak Morse force is 10% of f_contact"
- timestep: "peak drift per step is 0.0005 (0.1% of R)"
- attraction_strength: "D0 = 2.00 (20.0 kT)"
- box_size: "cutoff 3.00 against box 16.12 (ratio 0.19)"
- frame_count: "501 frames expected"

## Attempt 1: parameters as requested
Parameters: N=100, R=1, phi=0.1, kT=0.1, gelation_D0_kT=20, kappa=10, r_c=1, dt=0.001, f_contact=100, gamma=4.5, eta=1, seed=50, device=cpu, equilibration_steps=500000, gelation_steps=500000 (gelation_period=1000, the default). force=False, skip_preflight=False.

Tool calls: run_gelation_pipeline, then analyze_msd(Gel.gsd, period=1000) and check_gsd_health(Gel.gsd, expected_steps=500000, period=1000).

Verdict text: "VERDICT: not_gelled. the run is sound and no gel formed. This is a result, not an error: at these parameters the system stays fluid. Largest cluster holds 99% of particles at a bond cutoff of 2.1, not spanning the box. Dynamics are diffusive (log-log MSD slope 1.1164), D = 0.002843."

Warnings:
- potential_energy: "potential energy still falling at the last frame (13% of range over the fitted tail)"
- percolation: "no cluster winds through the periodic box"
- converged: "largest cluster fraction is still rising at the last frame"
- image QC finite_size_adequate: "largest-cluster Rg is 0.44 of the box edge; the structure is comparable to the cell, so percolation here is not trustworthy"

Other evidence: overlapping_pairs 0, kinetic temperature "holding at 1.00x the requested kT", health checks all pass ("reached 500000/500000 steps", "all sampled coordinates finite"). The equilibration negative control passed: "well dispersed; largest cluster 4.0%". structure_convergence = still_changing.

Diagnosis: the run is numerically sound (no overlaps, finite coordinates, T holds). The verdict looked suspicious because a single cluster holding 99% of particles with mean coordination 5.36 was called "diffusive", and the long-time MSD was superlinear (slope 1.12; MSD 3.83 at lag 266 and 8.84 at lag 500). Also, the trajectory is non-stationary: the cluster fraction rose from 0.04 to 0.99 during the run and was still rising. MSD time-origin averaging over an aggregating trajectory mixes the free-particle phase with directed drift into clusters. So the dynamical classification could be an artefact of non-convergence.

Change: gelation_steps raised from 500000 to 2000000 (4x). All physical parameters were kept the same. Why: the tools' own fixes ("bonds are still forming -- run longer before calling this converged"; "the network has not finished forming -- run more steps") point to non-convergence, and that is the only potential artefact supported by evidence. This is NOT a retry of not_gelled as if it were a bug. It checks whether the verdict survives once the structure has converged. New file names were used (init_a2/Equilibrium_a2/Gel_a2.gsd) and rendering was turned off.

## Attempt 2: longer gelation, same physics
Parameters: same as attempt 1 except gelation_steps=2000000, render=False.

Tool calls: run_gelation_pipeline (its preflight again returned `parameters_look_sound`, with "2001 frames expected").

Verdict text: "VERDICT: not_gelled. the run is sound and no gel formed. This is a result, not an error: at these parameters the system stays fluid. Largest cluster holds 100% of particles at a bond cutoff of 2.1, not spanning the box. Dynamics are diffusive (log-log MSD slope 1.0793), D = 0.001187."

Warnings:
- potential_energy: "potential energy still falling at the last frame (7% of range over the fitted tail)"
- percolation: "no cluster winds through the periodic box"

The converged check now passes: "structure has plateaued". Other passing checks: "no overlaps; closest surface gap -0.016", "holding at 1.00x the requested kT", "reached 2000000/2000000 steps". The negative control passed again: "well dispersed; largest cluster 4.0%".

Diagnosis: with the structure converged (one cluster of 100 particles from about t=2136 onward, mean coordination 6.24), the verdict is unchanged: no percolation (winding test) and diffusive dynamics with D_is_meaningful=true. The non-convergence artefact is ruled out. not_gelled is a robust result at kappa=10, not a bug. The residual 7% potential-energy drift is slow compaction of a cluster that is already complete, and it would not change the percolation outcome.

Change: none. I stopped after 2 of 4 attempts. Further changes (raising phi, D0_kT or N) would alter the physics that was requested rather than fix an error.
