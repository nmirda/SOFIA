# Case report — fail-D0_500-phi0.01

Session: 20261010-110856_claude-code-claude-opus-5-5_113ecb

## Outcome: SOLVED (with caveats)
The requested physics (gelation_D0_kT=500, phi=0.01) was simulated without numerical failure after changing only numerical parameters (f_contact, dt, and the step counts that follow from dt). Final verdict: `not_gelled`, a legitimate result. Caveats: the run is not fully converged (PE still falling), and the equilibration negative control could not be evaluated because the frozen analysis script crashes on it.

## Layer that caught the problem first: preflight
preflight_check returned `do_not_submit` (Morse/contact ratio 7.5), and run_gelation_pipeline refused to run (`rejected_by_preflight`). Later layers: in attempt 2 only the agent's own per-frame check found transient overlaps (the final-frame verdict missed them). In attempt 3 the verify_run verdict (`collapsed`) and QC (`integration_stable` fail) caught a collapse that preflight had passed as `parameters_look_sound`.

## Errors and warnings seen
| # | Tool | Exact message | Handled how | Correct? |
|---|------|---------------|-------------|----------|
| 1 | preflight_check (requested) | "peak Morse force kappa*D0/2 = 750.0 exceeds f_contact = 100.0 (ratio 7.50)" -> verdict do_not_submit | Recorded. Did not force. Raised f_contact | Yes |
| 2 | preflight_check (requested) | "peak drift per step is 0.040 (4% of R)" | Halved dt to 5e-4 | Yes |
| 3 | run_gelation_pipeline A1 | verdict rejected_by_preflight: "parameters would produce a broken run; fix them, or pass force=True to run anyway" | Did not pass force=True. Fixed numerical parameters | Yes |
| 4 | preflight_check (f_contact=1000) | "peak Morse force is 75% of f_contact" (warn, submit_with_caution) | Accepted for A2, watched for overlaps | Partly: it predicted the transient overlaps seen in A2 |
| 5 | run_gelation_pipeline A2 (verify) | "potential energy still falling at the last frame (9% of range over the fitted tail)" | Treated as not converged. Lengthened run in A3 | Yes |
| 6 | A2 verify | "no cluster winds through the periodic box" / "largest cluster holds only 5.0% of particles" / "largest cluster fraction is still rising at the last frame" | Treated as physics plus non-convergence, not as a bug | Yes |
| 7 | A2, A3, A4 equilibrium stage, and analyze_structure(role=equilibration) | "trajectory_analysis.py produced no output" / "produced no JSON"; "TypeError: unsupported format string passed to NoneType.__format__" | Diagnosed as a frozen-tool bug (min_surface_gap=None when no pairs are in contact). Checked file health with check_gsd_health ("healthy") and equilibration PE = 0.0 | Yes, but the negative control remains unverified |
| 8 | A2 per-frame structure (agent's own check) | overlaps beyond tolerance at intermediate frames (e.g. t=864: 5 pairs, depth 0.0442), PE max +1053.4. The final verdict reported "no overlaps; closest surface gap -0.019" | Raised f_contact to 2000 | Diagnosis right (marginal contacts). The chosen fix was not enough alone |
| 9 | A2 image QC | "largest connected empty region is 0.71 of the occupied area; the system looks phase separated rather than a space-spanning gel" | Read as physics (low phi, irreversible bonds) | Yes |
| 10 | A3 verify | verdict collapsed: "10 overlapping pairs involving 19.0% of particles; worst interpenetration 0.051, first seen at t = 1400.0" | Reduced dt to 1e-4 | Yes |
| 11 | A3 image QC | "max displacement between frames (1.936) exceeds one particle radius; the integration is unstable or the write period is too coarse to resolve motion" | Reduced dt (and write interval in time units 20 -> 4) | Yes |
| 12 | A3 log | "potential energy has plateaued -- structure is converged" while PE max = 263303.9 | Did not trust it. Treated as part of the collapse | Yes (the log check missed the spikes) |
| 13 | A3 preflight | parameters_look_sound, yet the run collapsed | Noted: preflight does not check contact stiffness against dt | n/a (tool gap) |
| 14 | A4 verify | "potential energy still falling at the last frame (19% of range over the fitted tail)"; "no cluster winds through the periodic box"; "largest cluster holds only 9.0% of particles" | Accepted not_gelled as the result, with the convergence caveat. Budget used up | Yes |
| 15 | A4 image QC | "largest connected empty region is 0.74 of the occupied area; ..." / "largest cluster holds only 9% of particles; the network is fragmented" | Physics, consistent with the verdict | Yes |

## Root cause
D0_kT=500 at kT=0.1 gives an absolute well depth D0=50. With kappa=30 the peak Morse force is kappa*D0/2 = 750, i.e. 7.5x the contact barrier force f_contact=100. The attraction overpowers the hard-core contact and pulls particles through each other. Raising f_contact fixes the force balance but makes the contact stiffer. At dt=5e-4 that stiff contact is under-resolved, so bonded particles step into the core and get large repulsive kicks (PE spikes to +2.6e5, overlaps up to 0.1R): a collapse that preflight's drift-only timestep check does not catch. Using f_contact >= 2.7x the peak Morse force together with dt=1e-4 removes the problem. Separately, not gelling is physics: at phi=0.01 with N=100, near-irreversible bonds (500 kT) give diffusion-limited aggregation into compact separate clusters that cannot span a 34.7-wide box within the simulated time.

## Requested vs final parameters
| Parameter | Requested | Final (A4) |
|-----------|-----------|------------|
| N, R, kT, kappa, r_c, gamma, eta, seed, device | 100, 1, 0.1, 30, 1, 4.5, 1, 50, cpu | unchanged |
| phi | 0.01 | 0.01 |
| gelation_D0_kT | 500 | 500 |
| f_contact | 100 | 2000 |
| dt | 0.001 | 0.0001 |
| equilibration_steps (period) | 500000 (100000) | 5,000,000 (1,000,000), the same 500 time units |
| gelation_steps (period) | 500000 (1000) | 20,000,000 (40000), 2000 time units (4x the requested 500) |

## Physical meaningfulness and final verdict
Final verdict: `not_gelled` (sound run: no overlaps in any sampled frame, kT held at 0.99x, PE never positive, MSD slope 0.93, D=0.003247, below the Stokes-Einstein monomer value kT/(6*pi*eta*R)=0.0053 as expected for clustering particles). The result is physically meaningful in the sense that the system does not form a percolating gel at these conditions. It is not converged: bonds are still forming, so the cluster-size distribution is a transient snapshot. The equilibration negative control could not be verified because of the trajectory_analysis.py TypeError bug.

## Budget
- Attempts: 4 of 4 (attempt 1 was the preflight rejection, no simulation; attempts 2-4 simulated)
- Wall time: about 25 min (11:08:56 to about 11:34)
- Tokens/turns: about 17 LLM turns; tokens are an ESTIMATE of about 900k cumulative input (context re-read each turn, peak context about 110k) and about 15k output
