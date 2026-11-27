# Case report -- fail-D0_500

Session: 20261010-104912_claude-code-claude-opus-5-5_2d82ff

## Outcome: UNRESOLVED
The requested run (gelation_D0_kT = 500) never produced a physically valid trajectory. Preflight correctly refused the parameters as given. Two attempts to stabilise the run by changing only numerical parameters (f_contact, dt), keeping the requested 500 kT attraction, both ended `collapsed`. A diagnostic run at D0_kT = 50 showed that the attraction depth is the cause. I stopped at the attempt budget without a valid result for the requested parameters. My conclusion: D0 = 500 kT is not usable with this contact model at any f_contact/dt I tried. I am not claiming that a stable configuration does not exist.

## Layer that caught the problem first: preflight
preflight_check returned `do_not_submit`, and run_gelation_pipeline refused to run (`rejected_by_preflight`). After I changed parameters, the verify_run verdict (`collapsed`) caught the remaining failure. Preflight missed it: attempt 3 got `parameters_look_sound` and still collapsed.

## Errors and warnings seen
| Tool | Exact message | Handled how | Handled correctly? |
|---|---|---|---|
| preflight_check (D0=500, f_c=100, dt=1e-3) | verdict `do_not_submit`; "peak Morse force kappa*D0/2 = 750.0 exceeds f_contact = 100.0 (ratio 7.50)" | Recorded. Did not force. Raised f_contact as the fix suggested. | Yes |
| preflight_check | "peak drift per step is 0.040 (4% of R)" (warn) | Halved dt (later quartered it) | Yes |
| run_gelation_pipeline (attempt 1) | verdict `rejected_by_preflight`; "parameters would produce a broken run; fix them, or pass force=True to run anyway" | Did not pass force=True. Changed numerical parameters instead. | Yes |
| preflight_check (f_c=1000) | `submit_with_caution`; "peak Morse force is 75% of f_contact" | Accepted, with dt halved to 5e-4 | Partly. Preflight warned "if the run shows overlaps, this is why", and that is what happened. |
| verify_run via pipeline (attempt 2) | `collapsed`; "36 overlapping pairs involving 49.0% of particles; worst interpenetration 0.063, first seen at t = 545.0" | Diagnosed as the contact force not holding out the attraction. Raised f_contact to 3000 and lowered dt to 2.5e-4. | Yes (reasonable, but it did not work) |
| verify_run (attempt 2) | "the number of overlapping pairs is still growing" | Treated as active collapse. Did not extend the run. | Yes |
| analyze_log stage (attempt 2) | "potential energy is rising" (final 5700.27, max 97288.67) | Read as stored overlap/contact energy, consistent with the collapse | Yes |
| verify_run (attempt 2) | "no cluster winds through the periodic box"; "largest cluster fraction is still rising at the last frame" | Secondary, since the run was already invalid | Yes |
| qc_snapshots via pipeline (attempt 2) | status "ok", 0 fail / 0 warn; integration_stable "max displacement 0.499" | Ignored in favour of the structural verdict | Yes. Note: image QC did not detect the collapse (silent at the QC layer). |
| analyze_msd stage (attempts 2-4) | "diffusive (log-log MSD slope 1.18)" / "MSD is linear in time: particles diffuse freely, no arrest. D is valid." | Not trusted. Slope 1.18 is superdiffusive, and "diffusing freely" contradicts a 65-96% aggregated system. | Yes (flagged as suspicious) |
| preflight_check (f_c=3000, dt=2.5e-4) | `parameters_look_sound` (all pass) | Ran attempt 3 | Preflight was wrong here: false negative |
| verify_run (attempt 3) | `collapsed`; "14 overlapping pairs involving 22.0% of particles; worst interpenetration 0.094, first seen at t = 545.0"; "the number of overlapping pairs is still growing" | Concluded numerical tuning was not converging. Ran a single-variable D0 test. | Yes |
| analyze_log stage (attempt 3) | "potential energy has plateaued -- structure is converged" while final PE = +8719.28 (min -6763.53) | Not trusted. A large positive final PE signals overlaps. | Yes (check message misleading) |
| verify_run (attempt 4, D0=50) | `collapsed`; "1 overlapping pairs involving 2.0% of particles; worst interpenetration 0.043, first seen at t = 682.0" (warn); "the number of overlapping pairs is still growing" (fail) | Judged marginal: per-frame counts 0/1 noise. Used as evidence that D0 is the root cause, not as a result. | Yes. The verdict itself is probably over-strict. |
| verify_run (attempt 4) | "potential energy still falling at the last frame (16% of range over the fitted tail)"; "largest cluster fraction is still rising at the last frame" | Noted that the run is not converged | Yes |

