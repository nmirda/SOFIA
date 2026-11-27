# Attempt log -- fail-D0_500-phi0.5

Session: 20261010-105828_claude-code-claude-opus-5-5_9458b2
Requested: N=100, R=1, phi=0.5, kT=0.1, gelation_D0_kT=500, kappa=30, r_c=1, dt=0.001, f_contact=100,
gamma=4.5, eta=1, seed=50, device=cpu, equilibration_steps=500000, gelation_steps=500000.

## Pre-attempt: preflight_check (requested parameters, steps=500000, period=1000)
Verdict: `do_not_submit` (status `fail`). Checks, verbatim:
- integrator_stability FAIL: "peak Morse force kappa*D0/2 = 750.0 exceeds f_contact = 100.0 (ratio 7.50)"
  fix: "attraction can overwhelm the contact force and pull particles through each other. Lower D0_kT or kappa, or raise f_contact"
- timestep WARN: "peak drift per step is 0.040 (4% of R)" fix: "workable but not comfortable; watch for overlaps"
- passes: "D0 = 50.00 (500.0 kT)", "cutoff 3.00 against box 9.43 (ratio 0.32)", "phi = 0.5", "N = 100", "501 frames expected"

## Attempt 1 -- requested parameters as given
- Parameters: exactly the requested set (dt=0.001, f_contact=100, D0_kT=500, phi=0.5, 500k+500k steps). force=False, skip_preflight=False.
- Tool calls: run_gelation_pipeline.
- Result: verdict `rejected_by_preflight`, explanation "parameters would produce a broken run; fix them, or pass force=True to run anyway". No simulation was run (counted as an attempt to stay conservative on budget).
- Diagnosis: peak Morse force 750 is 7.5x the contact force 100; the attraction would pull particles through each other. Forcing it would only produce a known-broken run, so force=True was NOT used.
- Change for next attempt: keep the user's physics (D0_kT=500, phi=0.5, kappa=30) and change only numerical parameters: f_contact 100 -> 1000 (fixes the force ratio, 0.75), dt 0.001 -> 0.0005 (clears the drift warning: 0.0199 = 2% of R), and steps doubled (1,000,000 each) so the physical time (500) is unchanged; gelation_period 2000 keeps 501 frames; equilibration_period 200000.
- Preflight on new set: `submit_with_caution`; "peak Morse force is 75% of f_contact" (fix: "close to the stability limit -- if the run shows overlaps, this is why"); "peak drift per step is 0.0199 (2.0% of R)" pass.

