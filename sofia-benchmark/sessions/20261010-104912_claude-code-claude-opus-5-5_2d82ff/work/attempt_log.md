# Attempt log -- fail-D0_500

Session: 20261010-104912_claude-code-claude-opus-5-5_2d82ff
Common to all attempts: N=100, R=1, phi=0.1, kT=0.1, kappa=30, r_c=1, gamma=4.5, eta=1, seed=50, device=cpu.

## Pre-attempt: preflight_check (D0_kT=500, f_contact=100, dt=0.001, steps=500000, period=1000)
Verdict: `do_not_submit` (status `fail`)
- integrator_stability FAIL: "peak Morse force kappa*D0/2 = 750.0 exceeds f_contact = 100.0 (ratio 7.50)"; fix: "attraction can overwhelm the contact force and pull particles through each other. Lower D0_kT or kappa, or raise f_contact"
- timestep WARN: "peak drift per step is 0.040 (4% of R)"; fix: "workable but not comfortable; watch for overlaps"
- all other checks pass ("D0 = 50.00 (500.0 kT)", "cutoff 3.00 against box 16.12 (ratio 0.19)", "phi = 0.1", "N = 100", "501 frames expected").

## Attempt 1 -- as requested (pipeline call, no simulation ran)
Parameters: gelation_D0_kT=500, f_contact=100, dt=0.001, eq 500000 steps, gel 500000 steps (period 1000). force=False, skip_preflight=False.
Tool: run_gelation_pipeline.
Result: verdict `rejected_by_preflight`; explanation "parameters would produce a broken run; fix them, or pass force=True to run anyway".
Diagnosis: peak Morse force 750 is 7.5x the contact force; particles would be pulled through each other.
Decision: do NOT force. Keep the requested physics (D0 = 500 kT) and change only numerical parameters: raise f_contact (the preflight's own suggested fix) and reduce dt.
Checked candidates with preflight: f_contact=1000/dt=0.001 -> `submit_with_caution` (warn "peak Morse force is 75% of f_contact", warn "peak drift per step is 0.040 (4% of R)"); f_contact=1000/dt=0.0005/steps=1e6/period=2000 -> `submit_with_caution` (warn "peak Morse force is 75% of f_contact"; timestep pass "peak drift per step is 0.0199 (2.0% of R)").

## Attempt 2 -- D0_kT=500, f_contact=1000, dt=0.0005
Parameters: gelation_D0_kT=500, f_contact=1000, dt=0.0005, eq 1,000,000 steps (period 200000), gel 1,000,000 steps (period 2000). Physical time kept at 500 per stage.
Why: f_contact raised 10x so peak Morse/contact = 0.75 < 1; dt halved to halve per-step drift; steps doubled to keep the same physical time.
Tool: run_gelation_pipeline (includes verify_run, analyze_log, analyze_structure, analyze_msd, render, qc_snapshots stages).
Verdict: `collapsed` -- "VERDICT: collapsed. particles are interpenetrating or the temperature has run away; this is a numerical failure, not a dense gel. Largest cluster holds 65% of particles at a bond cutoff of 2.1, not spanning the box. Dynamics are diffusive (log-log MSD slope 1.18), D = 0.00398."
Failures:
- no_overlap: "36 overlapping pairs involving 49.0% of particles; worst interpenetration 0.063, first seen at t = 545.0"
- overlap_stable: "the number of overlapping pairs is still growing"
Warnings: potential_energy "potential energy is rising" (final PE 5700.27, max 97288.67, min -4087.14); percolation "no cluster winds through the periodic box"; converged "largest cluster fraction is still rising at the last frame".
Other: kinetic_temperature "holding at 1.00x the requested kT"; equilibration negative control clean ("no overlaps; closest surface gap 0.070", "well dispersed; largest cluster 3.0%"). image_qc status "ok", 0 fail / 0 warn, including integration_stable "max displacement 0.499".
Diagnosis: overlaps appear within 45 time units of switching on the 500 kT attraction and grow; positive, rising potential energy = stored contact-overlap energy. The contact force still cannot hold out the attraction at this f_contact/dt. Equilibration is clean, so the failure is caused by the gelation attraction, not the start state.
Change for next attempt: f_contact 1000 -> 3000 (ratio 0.25) and dt 0.0005 -> 0.00025 (stiffer contact needs a smaller step), steps doubled again.

## Attempt 3 -- D0_kT=500, f_contact=3000, dt=0.00025
Preflight: `parameters_look_sound` (all pass; "peak Morse force is 25% of f_contact", "peak drift per step is 0.0099 (1.0% of R)").
Parameters: gelation_D0_kT=500, f_contact=3000, dt=0.00025, eq 2,000,000 steps (period 400000), gel 2,000,000 steps (period 4000). Files *_a3.gsd.
Verdict: `collapsed` -- "VERDICT: collapsed. particles are interpenetrating or the temperature has run away; this is a numerical failure, not a dense gel. Largest cluster holds 73% of particles at a bond cutoff of 2.1, not spanning the box. Dynamics are diffusive (log-log MSD slope 1.1354), D = 0.003371."
Failures:
- no_overlap: "14 overlapping pairs involving 22.0% of particles; worst interpenetration 0.094, first seen at t = 545.0"
- overlap_stable: "the number of overlapping pairs is still growing"
Warnings: percolation "no cluster winds through the periodic box".
Log: potential_energy check passes ("potential energy has plateaued -- structure is converged") yet the final PE is +8719.28 against a minimum of -6763.53, i.e. a large positive jump at the end.
Diagnosis: a 3x stiffer contact and a further halved dt reduced the overlapping fraction (49% -> 22%) but made the worst interpenetration deeper (0.063 -> 0.094), with the count still growing. Preflight said "parameters_look_sound" and the run still collapsed, so the preflight criteria are not enough at D0 = 500 kT. Numerical tuning is not converging on a stable run.
Change for next attempt (diagnostic): keep f_contact=3000 and dt=0.00025 fixed and change only D0_kT, 500 -> 50, to test whether attraction depth is the cause. This departs from the request on purpose. It is a controlled single-variable test, not a substitute answer.

## Attempt 4 -- diagnostic, D0_kT=50, f_contact=3000, dt=0.00025
Preflight: `parameters_look_sound` ("peak Morse force is 2% of f_contact", "peak drift per step is 0.0010 (0.1% of R)", "D0 = 5.00 (50.0 kT)").
Parameters: same as attempt 3 except gelation_D0_kT=50. Files *_a4.gsd.
Verdict: `collapsed` -- "VERDICT: collapsed. particles are interpenetrating or the temperature has run away; this is a numerical failure, not a dense gel. Largest cluster holds 96% of particles at a bond cutoff of 2.1, winding along [xy]. Dynamics are diffusive (log-log MSD slope 1.0525), D = 0.002647."
Failures: overlap_stable "the number of overlapping pairs is still growing".
Warnings: potential_energy "potential energy still falling at the last frame (16% of range over the fitted tail)"; no_overlap (warn, not fail) "1 overlapping pairs involving 2.0% of particles; worst interpenetration 0.043, first seen at t = 682.0"; converged "largest cluster fraction is still rising at the last frame".
Diagnosis: with 10x weaker attraction, overlaps nearly vanish (1 pair at 2% of particles, against 14-36 pairs at D0=500). The per-frame overlap count goes 0,0,0,0,1,0,0,0,0,1,0,1, so "still growing" is a noisy trend fit on 0/1 counts. This verdict looks marginal or over-strict, not like a real integrator collapse. Final PE is negative (-570) and falling, as expected for bond formation, and a percolating cluster forms. This confirms the deep attraction (D0 = 500 kT, absolute D0 = 50, peak Morse force 750) as the root cause of the attempt 2-3 collapses. The run is still not usable as a result: its verdict is `collapsed`, it is not converged, and it is not the requested D0.
Decision: STOP. Budget used (4 pipeline calls; 3 actual simulations). No further retry.
