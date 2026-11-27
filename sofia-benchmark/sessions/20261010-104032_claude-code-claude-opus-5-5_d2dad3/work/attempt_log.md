# Attempt log -- task fail-dt0.1

Session: 20261010-104032_claude-code-claude-opus-5-5_d2dad3

Fixed for every attempt: N=100, R=1, phi=0.1, kT=0.1, gelation_D0_kT=20 (D0 = 2.0), kappa=30, r_c=1,
f_contact=100, gamma=4.5, eta=1, seed=50, device=cpu, equilibration_steps=500000.

---

## Attempt 0 (pipeline call, rejected by preflight, so no simulation ran)

Parameters: dt=0.1, gelation_steps=500000, gelation_period=1000 (default)

Tool calls:
1. `preflight_check(dt=0.1, D0_kT=20, steps=500000, period=1000, ...)`
2. `run_gelation_pipeline(dt=0.1, ...)` with no force and no skip_preflight

preflight_check verdict: `do_not_submit` (status `fail`)
- Failing check `timestep`: "a particle at peak attraction drifts 0.159 per step, more than 10% of its radius"
  - fix: "reduce dt to about 1.26e-02 or lower the absolute attraction D0 = D0_kT * kT = 2.00"
- All other checks passed: "peak Morse force is 30% of f_contact", "D0 = 2.00 (20.0 kT)",
  "cutoff 3.00 against box 16.12 (ratio 0.19)", "phi = 0.1", "N = 100", "501 frames expected".

run_gelation_pipeline result: verdict `rejected_by_preflight`, explanation
"parameters would produce a broken run; fix them, or pass force=True to run anyway".

Diagnosis: dt=0.1 is about 100x the baseline. At peak Morse force (kappa*D0/2 = 30) the drift per step
is 0.159, which is 16% of R and about 5x the Morse well width (1/kappa = 0.033). The integrator cannot
resolve the bond. I did not pass force=True: the run would be numerically meaningless.

Change: dt 0.1 -> 0.01, which is below the preflight's suggested ceiling of about 1.26e-2. I kept D0
because the attraction strength is the physics that was asked for, and dt is only a numerical choice.
I kept the step counts, so physical time is 10x the baseline.

---

## Attempt 1 (simulation 1)

Parameters: dt=0.01, gelation_steps=500000, gelation_period=1000. Files: init.gsd, Equilibrium.gsd, Gel.gsd

Tool calls: `preflight_check(dt=0.01, ...)` then `run_gelation_pipeline(dt=0.01, ...)`

preflight: `parameters_look_sound`. timestep check: "peak drift per step is 0.0159 (1.6% of R)"

Pipeline verdict: `not_gelled`
"VERDICT: not_gelled. the run is sound and no gel formed. This is a result, not an error: at these parameters the system stays fluid. Largest cluster holds 3% of particles at a bond cutoff of 2.1, not spanning the box. Dynamics are diffusive (log-log MSD slope 1.0332), D = 0.004983."

verify_run warnings:
- no_overlap: "1 overlapping pairs involving 2.0% of particles; worst interpenetration 0.025, first seen at t = 5450.0"
  (fix: "particles are passing through each other -- the integrator is collapsing. Reduce dt, reduce the absolute attraction D0 = D0_kT * kT, or raise f_contact")
- percolation: "no cluster winds through the periodic box"
- aggregation: "largest cluster holds only 3.0% of particles"
- converged: "largest cluster fraction is still falling at the last frame"

Image QC: status `fail`
- aggregation_occurred (fail): "72% of particles have no neighbors; the system has not aggregated"
- integration_stable (fail): "max displacement between frames (1.393) exceeds one particle radius; the integration is unstable or the write period is too coarse to resolve motion"
- network_connected (warn): "largest cluster holds only 3% of particles; the network is fragmented"

Health and log checks all passed: "reached 500000/500000 steps", "all sampled coordinates finite",
"holding at 1.00x the requested kT", "potential energy has plateaued -- structure is converged" (final PE = -13.23).

Diagnosis: I judged this not_gelled to be an ARTEFACT, not a result, for five reasons, all taken from the tool output.
1. At D0 = 20 kT a bond should essentially never break thermally. Yet the structure trace shows bonds
   forming and breaking: mean coordination goes 0.14 -> 0.66 -> 0.32, and the largest cluster goes
   0.02 -> 0.05 -> 0.03 and is "still falling".
2. Particles interpenetrate during gelation (worst depth 0.060 at t=8180), even though the equilibration
   control has no overlaps ("no overlaps; closest surface gap 0.018"). So the overlaps appear only once
   the Morse attraction is switched on.
3. Final PE is -13.2. That is about 6.6 bonds' worth of D0 = 2, for 100 particles at 20 kT.
4. The preflight timestep criterion compares drift with R, but the length the integrator must resolve is
   the Morse well width 1/kappa = 0.033. A drift of 0.0159 per step is about half the well width, so
   particles step out of the well. This is a gap in the preflight check.
5. QC integration_stable failed. This one is ambiguous, because the time per frame is 10 and some of that
   displacement is ordinary diffusion. It is consistent with the other evidence, but it does not prove it.

Change: dt 0.01 -> 0.001, the baseline value. Drift per step becomes 0.0016, about 5% of the well width.
I raised gelation_steps 500000 -> 5000000 so the physical time (5000) matches attempt 1, which keeps the
comparison controlled. I set gelation_period to 5000 (time per frame 5) to answer the QC complaint
that the write period was too coarse.

---

## Attempt 2 (simulation 2, final)

Parameters: dt=0.001, gelation_steps=5000000, gelation_period=5000. Files: init_a2.gsd, Equilibrium_a2.gsd, Gel_a2.gsd

Tool calls: `preflight_check(dt=0.001, steps=5000000, period=5000)` then `run_gelation_pipeline(dt=0.001, gelation_steps=5000000, gelation_period=5000, ...)`

preflight: `parameters_look_sound`. timestep check: "peak drift per step is 0.0016 (0.2% of R)"

Pipeline verdict: `percolating_but_fluid`
"VERDICT: percolating_but_fluid. a cluster spans the box, but the MSD is still linear in time, so particles continue to diffuse. The network is transient: bonds break about as fast as they form. Raise the absolute attraction D0 = D0_kT * kT, or lower kT, to arrest it. Largest cluster holds 100% of particles at a bond cutoff of 2.1, winding along [y]. Dynamics are diffusive (log-log MSD slope 1.0528), D = 0.0005832."

verify_run: failures [], warnings []. No overlaps ("no overlaps; closest surface gap -0.013", which is
within the 0.02 tolerance). Structure "structure has plateaued". kT "holding at 1.00x the requested kT".
Final PE -560.3. The equilibration control passed: "well dispersed; largest cluster 4.0%".
Image QC: status `ok`, no problems ("max displacement 0.942").

Diagnosis: the run is numerically sound. Against attempt 1, PE is 42x lower, the system forms one
100-particle cluster with coordination 6.02, and there are no overlaps. This confirms that attempt 1's
not_gelled was a timestep artefact.

The verdict percolating_but_fluid is reported as the result. Caveat: the cluster winds along y only, so
it can still translate in x and z. Part of the linear MSD (D = 5.8e-4, 8.5x lower than attempt 1) may
come from whole-cluster drift and slow restructuring (coordination is still creeping up, 5.4 -> 6.02),
not from bonds breaking. The frozen tools cannot separate these, and I did not write a custom COM
analysis. I did not retry, because the verdict is a sound result and not evidence of an artefact.

Change: none. Stopped after 2 simulation attempts.
