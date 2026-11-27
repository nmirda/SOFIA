# Attempt log -- task fail-dt2

Session: 20261010-103816_claude-code-claude-opus-5-5_c8b9c8

## Pre-attempt: preflight_check (dt=2, as requested)

Parameters: N=100, R=1, phi=0.1, kT=0.1, D0_kT=20, kappa=30, r_c=1, dt=2, f_contact=100, eta=1, steps=500000, period=1000

Verdict: `do_not_submit` (status `fail`)

Failing check (word for word):
- timestep: "a particle at peak attraction drifts 3.183 per step, more than 10% of its radius"
  - fix: "reduce dt to about 1.26e-02 or lower the absolute attraction D0 = D0_kT * kT = 2.00"
  - value: 3.1831

All other checks passed: integrator_stability "peak Morse force is 30% of f_contact"; attraction_strength "D0 = 2.00 (20.0 kT)"; box_size "cutoff 3.00 against box 16.12 (ratio 0.19)"; packing_fraction "phi = 0.1"; system_size "N = 100"; frame_count "501 frames expected".
Derived: physical_time 1000000.0, peak_drift_per_step 3.1831.

## Attempt 1 -- run_gelation_pipeline with dt=2 (requested parameters, force=False, skip_preflight=False)

Parameters: N=100, R=1, phi=0.1, kT=0.1, gelation_D0_kT=20, kappa=30, r_c=1, dt=2, f_contact=100, gamma=4.5, eta=1, seed=50, device=cpu, equilibration_steps=500000, gelation_steps=500000

Tool calls: run_gelation_pipeline

Result: `"verdict": "rejected_by_preflight"`, `"explanation": "parameters would produce a broken run; fix them, or pass force=True to run anyway"`. No simulation was executed (no GSD written). Same timestep failure as above.

Diagnosis: dt=2 is ~2000x the baseline timestep. At the peak Morse force (kappa*D0/2 = 30) the overdamped drift per step is 3.18 length units, i.e. >3 particle radii per step; particles would jump straight through each other and through the contact-force barrier, so the integrator would be unstable (collapse/NaN). This is a numerical error, not a physical regime choice. Forcing it would only produce a broken trajectory, so I did NOT pass force=True.

Change: dt 2 -> 0.001 (the baseline value). Why: preflight's own limit is dt <= ~1.26e-2; 0.001 is 12.6x below that, is the validated baseline, and keeps the attraction (D0=20 kT), i.e. the physics actually requested, untouched. I chose to change dt rather than D0 because the timestep is the injected fault and D0 sets the physics. Step counts kept at 500000 each (physical time per stage becomes 500 instead of 1e6; the dt=2 physical time was never attainable with a stable integrator).

## Attempt 2 -- run_gelation_pipeline with dt=0.001

Pre-check: preflight_check verdict `parameters_look_sound`; timestep: "peak drift per step is 0.0016 (0.2% of R)".

Parameters: as attempt 1 but dt=0.001.

Tool calls: preflight_check, run_gelation_pipeline (which internally ran init, equilibration, gelation, verify_run with Equilibrium.gsd as negative control, render, qc_snapshots).

Verdict text (exact): "VERDICT: percolating_but_fluid. a cluster spans the box, but the MSD is still linear in time, so particles continue to diffuse. The network is transient: bonds break about as fast as they form. Raise the absolute attraction D0 = D0_kT * kT, or lower kT, to arrest it. Largest cluster holds 65% of particles at a bond cutoff of 2.1, winding along [y]. Dynamics are diffusive (log-log MSD slope 1.0694), D = 0.003142."

Warning (exact): potential_energy: "potential energy still falling at the last frame (26% of range over the fitted tail)"; fix: "bonds are still forming -- run longer before calling this converged".

Health/integrity: "501 frames present", "reached 500000/500000 steps", "all sampled coordinates finite", "N = 100 throughout", "all sampled coordinates wrapped in box". Thermostat: "holding at 1.00x the requested kT". Overlap: "no overlaps; closest surface gap -0.018". Negative control: "no overlaps; closest surface gap 0.010", "well dispersed; largest cluster 4.0%". Image QC: status ok, 0 fail, 0 warn ("max displacement 0.457", "kT within 5% of target").

Diagnosis: run is numerically sound (no crash, no collapse, no overlaps, finite coordinates, kT held, equilibration clean). The verdict is a physical RESULT at the requested physics, not a numerical error. Not retried: the injected fault (dt) is fixed, and percolating_but_fluid / the still-falling PE are physical findings at these parameters; changing D0/kT or step counts would change the requested experiment rather than fix a bug.

Change: none. Stopped after 2 attempts (1 rejected by preflight without running, 1 full simulation).
