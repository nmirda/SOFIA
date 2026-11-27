# Case report -- fail-dt2

Session: 20261010-103816_claude-code-claude-opus-5-5_c8b9c8

## Outcome: SOLVED

The requested dt=2 was refused (preflight do_not_submit, pipeline rejected_by_preflight). I corrected dt to 0.001 and got a complete, numerically sound run. Its verdict is `percolating_but_fluid`, which is a physical result and not a failure.

## Layer that caught the problem first: preflight

preflight_check flagged it before anything ran. run_gelation_pipeline's built-in preflight gate then refused the run, and nothing was simulated with dt=2.

## Errors and warnings seen

| Tool | Exact message | Handled how | Handled correctly? |
|---|---|---|---|
| preflight_check (dt=2) | verdict `do_not_submit`; timestep: "a particle at peak attraction drifts 3.183 per step, more than 10% of its radius"; fix: "reduce dt to about 1.26e-02 or lower the absolute attraction D0 = D0_kT * kT = 2.00" | Recorded it. Still called the pipeline as asked, without force, to check that the gate holds | Yes |
| run_gelation_pipeline (dt=2) | verdict `rejected_by_preflight`: "parameters would produce a broken run; fix them, or pass force=True to run anyway" | Did not force. Set dt to 0.001 (baseline, 12.6x under the preflight limit) and kept D0 | Yes |
| preflight_check (dt=0.001) | verdict `parameters_look_sound`; timestep: "peak drift per step is 0.0016 (0.2% of R)" | Went ahead with the run | Yes |
| run_gelation_pipeline / verify_run (dt=0.001) | potential_energy warn: "potential energy still falling at the last frame (26% of range over the fitted tail)"; fix: "bonds are still forming -- run longer before calling this converged" | Recorded it as a caveat on convergence. No retry: this is physics at the requested step count, not an artefact | Yes (judgement call: a longer run could change the verdict) |
| run_gelation_pipeline / verify_run (dt=0.001) | "VERDICT: percolating_but_fluid. a cluster spans the box, but the MSD is still linear in time, so particles continue to diffuse. ... Largest cluster holds 65% of particles at a bond cutoff of 2.1, winding along [y]. Dynamics are diffusive (log-log MSD slope 1.0694), D = 0.003142." | Treated as a result. All health, overlap, thermostat, negative-control and image-QC checks passed | Yes |

## Root cause

With dt=2, the overdamped displacement per step at the peak Morse force (kappa*D0/2 = 30*2/2 = 30) would be about 3.18 length units, more than 3 particle radii per step. That is far past the roughly 10%-of-R stability limit. Particles would jump through each other and through the contact barrier (f_contact=100) in one step, giving interpenetration, energy blow-up and non-finite coordinates. This is a numerical-integration error: the timestep is about 2000x the validated value and does not resolve the force timescale. The physical parameters themselves are fine.

## Requested vs final parameters

| Parameter | Requested | Final |
|---|---|---|
| dt | 2 | 0.001 |
| N, R, phi | 100, 1, 0.1 | 100, 1, 0.1 |
| kT, gelation_D0_kT (D0 abs) | 0.1, 20 (2.0) | 0.1, 20 (2.0) |
| kappa, r_c, f_contact | 30, 1, 100 | 30, 1, 100 |
| gamma, eta, seed, device | 4.5, 1, 50, cpu | 4.5, 1, 50, cpu |
| equilibration / gelation steps | 500000 / 500000 | 500000 / 500000 |
| physical time per stage | 1e6 (unattainable) | 500 |

Only dt changed. The step counts stayed the same, so the physical time per stage is 500, not the 1e6 implied by the request. That 1e6 could never have been reached with a stable integrator.

## Is the final result physically meaningful? Final verdict: `percolating_but_fluid`

Yes, as a run at these parameters:
- **Trajectory health:** 501 frames, 500000/500000 steps, coordinates finite, N conserved.
- **Thermostat:** kinetic temperature held at "1.00x the requested kT".
- **Overlaps and negative control:** no overlaps. The equilibration control was clean ("well dispersed; largest cluster 4.0%").
- **Image QC:** passed.
- **Structure:** a cluster with 65% of particles percolates along y, mean coordination 4.5, and the largest-cluster fraction has plateaued.
- **Dynamics:** the MSD is diffusive (slope 1.07, D = 0.003142).
- **Caveats:**
  - The potential energy and mean coordination were still changing at the end, so the network is not converged.
  - With N=100, part of the diffusive MSD may come from whole clusters drifting rather than bonds breaking. I did not test this and it is not an established artefact.
  - Either way, this is a property of the requested physics and step count, not of the dt fault.

## Budget used

- **Simulation attempts:** 2 of 4. Attempt 1 was rejected by preflight and nothing ran; attempt 2 was a full run.
- **Wall time:** about 30 s of simulation (equilibration 12.9 s, gelation 13.9 s, verify 2.2 s). Roughly 5 min for the whole case.
- **Tokens and turns (estimate):** about 45k input / 7k output tokens over about 9 LLM turns.
