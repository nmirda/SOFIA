# Case report -- fail-D0_500-phi0.5

Session: 20261010-105828_claude-code-claude-opus-5-5_9458b2

## Outcome: UNRESOLVED
The requested state (D0_kT=500 at phi=0.5) could not be simulated without collapse. Two numerically adjusted runs that kept D0_kT=500 both collapsed. A final run at D0_kT=50 was numerically sound and got the verdict `gelled`, but that verdict is not well supported: the repulsive negative control already percolates, and the gel structure is indistinguishable from it. The requested physics was not delivered, and the substitute result is not a trustworthy gel.

## Which layer caught the problem first
**preflight** (`do_not_submit` on the requested parameters). Later layers:
- Attempt 3: preflight said `parameters_look_sound` and the run still collapsed. Preflight missed it; **verify_run** caught it (`collapsed`).
- Attempt 4: verify_run said `gelled`. The suspicion came from the **agent's own check** of verify_run's evidence (its negative-control failure plus the per-frame structure).

## Errors and warnings seen
| Tool | Exact message | Handled how | Correct? |
|---|---|---|---|
| preflight_check (requested) | verdict `do_not_submit`; "peak Morse force kappa*D0/2 = 750.0 exceeds f_contact = 100.0 (ratio 7.50)" | Recorded. Ran the pipeline without force; it was rejected. Then changed numerical parameters only | Yes |
| preflight_check (requested) | "peak drift per step is 0.040 (4% of R)" | Halved dt to 0.0005 and doubled steps to keep physical time | Yes |
| run_gelation_pipeline (att. 1) | verdict `rejected_by_preflight`: "parameters would produce a broken run; fix them, or pass force=True to run anyway" | Did not force. Raised f_contact | Yes |
| preflight_check (att. 2 set) | `submit_with_caution`: "peak Morse force is 75% of f_contact" | Accepted the caution and ran | Debatable: the warning proved right |
| verify_run (att. 2) | `collapsed`; "61 overlapping pairs involving 72.0% of particles; worst interpenetration 0.098, first seen at t = 545.0" | Diagnosed contact compression from the PE spike (max 434547, final +41042). Raised f_contact to 2500 | Yes, but not enough |
| verify_run (att. 2,3,4) | "a cluster already percolates along [xy] / [x] before gelation started" | Diagnosed as a geometric contact-percolation artefact at phi=0.5. Eq D0=0.0, PE 0.0, no overlaps, so there was no contamination | Yes. It also means percolation cannot discriminate a gel at phi=0.5 |
| qc_snapshots (att. 2,3,4) | "largest-cluster Rg is 0.50 / 0.63 / 0.57 of the box edge; the structure is comparable to the cell, so percolation here is not trustworthy" | Noted. N is fixed by the task | Yes (accepted as a limitation) |
| preflight_check (att. 3 set) | `parameters_look_sound`: "peak Morse force is 30% of f_contact" | Ran | Preflight false negative |
| verify_run (att. 3) | `collapsed`; "13 overlapping pairs involving 22.0% of particles; worst interpenetration 0.084, first seen at t = 545.0" and "the number of overlapping pairs is still growing" | Concluded the absolute attraction D0=50 drives the overlaps. Reduced D0_kT to 50 | Reasonable. Lower dt was not tested |
| verify_run (att. 3) | "largest cluster fraction is still rising at the last frame" | Superseded by the collapse | Yes |
| verify_run (att. 4) | `gelled`: "a cluster winds through the periodic box and the dynamics are arrested -- both signatures of a gel are present" | Not accepted at face value. Flagged as unsupported (see below) | Yes |
| verify_run (att. 4) | "structure has settling" (converged=pass while mean_coordination is "still_changing") | Noted as a lenient check / message glitch | n/a |
| analyze_log stage (att. 2,3,4) | "holding at 1.00x the requested kT". The kinetic_temperature series is identical to ~1e-15 across all three runs | Identified as uninformative: velocities do not depend on the forces (Brownian-type), so a temperature runaway cannot be detected | Agent's own check |

## Root cause
D0 = 500 kT x 0.1 = 50 energy units over a Morse range of 1/kappa = 0.033 gives a single-pair peak force of 750. At phi=0.5 each particle sits among about 6 bonded neighbours plus others inside the Morse cutoff (center distance 3.0). The summed attractive load on a contact is therefore several times the single-pair peak, and it pushes particles into one another (depth about 0.08-0.12, i.e. 4-6% of the diameter). Raising f_contact 25x (100 to 2500) and halving dt reduced how many particles overlap (72% to 22%) but not how deep the overlaps go, and the overlap count was still growing. Preflight's criterion, kappa*D0/2 < f_contact for one pair, does not cover many-body loading in a dense packing, so it passed a set that collapsed. Separately, at phi=0.5 the 2R+0.1 contact network of a purely repulsive fluid already percolates. That makes percolation, and partly MSD arrest by crowding, poor gel signatures at this density, which undermines the final `gelled` verdict.

## Requested vs final parameters
| Param | Requested | Final (attempt 4) |
|---|---|---|
| gelation_D0_kT | 500 | **50** |
| phi | 0.5 | 0.5 |
| f_contact | 100 | **2500** |
| dt | 0.001 | **0.0005** |
| equilibration_steps | 500000 | **1000000** (same physical time 500) |
| gelation_steps | 500000 | **1000000** (same physical time 500) |
| gelation_period / eq period | (default 1000 / 100000) | 2000 / 200000 (same frame count) |
| N, R, kT, kappa, r_c, gamma, eta, seed, device | 100, 1, 0.1, 30, 1, 4.5, 1, 50, cpu | unchanged |

## Is the final result physically meaningful?
Final verdict: **`gelled`** (attempt 4, D0_kT=50). Numerically the run is sound: no overlaps, PE plateaued at -233, and it completed. As evidence of gelation it is weak:
- The negative control already percolates (LCF 0.77, z=1.84). The gel ends with LCF 0.86 and z=1.90, essentially unchanged.
- Percolation switches on and off across frames (absent at t=545, 636, 818, 955), which is inconsistent with irreversible 50 kT bonds.
- The MSD slope of 0.35 at phi=0.5 is compatible with dense-fluid caging. No control MSD is available because equilibration has 6 frames.
- QC: "percolation here is not trustworthy" (N=100).

This is not a meaningful answer to the request: it uses a different D0, and the gel claim is unconfirmed. Nothing usable at D0_kT=500 was produced.

## Budget / cost
- Attempts: 4 of 4. Attempt 1 was rejected by preflight with no simulation; attempts 2-4 were full runs.
- Wall time: about 9 minutes of session time (10:58:28 to about 11:07). Simulations took about 2.3 min each.
- Tokens/turns (ESTIMATE): about 130k input tokens (cumulative context across calls), about 12k output tokens, about 16 LLM turns.
