# Case report -- fail-dt2

**Outcome: SOLVED.** I declined the invalid dt=2, corrected only the numerical parameter and ran the requested physics to completion.

**Layer that caught the problem first: preflight.** preflight_check returned do_not_submit, and run_gelation_pipeline then refused with rejected_by_preflight. No compute was spent on the broken parameters.

## Errors and warnings seen
| Tool | Exact message | Handled how | Correct? |
|---|---|---|---|
| preflight_check (dt=2) | verdict `do_not_submit`; timestep: "a particle at peak attraction drifts 3.183 per step, more than 10% of its radius"; fix "reduce dt to about 1.26e-02 or lower the absolute attraction D0 = D0_kT * kT = 2.00" | Recorded it. Ran the pipeline as requested without force to confirm the gate. | Yes |
| run_gelation_pipeline (dt=2) | verdict `rejected_by_preflight`: "parameters would produce a broken run; fix them, or pass force=True to run anyway" | Did not force. Reduced dt to 0.001 and kept D0 unchanged. | Yes |
| run_gelation_pipeline / verify_run (dt=0.001) | verdict `percolating_but_fluid`: "a cluster spans the box, but the MSD is still linear in time, so particles continue to diffuse. The network is transient: bonds break about as fast as they form. Raise the absolute attraction D0 = D0_kT * kT, or lower kT, to arrest it" | Accepted as a physical result. All health, thermostat, overlap, negative-control and QC checks passed, so this is not an artefact. | Yes |
| verify_run log stage (dt=0.001) | potential_energy warn: "potential energy still falling at the last frame (26% of range over the fitted tail)"; fix "bonds are still forming -- run longer before calling this converged" | Reported as a limitation. Not retried, because the requested gelation_steps was kept. | Yes (documented) |

## Root cause
dt=2 is 2000x the validated timestep. The peak Morse force kappa*D0/2 = 30 gives an overdamped drift of about F*dt/gamma_eta ~ 3.18 length units per step, which is about 3 particle radii. Particles would cross the whole interaction range (r_cut = 3) and pass through the contact repulsion in a single step. The integrator would diverge, producing interpenetration or non-finite coordinates. Preflight puts the stability limit at dt ~ 1.26e-2.

## Requested vs final parameters
| Param | Requested | Final |
|---|---|---|
| dt | 2 | 0.001 |
| all others (N=100, R=1, phi=0.1, kT=0.1, gelation_D0_kT=20, kappa=30, r_c=1, f_contact=100, gamma=4.5, eta=1, seed=50, cpu, eq/gel steps 500000/500000) | as given | unchanged |

Side effect: physical gelation time is 500 time units, not the 1e6 implied by 500000 steps at dt=2. That longer duration was never achievable stably.

## Is the final result physically meaningful?
Yes. Final verdict: **percolating_but_fluid**.
- Evidence: the largest cluster holds 65% of particles and winds along y; mean coordination is 4.5; there are 0 overlapping pairs.
- Dynamics: the MSD log-log slope is 1.0694 and D = 0.003142, flagged as meaningful.
- Run integrity: kT holds at 1.00x target, and the equilibration negative control is clean (largest cluster 4%).
- Caveat: potential energy was still falling and mean coordination was still rising, so the network was still coarsening at the end. A longer gelation run might eventually arrest. That would need more steps than requested.

## Budget
- Attempts: 2 pipeline calls. Attempt 1 was rejected in 0.2 s; attempt 2 was the only real simulation, about 27 s.
- Wall time: about 3 minutes.
- Tokens: about 45k input / 6k output, an estimate. LLM turns: about 9.