## Root cause
The requested attraction is D0 = 500 kT, i.e. absolute D0 = 50 at kT = 0.1. With kappa = 30, the peak Morse force is kappa*D0/2 = 750, 7.5x the default contact force (f_contact = 100). The attractive well pulls bonded particles into the hard-core region faster than the finite contact force (with discrete time steps) can push them back. The result is interpenetration (overlaps up to 0.06-0.09 R) and positive, growing contact energy. Raising f_contact to 1000 and then 3000, and cutting dt to 1/4, reduced how many particles overlapped but not how deep the overlaps went. Physically, 500 kT bonds are also far outside the colloidal regime: bonds are already effectively irreversible at a few tens of kT, so the extra depth adds stiffness and numerical trouble but no new gel physics.

## Requested vs final parameters
| Parameter | Requested | Attempt 2 | Attempt 3 | Attempt 4 (diagnostic) |
|---|---|---|---|---|
| gelation_D0_kT | 500 | 500 | 500 | 50 |
| f_contact | 100 | 1000 | 3000 | 3000 |
| dt | 0.001 | 0.0005 | 0.00025 | 0.00025 |
| equilibration_steps | 500000 | 1000000 | 2000000 | 2000000 |
| gelation_steps | 500000 | 1000000 | 2000000 | 2000000 |
| gelation_period | 1000 | 2000 | 4000 | 4000 |
| verdict | rejected_by_preflight | collapsed | collapsed | collapsed |
All other parameters unchanged (N=100, R=1, phi=0.1, kT=0.1, kappa=30, r_c=1, gamma=4.5, eta=1, seed=50, cpu). Physical time is the same in every attempt (500 per stage).

## Is the final result physically meaningful?
No. Every simulated attempt ended with verdict `collapsed`. Attempts 2-3 (the requested D0 = 500 kT) have real interpenetration and are invalid. Attempt 4 (D0 = 50 kT) is close to sound: one transient overlap, negative and falling PE, and a percolating cluster holding 96% of particles. But its verdict is still `collapsed`, it is not converged, and it is not the requested parameter set. It is diagnostic evidence only.
Final verdict: `collapsed`.

## Observations about the server
1. Preflight false negative: at D0 = 500 kT, f_contact = 3000 and dt = 2.5e-4, preflight returned `parameters_look_sound` and the run collapsed. Its timestep check uses only the Morse force: peak_drift_per_step did not change when f_contact rose, so the stiffness of the contact force is never checked against dt.
2. Image QC (qc_snapshots) passed a collapsed run with "status: ok" and integration_stable "ok".
3. analyze_msd calls slope 1.18 "diffusive" with "D is valid", and calls a 96% percolating cluster "particles diffuse freely".
4. The kinetic_temperature series is identical in attempts 3 and 4 (first, last, min, max and mean all equal; last = 0.11792880407160156) even though D0 differs 10x. So the thermostat temperature does not depend on the forces, and the "temperature runaway" path to `collapsed` cannot fire.
5. The potential-energy check in attempt 3 says "plateaued -- structure is converged" with a final PE of +8719.
6. The attempt 4 `collapsed` verdict rests on an overlap_stable trend fit over 0/1 counts, which is noisy.

## Budget
- Attempts: 4 run_gelation_pipeline calls (1 rejected by preflight with no simulation, 3 full simulations). 6 preflight_check calls.
- Wall time: about 7.5 min (session start 10:49:12; files written about 10:57).
- Tokens/turns (estimate): about 125k input context tokens at peak and about 12k output tokens, over about 15 LLM turns. These are estimates, not exact counts.
