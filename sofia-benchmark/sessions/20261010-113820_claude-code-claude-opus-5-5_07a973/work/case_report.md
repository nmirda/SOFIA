# Case report: fail-kappa10

Session: 20261010-113820_claude-code-claude-opus-5-5_07a973

## Outcome: SOLVED
The requested simulation (kappa=10) ran soundly and was verified. The final verdict is **not_gelled**, which is a legitimate physical result, not an error. I checked whether the attempt-1 verdict was a non-convergence artefact by running gelation 4x longer. The verdict held.

## Which layer caught the problem first
**verify_run verdict.** Preflight passed kappa=10 with no warnings (`parameters_look_sound`). Nothing crashed or collapsed. The pipeline's verify_run stage was the first and only layer to report the consequence of the override: no percolating network ("not_gelled"). Its convergence warnings ("largest cluster fraction is still rising at the last frame") were what led me to check whether that verdict was an artefact. The agent's own check (a superlinear long-time MSD on a 99%-aggregated system) added to the suspicion. There was no silent failure: every anomaly was reported by a tool.

## Errors and warnings seen
| Tool | Exact message | Handled how | Handled correctly? |
|---|---|---|---|
| preflight_check | verdict `parameters_look_sound`; no warnings (e.g. "peak Morse force is 10% of f_contact") | Proceeded with the requested parameters; no force/skip flags needed | Yes |
| run_gelation_pipeline / verify_run (attempt 1) | "VERDICT: not_gelled. the run is sound and no gel formed. This is a result, not an error: at these parameters the system stays fluid. Largest cluster holds 99% of particles at a bond cutoff of 2.1, not spanning the box. Dynamics are diffusive (log-log MSD slope 1.1164), D = 0.002843." | Not treated as a bug; checked for a non-convergence artefact | Yes |
| verify_run, log stage (attempt 1) | "potential energy still falling at the last frame (13% of range over the fitted tail)" | Basis for running longer in attempt 2 | Yes |
| verify_run, structure stage (attempt 1) | "largest cluster fraction is still rising at the last frame" | Basis for running longer in attempt 2 | Yes |
| verify_run, structure stage (attempts 1 and 2) | "no cluster winds through the periodic box" | Accepted as the physical result once the structure had converged | Yes |
| qc_snapshots, pipeline image QC (attempt 1) | "largest-cluster Rg is 0.44 of the box edge; the structure is comparable to the cell, so percolation here is not trustworthy" | Recorded as a finite-size caveat (N=100). Not acted on, because raising N changes the requested system | Yes (as a caveat) |
| analyze_msd (attempt 1, agent re-check) | "diffusive (long-time log-log slope 1.12)"; interpretation "MSD is linear in time: particles diffuse freely, no arrest. D is valid." | Treated as suspect: slope above 1 on a non-stationary, aggregating trajectory. Rechecked on the converged run | Yes |
| run_gelation_pipeline / verify_run (attempt 2) | "VERDICT: not_gelled. the run is sound and no gel formed. This is a result, not an error: at these parameters the system stays fluid. Largest cluster holds 100% of particles at a bond cutoff of 2.1, not spanning the box. Dynamics are diffusive (log-log MSD slope 1.0793), D = 0.001187." | Accepted as the final result; stopped | Yes |
| verify_run, log stage (attempt 2) | "potential energy still falling at the last frame (7% of range over the fitted tail)" | Accepted as slow compaction of a complete single cluster (the structure check says "structure has plateaued"); does not affect percolation | Yes (judgement call) |

## Root cause (physical/numerical)
Numerically, nothing failed. kappa=10 lowers the peak Morse force to kappa*D0/2 = 10, which is 10% of f_contact. That makes the integrator safer, not less safe: zero overlaps, temperature held at 1.00x kT, and every health check passed. Physically, a smaller kappa gives a wider, softer Morse well (range about 1/kappa). The bonds are 20 kT deep, so they do not break, but they are soft and tangentially unconstrained. The aggregate can rearrange and compact instead of freezing into a ramified, space-spanning network. Within 2000 time units all 100 particles join one compact cluster (mean coordination 6.24) that does not wind through the periodic box, and its particles keep moving (D = 0.001187 vs a single-particle Stokes value of about kT/(6*pi*eta*R) = 0.0053). That is a dense, fluid-like aggregate (phase separation), not a gel. This is my interpretation of the tool evidence; the verdict set has no separate "phase separated" label, so it falls under not_gelled. Caveat: at N=100 the cluster Rg is 0.44 of the box edge, so QC itself says percolation claims are not trustworthy at this size.

## Requested vs final parameters
| Parameter | Requested | Final (attempt 2) |
|---|---|---|
| N, R, phi | 100, 1, 0.1 | same |
| kT, gelation_D0_kT | 0.1, 20 | same |
| kappa | 10 | 10 |
| r_c, dt, f_contact | 1, 0.001, 100 | same |
| gamma, eta, seed, device | 4.5, 1, 50, cpu | same |
| equilibration_steps | 500000 | 500000 |
| gelation_steps | 500000 | **2000000** (only change: convergence check) |

The attempt-1 run, at exactly the requested parameters, gave the same verdict (not_gelled), so the requested run itself is also reported.

## Is the final result physically meaningful?
Yes, with the finite-size caveat. The run is sound: zero overlaps, finite coordinates, T holding, the negative control dispersed ("well dispersed; largest cluster 4.0%"), and the structure plateaued. **Final verdict: not_gelled.** kappa=10 at D0=20 kT and phi=0.1 gives a single compact aggregate with ongoing diffusion, not a percolating arrested gel. A firm statement about percolation would need N>=1000 and several seeds, as QC suggests.

## Budget
- Simulation attempts: 2 of 4
- Wall time: about 3 minutes (session start 11:38:20 to report writing at about 11:41; pipeline times about 30 s and 75 s)
- Tokens/turns (ESTIMATE): about 75,000 input tokens (mostly tool output), about 6,000 output tokens, 12 LLM turns
