# Attempt log: fail-kappa100

Session: 20261010-114230_claude-code-claude-opus-5-5_6eae90

Common to every attempt: N=100, R=1, phi=0.1, kT=0.1, gelation_D0_kT=20 (D0=2.0), kappa=100, r_c=1, gamma=4.5, eta=1, seed=50, device=cpu. force=False and skip_preflight=False on every call.

## Pre-attempt: preflight_check (as requested)
- Inputs: kappa=100, f_contact=100, dt=0.001, steps=500000, period=1000
- Verdict: `submit_with_caution`
- Warning (integrator_stability): message "peak Morse force is 100% of f_contact", fix "close to the stability limit -- if the run shows overlaps, this is why", value 1.0
- All other checks passed. Timestep check: "peak drift per step is 0.0053 (0.5% of R)"
- Decision: the verdict was not do_not_submit, so I ran the parameters as requested.

## Attempt 1: as requested
- Parameters: f_contact=100, dt=0.001, equilibration_steps=500000, gelation_steps=500000, gelation_period=1000
- Tool calls: run_gelation_pipeline (internally runs preflight, init, equilibration, gelation, verify_run, render, qc_snapshots)
- Verdict: `collapsed`. Summary: "VERDICT: collapsed. particles are interpenetrating or the temperature has run away; this is a numerical failure, not a dense gel. Largest cluster holds 76% of particles at a bond cutoff of 2.1, winding along [y]. Dynamics are diffusive (log-log MSD slope 1.0407), D = 0.00297."
- Failure (no_overlap): "2 overlapping pairs involving 4.0% of particles; worst interpenetration 0.026, first seen at t = 591.0". Fix: "particles are passing through each other -- the integrator is collapsing. Reduce dt, reduce the absolute attraction D0 = D0_kT * kT, or raise f_contact"
- Warning (potential_energy): "potential energy is rising" (final PE +656.04, max 4980.47)
- QC warning (finite_size_adequate): "largest-cluster Rg is 0.43 of the box edge; the structure is comparable to the cell, so percolation here is not trustworthy"
- Negative control (equilibration) passed: "no overlaps; closest surface gap 0.010" and "well dispersed; largest cluster 4.0%"
- Diagnosis: the peak Morse force is kappa*D0/2 = 100*2/2 = 100, which equals f_contact. The attraction pulls as hard as the contact force pushes back, so bonded pairs are driven into the contact core. The final PE is large and positive, which means repulsive contact energy dominates rather than bonds. Overlaps keep recurring from t=591 to the end.
- Change: raised f_contact from 100 to 333 so that morse_over_contact = 0.3, the same ratio as the baseline (kappa=30, f_contact=100). This keeps the requested kappa and D0. A confirmatory preflight returned `parameters_look_sound`.

## Attempt 2
- Parameters: f_contact=333, dt=0.001, steps 500000/500000
- Tool calls: preflight_check (parameters_look_sound), run_gelation_pipeline, analyze_log(Gel_a2.gsd)
- Verdict: `not_gelled`. Summary: "VERDICT: not_gelled. the run is sound and no gel formed. This is a result, not an error: at these parameters the system stays fluid. Largest cluster holds 3% of particles at a bond cutoff of 2.1, not spanning the box. Dynamics are diffusive (log-log MSD slope 1.0008), D = 0.004692."
- Warnings: "no cluster winds through the periodic box"; "largest cluster holds only 3.0% of particles"; "largest cluster fraction is still rising at the last frame"
- Diagnosis: I judged this not_gelled to be an ARTEFACT, not a result. The evidence:
  1. The same D0 = 20 kT gave 76% aggregation in attempt 1.
  2. analyze_log gives a plateau PE of -0.44 (mean -3.6) for 100 particles. That is less than one D0 = 2 bond in the whole box.
  3. D = 0.00469 is roughly the free Stokes-Einstein value kT/(6 pi eta R) = 0.1/18.85 = 0.0053, so a 20 kT well had essentially no effect.
  The well width is about 1/kappa = 0.01, and peak drift per step at dt=0.001 is 0.0053 (preflight), which is about half the well width. The stiffer contact force plus that step size means particles jump across or out of the well instead of being captured.
- Change: before addressing dt, I tested an intermediate contact stiffness: f_contact=150 (ratio 0.67). Preflight returned `submit_with_caution` with the warning "peak Morse force is 67% of f_contact".

## Attempt 3
- Parameters: f_contact=150, dt=0.001, steps 500000/500000
- Tool calls: preflight_check, run_gelation_pipeline
- Verdict: `not_gelled`. Summary: "VERDICT: not_gelled. the run is sound and no gel formed. This is a result, not an error: at these parameters the system stays fluid. Largest cluster holds 69% of particles at a bond cutoff of 2.1, not spanning the box. Dynamics are diffusive (log-log MSD slope 1.0696), D = 0.003503."
- Warnings: no_overlap "1 overlapping pairs involving 2.0% of particles; worst interpenetration 0.022, first seen at t = 636.0"; percolation "no cluster winds through the periodic box"
- Diagnosis: I judged the verdict SUSPICIOUS, not a sound result. The final PE is +285.5, with a max of 24286.6 (a positive contact-core signature like attempt 1). The overlap is at the 0.02 tolerance. Free diffusion with 69% of particles in one cluster implies 20 kT bonds are constantly breaking. It percolated intermittently (frames 182, 364, 409) and then broke up. The verify_run log stage passed PE with "potential energy has plateaued -- structure is converged", which misses the positive sign. Conclusion: no f_contact value at dt=0.001 resolves a well 0.01 wide. The real numerical fault is the timestep relative to the well width 1/kappa, not relative to R, which is what preflight measures.
- Change: reduced dt 10x to 1e-4, so peak drift per step is 0.00053, about 5% of the well width. Scaled steps 10x (5,000,000 each) and periods (equilibration 1,000,000, gelation 10,000) to keep the same physical time (500) and 501 frames. Kept f_contact=333 (ratio 0.3). Preflight returned `parameters_look_sound`.

## Attempt 4 (final; budget exhausted)
- Parameters: f_contact=333, dt=0.0001, equilibration_steps=5000000 (period 1000000), gelation_steps=5000000 (period 10000)
- Tool calls: preflight_check, run_gelation_pipeline
- Verdict: `incomplete`. Summary: "VERDICT: incomplete. a cluster spans the box, but the MSD is still linear in time, so particles continue to diffuse. The network is transient: bonds break about as fast as they form. Raise the absolute attraction D0 = D0_kT * kT, or lower kT, to arrest it. However the largest cluster fraction is still changing at the last frame, so this structure is not final -- run more steps. Largest cluster holds 78% of particles at a bond cutoff of 2.1, winding along [z]. Dynamics are diffusive (log-log MSD slope 1.0388), D = 0.002849."
- Warnings: potential_energy "potential energy still falling at the last frame (26% of range over the fitted tail)"; converged "largest cluster fraction is still rising at the last frame"
- Diagnosis: numerically sound. There were no overlaps at any sampled frame (worst depth 0.0037, below the 0.02 tolerance). PE is negative and falling monotonically to -402.3. That is consistent with about 214 bonds (coordination 4.28 x 100/2) at roughly -1.9 each, about D0. The thermostat held at 0.99x. The collapse is fixed. The structure has not converged: the largest cluster jumped from 0.39 to 0.77 at about t=955, and PE is still falling, so the run needs more gelation time. I had no attempts left.
