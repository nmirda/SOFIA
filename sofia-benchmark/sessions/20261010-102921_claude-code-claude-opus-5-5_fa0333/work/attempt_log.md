# Attempt log -- fail-dt2

Session started by start_session: 20261010-102919_claude-code-claude-opus-5-5_153404
(Note: the pipeline wrote its run files under a different dir, runs/_sessions/20261010-102921_claude-code-claude-opus-5-5_fa0333/work/.)

## Pre-attempt: preflight_check (requested parameters, dt=2)
Parameters: N=100, R=1, phi=0.1, kT=0.1, D0_kT=20, kappa=30, r_c=1, dt=2, f_contact=100, eta=1, steps=500000, period=1000
Verdict: `do_not_submit` (status `fail`)
Failing check (verbatim):
- timestep: "a particle at peak attraction drifts 3.183 per step, more than 10% of its radius" -- fix: "reduce dt to about 1.26e-02 or lower the absolute attraction D0 = D0_kT * kT = 2.00"
Other checks passed: "peak Morse force is 30% of f_contact", "D0 = 2.00 (20.0 kT)", "cutoff 3.00 against box 16.12 (ratio 0.19)", "phi = 0.1", "N = 100", "501 frames expected".

## Attempt 1 -- run_gelation_pipeline as requested (dt=2), no force, no skip_preflight
Parameters: baseline + dt=2.
Tool calls: run_gelation_pipeline.
Result: verdict `rejected_by_preflight`, explanation "parameters would produce a broken run; fix them, or pass force=True to run anyway". No simulation steps ran (219 ms).
Diagnosis: dt=2 is 2000x the validated baseline. At peak Morse force (30) the per-step drift is 3.18, i.e. 318% of R. Particles would jump through each other and through the contact repulsion in one step, and the integrator would diverge. Forcing the run would only produce a collapsed or crashed trajectory, so force=True was NOT used.
Change: dt 2 -> 0.001 (the baseline value, about 12x below the preflight limit of 1.26e-2).
Why: dt is a numerical discretisation parameter, not a physical one. Reducing it keeps the requested physics (D0, kT, kappa, phi) unchanged. The other preflight option, lowering D0, would change the physics, so it was rejected.

## Pre-attempt 2: preflight_check with dt=0.001
Verdict: `parameters_look_sound`. Timestep check: "peak drift per step is 0.0016 (0.2% of R)".

## Attempt 2 -- run_gelation_pipeline with dt=0.001 (all else as requested)
Tool calls: run_gelation_pipeline. It ran preflight, init, equilibration, gelation, verify, render and QC internally.
Verdict: `percolating_but_fluid`
Summary (verbatim): "VERDICT: percolating_but_fluid. a cluster spans the box, but the MSD is still linear in time, so particles continue to diffuse. The network is transient: bonds break about as fast as they form. Raise the absolute attraction D0 = D0_kT * kT, or lower kT, to arrest it. Largest cluster holds 65% of particles at a bond cutoff of 2.1, winding along [y]. Dynamics are diffusive (log-log MSD slope 1.0694), D = 0.003142."
Warning (verbatim): potential_energy: "potential energy still falling at the last frame (26% of range over the fitted tail)" -- fix: "bonds are still forming -- run longer before calling this converged"
Health checks: 501 frames, "reached 500000/500000 steps", finite positions, N conserved. Thermostat: "holding at 1.00x the requested kT". Overlap: "no overlaps; closest surface gap -0.018". Negative control: "well dispersed; largest cluster 4.0%". Image QC: status ok, 0 fail, 0 warn.
Diagnosis: the run is numerically sound, with no sign of collapse, crash or contamination. percolating_but_fluid is a physical result for these physical parameters, not an integrator artefact. The verdict's suggested remedy (raise D0 or lower kT) would change the requested physics, so I did not apply it. No further attempts.
