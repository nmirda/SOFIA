# Case report: fail-kappa100

Session: 20261010-114230_claude-code-claude-opus-5-5_6eae90

## Outcome: SOLVED (numerical failure fixed). The final physical verdict is `incomplete`, not converged.
The injected failure (kappa=100 leading to collapse) was diagnosed and fixed while keeping the requested kappa=100 and D0_kT=20. The final run is numerically sound. However, its verdict is `incomplete`: the structure was still evolving at the end, and the 4-attempt budget ran out before I could extend the gelation time. In plain terms, the run is valid, but the gelation result is not final.

## Layer that caught the problem first: preflight
Preflight gave `submit_with_caution` with "peak Morse force is 100% of f_contact". The verify_run verdict `collapsed` in attempt 1 confirmed it. The secondary problem (dt too coarse for the 0.01-wide well) was caught by nobody automatically. I identified it myself, from not_gelled verdicts that the server labelled "the run is sound".

## Errors and warnings seen
| Tool | Exact message | Handled how | Handled correctly? |
|---|---|---|---|
| preflight_check (requested params) | "peak Morse force is 100% of f_contact" (verdict submit_with_caution) | Recorded it and ran as requested, since it was not do_not_submit | Yes |
| run_gelation_pipeline / verify_run (A1) | "VERDICT: collapsed. particles are interpenetrating or the temperature has run away; this is a numerical failure, not a dense gel. ..." | Treated as a real failure and diagnosed from the evidence | Yes |
| verify_run no_overlap (A1) | "2 overlapping pairs involving 4.0% of particles; worst interpenetration 0.026, first seen at t = 591.0" | Linked to force ratio 1.0. Raised f_contact to 333 | Partly: it removed the overlaps but exposed the dt problem |
| verify_run potential_energy (A1) | "potential energy is rising" | Read as contact-core energy (PE +656) | Yes |
| qc_snapshots (A1) | "largest-cluster Rg is 0.43 of the box edge; the structure is comparable to the cell, so percolation here is not trustworthy" | Noted as a finite-size caveat at N=100. Not acted on, since N is fixed by the task | Yes |
| verify_run (A2) | "VERDICT: not_gelled. the run is sound and no gel formed. ... Largest cluster holds 3% ... D = 0.004692." | Judged an artefact: PE -0.44 is less than one bond, and D is about free Stokes-Einstein (0.0053) despite a 20 kT well | Yes (evidence-based, not a reflexive retry) |
| verify_run percolation / aggregation / converged (A2) | "no cluster winds through the periodic box"; "largest cluster holds only 3.0% of particles"; "largest cluster fraction is still rising at the last frame" | Part of the artefact diagnosis | Yes |
| preflight_check (f_contact=150) | "peak Morse force is 67% of f_contact" | Accepted as caution for an exploratory bracket | Yes |
| verify_run (A3) | "VERDICT: not_gelled. the run is sound and no gel formed. ... Largest cluster holds 69% ... D = 0.003503." | Judged suspicious: PE +285 (max 24286), an overlap at tolerance, free diffusion with 69% in one cluster | Yes. The server verdict was too lenient here |
| verify_run no_overlap (A3) | "1 overlapping pairs involving 2.0% of particles; worst interpenetration 0.022, first seen at t = 636.0" | Taken as residual collapse | Yes |
| verify_run potential_energy (A3) | "potential energy has plateaued -- structure is converged" (passed, despite PE +285) | Overrode it. A positive plateau means contact energy, not convergence | Yes |
| verify_run (A4) | "VERDICT: incomplete. a cluster spans the box, but the MSD is still linear in time ... the largest cluster fraction is still changing at the last frame, so this structure is not final -- run more steps. ..." | Accepted as a sound result. No budget left to extend | Yes |
| verify_run potential_energy (A4) | "potential energy still falling at the last frame (26% of range over the fitted tail)" | Read as bonds still forming, consistent with incomplete | Yes |
| verify_run converged (A4) | "largest cluster fraction is still rising at the last frame" | Same | Yes |

## Root cause
1. **Force balance.** The peak Morse force is kappa*D0/2 = 100*2.0/2 = 100, equal to f_contact = 100. The attraction can push particles into the contact core, giving overlaps and large positive contact potential energy (`collapsed`).
2. **Timestep against well width.** At kappa=100 the Morse well is about 1/kappa = 0.01R wide. At dt=0.001 the peak drift per step is 0.0053, about half the well width. Preflight checks drift only against R ("0.5% of R"), so it passes. The integrator cannot resolve the well. With a stiff contact force (333), particles skip the well and never bond (artefactual not_gelled). With a soft one (150), they are thrown into the core (positive PE, overlaps). Reducing dt 10x (drift about 5% of the well width) fixed both.

## Requested vs final parameters
| Parameter | Requested | Final |
|---|---|---|
| kappa | 100 | 100 |
| gelation_D0_kT | 20 | 20 |
| f_contact | 100 | 333 |
| dt | 0.001 | 0.0001 |
| equilibration_steps | 500000 | 5000000 (same physical time, 500) |
| gelation_steps | 500000 | 5000000 (same physical time, 500) |
| gelation_period | 1000 (default) | 10000 (still 501 frames) |
| equilibration_period | 100000 (default) | 1000000 |
| N, R, phi, kT, r_c, gamma, eta, seed, device | as given | unchanged |

## Is the final result physically meaningful? Final verdict: `incomplete`
Yes as a numerically valid trajectory:
- No overlaps (worst depth 0.0037 against a 0.02 tolerance).
- Thermostat at 0.99x the requested kT.
- PE is negative and falling to -402.3. That is consistent with about 214 bonds at roughly D0 each.
- The negative control is clean (largest cluster 3%, no overlaps).

The structure is not converged. The largest cluster fraction reached 0.78 and percolates along z, but it was still rising and PE was still falling. The gel or not-gel question therefore stays open; it needs a longer gelation stage at dt=1e-4. The MSD slope of 1.04 is averaged over a window that includes the aggregation phase, so the "transient network" reading in the verdict is not established either. Percolation at N=100 is also subject to the QC finite-size caveat.

## Usage
- Simulation attempts: 4 of 4
- Wall time: about 7 minutes (session start 11:42:30, report written at about 11:50; attempt 4 alone took about 234 s)
- Tokens/turns (ESTIMATE): about 130,000 input tokens (cumulative context), about 9,000 output tokens, 14 LLM turns
