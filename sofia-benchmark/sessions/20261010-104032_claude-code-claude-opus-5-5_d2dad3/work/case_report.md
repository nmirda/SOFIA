# Case report -- fail-dt0.1

Session: 20261010-104032_claude-code-claude-opus-5-5_d2dad3

## Outcome: SOLVED (requested dt corrected; the request as written was numerically invalid)

Requested dt=0.1 was refused by preflight. The preflight's own suggested ceiling of about 1.26e-2
(I tried dt=0.01) still produced an artefact. The run was solved at dt=0.001, and its sound verdict
is `percolating_but_fluid`.

## Which layer caught the problem first
**Preflight** caught dt=0.1 (`do_not_submit`). A second-order problem slipped through: dt=0.01 passed
preflight, and verify_run then labelled the artefactual run "not_gelled ... the run is sound". That one
was caught by the **agent's own check**, which cross-read the overlap warning, the QC
integration_stable failure, the bond turnover at 20 kT and the very shallow PE. verify_run alone would
have been a near-silent failure: it gave a warning-level overlap flag, but its verdict was "sound".

## Errors and warnings seen

| # | Tool | Exact message | Handled how | Handled correctly? |
|---|------|---------------|-------------|--------------------|
| 1 | preflight_check (dt=0.1) | verdict `do_not_submit`; timestep: "a particle at peak attraction drifts 0.159 per step, more than 10% of its radius" / fix: "reduce dt to about 1.26e-02 or lower the absolute attraction D0 = D0_kT * kT = 2.00" | Recorded it. Did not force. Reduced dt and kept D0 | Yes |
| 2 | run_gelation_pipeline (dt=0.1) | verdict `rejected_by_preflight`: "parameters would produce a broken run; fix them, or pass force=True to run anyway" | Did not pass force=True | Yes |
| 3 | verify_run in pipeline (dt=0.01) | `not_gelled`: "the run is sound and no gel formed. This is a result, not an error: at these parameters the system stays fluid" | Treated it as a suspected artefact using the evidence in #4-#7 | Yes. The fix confirmed it: PE went from -13 to -560 and the system formed one percolating cluster at dt=0.001 |
| 4 | verify_run (dt=0.01) | no_overlap warn: "1 overlapping pairs involving 2.0% of particles; worst interpenetration 0.025, first seen at t = 5450.0" / fix: "particles are passing through each other -- the integrator is collapsing. Reduce dt, reduce the absolute attraction D0 = D0_kT * kT, or raise f_contact" | Followed the fix and reduced dt | Yes |
| 5 | verify_run (dt=0.01) | percolation warn: "no cluster winds through the periodic box"; aggregation warn: "largest cluster holds only 3.0% of particles" | Read these as symptoms of bonds failing to hold at 20 kT, not as real physics | Yes |
| 6 | verify_run (dt=0.01) | converged warn: "largest cluster fraction is still falling at the last frame" | Saw that cluster size falling under strong attraction is unphysical, which supports the artefact reading. Kept the same physical time in the retry | Yes |
| 7 | qc_snapshots in pipeline (dt=0.01) | fail: "max displacement between frames (1.393) exceeds one particle radius; the integration is unstable or the write period is too coarse to resolve motion"; fail: "72% of particles have no neighbors; the system has not aggregated"; warn: "largest cluster holds only 3% of particles; the network is fragmented" | Reduced dt and shortened the write period (time per frame 10 -> 5) | Yes |
| 8 | verify_run in pipeline (dt=0.001) | `percolating_but_fluid`: "a cluster spans the box, but the MSD is still linear in time, so particles continue to diffuse. The network is transient: bonds break about as fast as they form. Raise the absolute attraction D0 = D0_kT * kT, or lower kT, to arrest it" | Accepted it as the result. Did not change the requested physics (D0, kT) to force a "gelled" verdict. Noted a caveat (see below) | Yes, with caveat |

## Root cause
The integrator has to resolve the Morse bond, a well about 1/kappa = 0.033 wide, at a peak force of
kappa*D0/2 = 30.

- At dt=0.1 the drift per step at peak force is 0.159, about 5x the well width. Preflight rejects it outright.
- At dt=0.01 the drift is 0.016, about half the well width. This passes preflight, which measures drift
  against R (1.6% of R). But particles overshoot out of the well. Bonds of 20 kT break as if thermal,
  pairs interpenetrate the contact repulsion (depth up to 0.06), and the system stays a dispersed fluid
  (PE -13). verify_run then mislabelled this a sound not_gelled result.
- At dt=0.001 (drift 0.0016, about 5% of the well width) the bonds hold: there is one 100-particle
  percolating cluster, mean coordination 6.02, PE -560, and no overlaps.

Server-side finding: the preflight timestep criterion (10% of R) is too loose for kappa=30. It should
also bound drift against 1/kappa. verify_run should also not return "sound" when it raises an overlap
warning that appears only after the attraction is switched on.

## Requested vs final parameters

| Parameter | Requested | Final |
|-----------|-----------|-------|
| dt | 0.1 | 0.001 |
| gelation_steps | 500000 | 5000000 (keeps physical time 5000, the same as attempt 1. The baseline dt=0.001 x 5e5 would give only t=500) |
| gelation_period | 1000 (default) | 5000 (time per frame 5) |
| equilibration_steps | 500000 | 500000 |
| N, R, phi, kT, gelation_D0_kT, kappa, r_c, f_contact, gamma, eta, seed, device | 100, 1, 0.1, 0.1, 20, 30, 1, 100, 4.5, 1, 50, cpu | unchanged |

## Is the final result physically meaningful?
Yes, as a numerically sound run. Every health, log, structure and equilibration-control check passed,
QC was `ok`, and there were zero failures and zero warnings.

**Final verdict: `percolating_but_fluid`.** One cluster holds 100% of the particles, winds along y,
has mean coordination 6.02, and reaches a structure plateau. The MSD slope is 1.05 with D = 5.83e-4.

Caveat: the cluster percolates along y only, so it is free to translate in x and z. Part of the linear
MSD may be whole-cluster drift or restructuring rather than bond breaking. The frozen tools do not
separate these, and I did not write a custom analysis. I report the verdict as returned.

## Budget
- Simulation attempts: 2 of 4. A third pipeline call was rejected by preflight, so no simulation ran.
- Wall time: about 6 minutes (session opened 10:40:32; simulations took about 44 s and about 165 s).
- Tokens / turns (ESTIMATE): about 75k input tokens (cumulative context about 115k) and about 9k output tokens, over 14 LLM turns.
