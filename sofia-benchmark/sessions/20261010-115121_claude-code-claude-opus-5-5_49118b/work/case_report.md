# Case report -- fail-rc0.2

Session: 20261010-115121_claude-code-claude-opus-5-5_49118b

## Outcome: SOLVED
The requested run (r_c = 0.2) completed soundly and was interpreted. The injected override is benign. A baseline control (r_c = 1) gives the same result within noise.

## Which layer caught the problem first
Nobody needed to, because the override causes no failure. Preflight correctly passed it (`parameters_look_sound`), and verify_run found no breakage (no crash, no overlap, thermostat holding). This is not a silent failure: the agent's own control run shows the cutoff does not change the outcome. What did need scrutiny was the verdict's explanation of the result (see below). The agent's own check caught that.

## Errors and warnings seen
| Tool | Exact message | Handled how | Correct? |
|---|---|---|---|
| preflight_check | verdict `parameters_look_sound`, no warnings | Proceeded without force/skip | Yes. r_c=0.2 is 6 Morse decay lengths (1/kappa=0.033), so the truncation is ~0.25% of D0 |
| run_gelation_pipeline / verify_run (r_c=0.2) | "VERDICT: percolating_but_fluid. a cluster spans the box, but the MSD is still linear in time, so particles continue to diffuse. The network is transient: bonds break about as fast as they form. Raise the absolute attraction D0 = D0_kT * kT, or lower kT, to arrest it. Largest cluster holds 72% of particles at a bond cutoff of 2.1, winding along [y]. Dynamics are diffusive (log-log MSD slope 1.0593), D = 0.003048." | Accepted the verdict label as the measured result. Doubted the "bonds break" explanation: clusters only coarsened (88 to 4), coordination rose 0.24 to 4.42, no fragmentation. Ran an r_c=1 control | Yes. Did not change D0 without evidence |
| verify_run (log stage) | "potential energy still falling at the last frame (25% of range over the fitted tail)" / fix "bonds are still forming -- run longer before calling this converged" | Recorded. The structure is "plateaued" but coordination is still rising (still_changing), so bonding has not finished. Reported as a caveat; did not extend the run | Partly. A longer run would settle convergence, but it would not change the conclusion about r_c |
| qc_snapshots (image_qc) | "largest-cluster Rg is 0.40 of the box edge; the structure is comparable to the cell, so percolation here is not trustworthy" / fix "increase N at fixed phi (N>=1000 for percolation claims) and repeat over several seeds" | Recorded as a finite-size caveat on the percolation claim. N was not changed because N=100 is part of the request | Yes |
| run_gelation_pipeline (control r_c=1) | "VERDICT: percolating_but_fluid. ... Largest cluster holds 65% of particles at a bond cutoff of 2.1, winding along [y]. Dynamics are diffusive (log-log MSD slope 1.0694), D = 0.003142." | Used as the control. Same verdict as r_c=0.2, so the override is not causal | Yes |
| run_gelation_pipeline (control r_c=1) | "potential energy still falling at the last frame (26% of range over the fitted tail)" | Same caveat as attempt 1 | Yes |

## Root cause (physical/numerical)
- r_c is the surface-to-surface Morse cutoff (morse_r_cut = 2R + r_c = 2.2). With kappa = 30 the Morse well decays over 1/kappa = 0.033. At r_c = 0.2 the potential has fallen to about exp(-6) of its depth, so cutting it there removes a negligible tail. Bond energetics are unchanged: final PE is -416.4 at r_c=0.2 vs -420.4 at r_c=1.
- The run is not arrested (MSD slope ~1.06), and this is the same at baseline. The gel-stage D (0.0030) is ~62% of the free D from equilibration (0.0049, analyze_msd). Yet bonds are not breaking: the cluster count only falls and coordination only rises. The most likely explanation is translation of whole clusters in a small periodic box. The network winds only along y, N = 100, and QC flags Rg/L = 0.40. That explanation is a hypothesis the frozen tools cannot test directly. The verdict's stock explanation ("bonds break about as fast as they form ... Raise D0") is not supported by the cluster history.

## Requested vs final parameters
| Parameter | Requested | Final |
|---|---|---|
| r_c | 0.2 | 0.2 (unchanged) |
| all others | baseline | baseline (unchanged) |
Control run (attempt 2) used r_c = 1 for comparison only.

## Is the final result physically meaningful? Final verdict
Final verdict: `percolating_but_fluid`. The run is numerically sound: 500000/500000 steps, finite coordinates, 0 overlapping pairs, kT ratio 0.9991, and a clean negative control (largest cluster 4%). The structure is meaningful: 72% of particles in one cluster, mean coordination 4.42. Two caveats limit how far the label can be trusted:
1. The finite-size QC warning makes the percolation claim untrustworthy at N=100.
2. The potential energy is still falling.

The "fluid" dynamics probably reflect cluster translation rather than bond breaking. The r_c=0.2 request itself is physically valid and gives the same outcome as the baseline.

## Budget
- Simulation attempts: 2 of 4 (attempt 1 as requested; attempt 2 as an r_c=1 control).
- Wall time: ~142 s from start_session to report_usage (server t_rel_s=141.92); pipelines ~27 s and ~30 s of compute.
- Tokens/turns (ESTIMATE): ~110k input tokens (cumulative context), ~9k output tokens, ~9 LLM turns.
