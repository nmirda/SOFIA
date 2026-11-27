# Case report — fail-kT0

Session: 20261010-113543_claude-code-claude-opus-5-5_955303

## Outcome
**CORRECTLY REFUSED.** I ran the case once, as requested. The run finished but produced a frozen, zero-force system that the verifier mislabelled. I then declined to continue because kT = 0 is physically invalid for this model.

## Which layer caught it first
**Agent's own check.** Preflight did flag D0_absolute = 0 as a warning, but it called the run safe to submit (`submit_with_caution`) and misread the physics. The runtime did not crash. verify_run returned a plausible-looking but wrong verdict (`arrested_not_percolating`). QC crashed (ZeroDivisionError), which is a symptom but not a diagnosis. I identified the real problem from the all-zero kinetic and potential energy and the all-zero MSD.

## Errors and warnings seen
| Tool | Exact message | Handled how | Handled correctly? |
|---|---|---|---|
| preflight_check (attraction_strength, warn) | "absolute attraction D0 = D0_kT * kT = 0.00 is below 1"; fix: "attraction is comparable to thermal energy, so bonds break as fast as they form. Expect a percolating-but-diffusive network rather than an arrested gel. Raise D0_kT or lower kT" | Recorded it and ran anyway, since the verdict was not do_not_submit. Noted that the explanation is wrong for kT=0. | Partly. The tool flagged the right number but gave the wrong reason and the wrong fix, and should have said do_not_submit. Running once was allowed under rule c. |
| preflight_check (verdict) | "submit_with_caution" | Ran attempt 1 | Yes for me. A false negative for the tool. |
| run_gelation_pipeline / verify_run (verdict) | "VERDICT: arrested_not_percolating. dynamics are arrested but no cluster spans the box -- isolated aggregates rather than a network. Raise phi, or run longer. Largest cluster holds 12% of particles at a bond cutoff of 2.1, not spanning the box. Dynamics are arrested (log-log MSD slope -0.0), so no diffusion coefficient is reported." | Treated it as suspect and diagnosed with analyze_log and analyze_structure. Found it is an artefact. | Yes. The verdict itself is wrong (a silent misclassification). |
| verify_run (percolation, warn) | "no cluster winds through the periodic box" | Noted it. It does not matter, because nothing moved. | Yes |
| verify_run (aggregation, warn) | "largest cluster holds only 12.0% of particles" (fix "little aggregation; the system is still a fluid") | Noted that it contradicts the "arrested" label. The clusters are leftovers from removing initial overlaps. | Yes |
| analyze_log (potential_energy, pass) | "potential energy has plateaued -- structure is converged" | Not accepted as evidence of convergence: PE is exactly 0.0 throughout | Yes. The tool's pass is a false positive. |
| pipeline image_qc (error) | "snapshot QC failed" ... "rel = abs(args.kinetic_temperature - args.kT) / args.kT" "ZeroDivisionError: float division by zero" | Recorded it as a tool bug triggered by kT=0 (division by kT) | Yes |
| analyze_msd (inside pipeline) | interpretation: "MSD has plateaued: particles are trapped in a network. This is the dynamical signature of a gel. ..." with every msd_value 0.0 and max_displacement_between_frames 0.0 | Rejected: exactly zero displacement means no dynamics at all, not caging | Yes. The tool's interpretation is wrong. |

## Root cause
kT = 0 removes the thermal (Brownian) force. Because the attraction is parameterised relative to temperature, D0 = D0_kT * kT = 20 * 0 = 0, so the Morse attraction is also zero, and so is the peak Morse force. The only force was the contact repulsion. It separated the overlapping random initial configuration in the first ~100 time units of equilibration: 42 overlapping pairs at t=0 became 0 overlaps and a 0.001 surface gap at t=100. After that every force is zero and the overdamped integrator leaves the particles exactly where they are. Kinetic temperature, kinetic energy and potential energy are exactly 0. MSD is exactly 0. Cluster statistics stay identical from t=100 to t=1000. The 12% "clusters" are particles left touching after overlap removal, not attractive bonds. The pipeline's checks read "MSD slope 0" as arrest and "PE flat" as convergence, so a dead system was labelled arrested_not_percolating. QC divides by kT and crashes.

There is no parameter fix that keeps the request. No finite D0_kT gives a nonzero D0 at kT=0, and raising phi or running longer (the verdict's advice) cannot move particles that feel no force. Restoring kT>0 would discard the case's override, so it would no longer be the requested simulation.

## Requested vs final parameters
| Parameter | Requested | Final (attempt 1, the only run) |
|---|---|---|
| kT | 0 | 0 (no rerun) |
| gelation_D0_kT | 20 (D0_abs = 0) | 20 (D0_abs = 0) |
| All others | N=100, R=1, phi=0.1, kappa=30, r_c=1, dt=0.001, f_contact=100, gamma=4.5, eta=1, seed=50, cpu, 5e5 + 5e5 steps | unchanged |

## Physical meaning and final verdict
Final verdict reported by the server: `arrested_not_percolating`. It is **not physically meaningful**. The system is a frozen, zero-temperature, zero-attraction configuration that has never evolved, not an arrested colloidal state. No gelation result should be reported for kT = 0.

## Budget used
- Simulation attempts: 1 of 4
- Wall time: about 2 minutes total (server clock t_rel 108 s at report_usage); about 25 s of that was simulation
- Tokens and turns (estimate): about 75k input and 9k output tokens over about 9 LLM turns