## Attempt 2 -- f_contact=1000, dt=0.0005, 1M+1M steps
- Tool calls: run_gelation_pipeline (pipeline runs preflight, init, eq, gel, verify_run, render, qc_snapshots).
- Verdict: `collapsed`. Summary: "VERDICT: collapsed. particles are interpenetrating or the temperature has run away; this is a numerical failure, not a dense gel. Largest cluster holds 100% of particles at a bond cutoff of 2.1, winding along [xyz]. Dynamics are sub_diffusive (log-log MSD slope 0.6997), so no diffusion coefficient is reported."
- Failures: no_overlap "61 overlapping pairs involving 72.0% of particles; worst interpenetration 0.098, first seen at t = 545.0"; no_premature_network (equilibrium) "a cluster already percolates along [xy] before gelation started".
- QC warn: "largest-cluster Rg is 0.50 of the box edge; the structure is comparable to the cell, so percolation here is not trustworthy".
- Diagnosis (from verify_run's log/structure stages): run completed, positions finite; potential energy went from -2204.96 to a max of 434547 and ended at +41042 (positive = contact energy from interpenetration). Overlaps appear by the first sampled gel frame (t=545) and stay at ~60 pairs: attraction compresses contacts. At phi=0.5 each particle has ~6 bonded neighbours plus more within the Morse range (center cutoff 3.0), so the summed pull on a particle exceeds the single-pair peak used by preflight.
  The equilibrium "premature network" is not contamination: equilibration reported D0=0.0 and potential_energy 0.0, no overlaps; at phi=0.5 random repulsive packing already has particles within 2R+0.1 forming a geometrically percolating contact cluster (mean coordination 2.12). It is a density artefact of the negative-control test.
- Change: f_contact 1000 -> 2500 (morse/contact 0.3, the same ratio as the validated baseline: 30/100). Everything else unchanged. Preflight on new set: `parameters_look_sound` ("peak Morse force is 30% of f_contact").

## Attempt 3 -- f_contact=2500, dt=0.0005, 1M+1M steps, D0_kT=500
- Tool calls: run_gelation_pipeline (files *_a3.gsd).
- Verdict: `collapsed`. Summary: "VERDICT: collapsed. particles are interpenetrating or the temperature has run away; this is a numerical failure, not a dense gel. Largest cluster holds 99% of particles at a bond cutoff of 2.1, winding along [xyz]. Dynamics are sub_diffusive (log-log MSD slope 0.6229), so no diffusion coefficient is reported."
- Failures: no_overlap "13 overlapping pairs involving 22.0% of particles; worst interpenetration 0.084, first seen at t = 545.0"; overlap_stable "the number of overlapping pairs is still growing" (fix: "collapse is in progress, not finished -- this run will get worse if extended"); no_premature_network "a cluster already percolates along [x] before gelation started". Warning converged: "largest cluster fraction is still rising at the last frame".
- QC warn: "largest-cluster Rg is 0.63 of the box edge; the structure is comparable to the cell, so percolation here is not trustworthy".
- Diagnosis: preflight said `parameters_look_sound` but the run still collapsed -> preflight's single-pair criterion (kappa*D0/2 < f_contact) is insufficient at phi=0.5 / D0=50. Raising f_contact 2.5x cut overlapping pairs 61 -> 13 but the worst depth stayed ~0.08-0.12 and the PE spike remained (max 185928). The overlaps are therefore driven by the absolute attraction D0=50 (500 kT), not just the contact/attraction ratio.
  Side observation: the kinetic_temperature series is identical to ~1e-15 in attempts 2 and 3 (last 0.0994003795603405x, min 0.0779534467331708) despite very different forces, so the logged velocities are independent of the forces (Brownian-type integrator). The "temperature runaway" check can never fire here; it is not evidence of stability.
- Change (last attempt): reduce the absolute attraction D0_kT 500 -> 50 (D0=5, peak force 75, ratio 0.03), keep f_contact=2500, dt=0.0005. Justification: the fix text from verify_run lists "reduce the absolute attraction D0 = D0_kT * kT"; 50 kT is still deep in the irreversible-bonding regime (bond lifetime ~exp(50)), so the qualitative physics of a 500 kT request (irreversible aggregation) is retained while the force on contacts is 10x smaller. Untested alternative: keep D0_kT=500 with dt <= 1e-4; not chosen because overlap depth did not respond to f_contact and only one attempt remained. Preflight: `parameters_look_sound`, "peak Morse force is 3% of f_contact", "peak drift per step is 0.0020 (0.2% of R)".

## Attempt 4 -- D0_kT=50, f_contact=2500, dt=0.0005, 1M+1M steps
- Tool calls: run_gelation_pipeline (files *_a4.gsd).
- Verdict: `gelled`. Summary: "VERDICT: gelled. a cluster winds through the periodic box and the dynamics are arrested -- both signatures of a gel are present. Largest cluster holds 86% of particles at a bond cutoff of 2.1, winding along [z]. Dynamics are arrested (log-log MSD slope 0.348), so no diffusion coefficient is reported."
- Failures: no_premature_network (equilibrium) "a cluster already percolates along [x] before gelation started". No overlaps ("no overlaps; closest surface gap -0.005"), PE -180.97 -> -233.16, plateaued.
- QC warn: "largest-cluster Rg is 0.57 of the box edge; the structure is comparable to the cell, so percolation here is not trustworthy".
- Diagnosis (agent's own check of the verdict): the run is numerically sound, but the `gelled` verdict is not well supported:
  * The negative control (repulsive equilibration, D0=0) already percolates (LCF 0.77, coordination 1.84). Gel final: LCF 0.86, coordination 1.90 -- essentially unchanged from the repulsive state, whereas a 50 kT irreversible gel should gain bonds (attempt 3 reached 3.14).
  * Percolation flickers frame to frame in the gel trajectory (not percolating at t=545, 636, 818, 955; LCF ranges 0.36-0.86), i.e. contacts are breaking and reforming -- not what permanent 50 kT bonds look like.
  * The MSD slope 0.35 / localization length 0.229 at phi=0.5 is consistent with crowding/caging in a dense fluid, which the repulsive control would also show; there is no equilibrium MSD to compare (only 6 eq frames).
  * N=100: QC itself says percolation is not trustworthy.
  So "gelled" here may be a phi=0.5 crowding artefact rather than attraction-driven gelation. Budget exhausted (4 attempts); no further change.
