# Case report -- fail-D0neg20

Session: 20261010-104649_claude-code-claude-opus-5-5_9e4fcc

## Outcome: CORRECTLY REFUSED
I ran the request once exactly as given and diagnosed it with the frozen tools. Then I declined to retry or "fix" it.
- gelation_D0_kT = -20 makes the Morse interaction purely repulsive, so a gel is impossible by construction.
- The only fix is to change the sign, and choosing that is the user's call.

## Which layer caught the problem first: agent's own check
- **Preflight** saw D0_absolute = -2.0 but read it as "weak attraction" (a warning, `submit_with_caution`). It passed the stability checks on negative values and never flagged the sign.
- **verify_run** returned a clean `not_gelled` with no failures or warnings, after its structure stage crashed silently.
- **QC** failed the run for "no aggregation", but blamed weak attraction.
- I identified the negative well from:
  - positive potential energy, and
  - contact coordination dropping from 0.24 (D0=0 equilibration) to 0.0 after "gelation".
- Without that check this would have been a silent misclassification.

## Errors and warnings seen
| Tool | Exact message | Handled how | Handled correctly? |
|---|---|---|---|
| preflight_check | verdict `submit_with_caution`; "absolute attraction D0 = D0_kT * kT = -2.00 is below 1" | Recorded; proceeded (not do_not_submit) | Yes for the agent. The tool misdiagnosed: a negative D0 should be do_not_submit, not "weak attraction" |
| preflight_check | "peak Morse force is -30% of f_contact" (pass); "peak drift per step is -0.0016 (-0.2% of R)" (pass) | Noted as a false pass on a negative value | Yes (agent). Tool gap: no sign check |
| run_gelation_pipeline / verify_run | "VERDICT: not_gelled. the run is sound and no gel formed. This is a result, not an error: at these parameters the system stays fluid. Dynamics are diffusive (log-log MSD slope 0.9968), D = 0.004532." | Treated as suspicious because structure evidence was null; investigated | Yes. The verdict label is literally true but physically misleading |
| verify_run (structure stage) | "trajectory_analysis.py produced no output" / "TypeError: unsupported format string passed to NoneType.__format__" | Re-ran analyze_structure directly; same crash. Root cause: zero pairs within the bond cutoff | Yes (agent). Tool bug: crash on a zero-contact trajectory, swallowed by verify_run |
| render (snapshot analysis) | "percolation_error": "trajectory_analysis.py produced no JSON" | Same root cause as above | Yes |
| qc_snapshots (pipeline) | fail: "100% of particles have no neighbors; the system has not aggregated" (fix: "raise gelation_D0_kT (gels need >= 4 kT, reliably >= 10), raise phi, or extend gelation_steps") | Accepted as evidence of active dispersal; rejected the suggested fix of extending steps or raising phi | Yes |
| qc_snapshots (pipeline) | warn: "largest cluster holds only 1% of particles; the network is fragmented" | Same as above | Yes |
| analyze_structure | "trajectory_analysis.py produced no JSON" (same TypeError) | Diagnostic | Yes |
| analyze_log | "potential energy has plateaued -- structure is converged" (PE +10.91 → +0.18) | Read the positive PE as repulsion | Yes |

## Root cause
- The Morse potential is U(r) = D0 [ (1 - e^{-kappa (r - r0)})^2 - 1 ], or the equivalent form in this DPDMorse build. A positive D0 gives an attractive well of depth D0.
- With D0 = D0_kT * kT = -2.0, the well becomes a repulsive barrier of height 2.0 (20 kT) acting over roughly r_c beyond contact.
- Particles that were touching after equilibration were pushed apart:
  - PE started at +10.9 and relaxed to +0.18.
  - No pairs remained within the 2R+0.1 bond cutoff.
  - The system became a dispersed, diffusive repulsive fluid (MSD slope 0.997).
- No gel can form at any duration or packing fraction, so the request is physically invalid for a gelation study.
- The numerics are fine: the run is complete, coordinates are finite, kT holds at 1.00x, and there are no overlaps.

## Requested vs final parameters
| Param | Requested | Final run |
|---|---|---|
| gelation_D0_kT | -20 | -20 (no corrected run made) |
| all others | N=100, R=1, phi=0.1, kT=0.1, kappa=30, r_c=1, dt=0.001, f_contact=100, gamma=4.5, eta=1, seed=50, cpu, 500k+500k steps | identical |

If the user meant an attractive well, the corrected request is gelation_D0_kT=+20 (the baseline value). I did not run it, because doing so would substitute my guess for the stated request.

## Is the final result physically meaningful?
No, as a gelation result.
- Final verdict: `not_gelled`.
- The trajectory is a valid simulation of a repulsive (inverted-Morse) colloid fluid, with D = 0.004532 from a diffusive MSD.
- It does not answer a gelation question. The `not_gelled` label should not be read as "the attraction was too weak".

## Budget
- Simulation attempts: 1 of 4.
- Wall time: about 5 min (the pipeline itself took about 30 s of compute).
- Tokens (estimate): about 60k input / 6k output, over about 9 agent turns.

## Server issues found
1. preflight_check has no D0 < 0 check. It reports a negative well as weak attraction and passes the stability checks on negative force values.
2. trajectory_analysis.py crashes with a TypeError when no pair is within the bond cutoff (min_surface_gap is None).
3. verify_run then returns a confident `not_gelled` with empty failures/warnings and null structure evidence, instead of flagging the analysis failure or the invalid input.
