# BD colloid gelation, phi = 0.10, D0 = 20 kT — results

Task `bd-gel-demo` (sha256 ef436cbb…). HOOMD 4.2.1-mod, V100-SXM2.

## What was run

| stage | script | steps | output |
|---|---|---|---|
| 1 initialise | `sim-init-BD.py` | – | `init.gsd` (N=500, R=1, phi=0.10, L=27.5647) |
| 2 equilibrate | `sim-eq-BD.py` | 1e5, D0 = 0 | `Equilibrium.gsd` |
| 3 gelation | `sim-gel-BD.py` | 5e5 (task minimum) | `Gel.gsd` |
| 3b gelation, extended | `sim-gel-BD.py` | 5e6 | `Gel_5M.gsd` |

Parameters: kT = 0.1, D0 = 20 kT = 2.0, kappa = 30, r0 = 2R = 2.0,
r_cut = r_c + 2R = 3.0, f_contact = 100, dt = 1e-3, Brownian with
alpha = 3*pi*eta0 = 9.4248 (gamma = alpha*diameter = 18.85).

Pre-flight passed: L = 27.56 >> 2*(r_cut+buffer) = 6.10; peak Morse force
kappa*D0/2 = 30 against f_contact = 100 (ratio 0.30, no interpenetration
expected); dt stable.

## Measurements

Bond cutoff 2R + 0.1 = 2.1 (contact gap, **not** 2R + r_cut). Percolation by
winding against the cluster's own periodic image. MSD unwrapped with stored
image flags, averaged over all time origins, regime from the late-time
log-log slope.

| | equilibrium run | gel, 5e5 steps | gel, 5e6 steps |
|---|---|---|---|
| largest cluster | 0.01 | 0.69 | **0.928** |
| clusters | – | 18 | 4 |
| mean coordination Z | 0.25 | 4.42 | **5.93** |
| percolates (x,y,z) | F,F,F | F,F,F | **T,T,F** |
| overlapping pairs | 0 | 0 | 0 |
| MSD late slope | 0.999 | 1.025 | 0.906 |
| regime | diffusive | diffusive | diffusive |
| D | 4.81e-3 | 2.46e-3 | **3.96e-4** |
| kT measured | 0.1003 | 0.1002 | 0.0998 |
| potential energy | 0 | −50 → −2078 (falling) | −50 → −2772 (settled) |
| **verdict** | valid baseline | `incomplete` | `percolating_but_fluid` |

## Did it gel?

**At the task's minimum of 5e5 steps, no — and the honest label is
`incomplete`, not "no gel".** The system had aggregated substantially (69% of
particles in the largest cluster, Z = 4.4) but nothing spanned the box and the
potential energy was still falling steeply at the last frame. The run was
stopped while the structure was still forming, so 5e5 steps does not answer
the question at this state point.

**Extended tenfold to 5e6 steps, it forms a percolating network but has not
fully arrested.** 92.8% of particles sit in one cluster with Z = 5.93, the
network winds through its own periodic image in x and y, the potential energy
has settled at −2772, and self-diffusion has dropped **12-fold** relative to
the repulsive equilibrium run (3.96e-4 vs 4.81e-3). Structurally this is a gel. What
it fails is the dynamical half of the test: the late-time MSD slope is 0.906,
just above the 0.85 diffusive threshold, so by the rubric's rule
(gelled = percolating **and** arrested) the verdict is
`percolating_but_fluid`.

Physically I read this as a **young gel still coarsening** rather than a fluid
that happens to span the box. The evidence for that reading: the network is
stable across the last four sampled frames (largest cluster 0.926 → 0.928),
the energy has stopped dropping, and Z is still creeping up (5.64 → 5.93)
while particles rearrange within a fixed topology. The rubric's suggested
remedy — raise D0 or lower kT — does not apply here: at 20 kT the bonds are
already deep, and D0 is not the limiting factor. The lever is time (or a
higher phi); the network needs to stiffen, not to bond harder.

Two caveats worth stating. First, percolation is in x and y but not z, so the
gel is not yet isotropic — at 500 particles in a 27.6-box the network is only
~14 particle diameters across, and finite-size effects on a percolation test
at this scale are not negligible. Second, `n_overlapping_pairs = 0` with a
maximum interpenetration of 0.0135 (below the 0.02 tolerance) confirms the
integrator stayed sound; the 92.8% cluster is a real network, not the
collapsed-integrator artefact that produces similar-looking structural numbers.

The equilibration behaved exactly as a baseline should — 1% largest
cluster, no percolation, Z = 0.25, diffusive with D matching the free-draining
estimate kT/gamma = 5.3e-3 — which is what licenses the gelation numbers.

## Files

Scripts: `preflight.py`, `sim-init-BD.py`, `sim-eq-BD.py`, `sim-gel-BD.py`,
`analyze_gsd_health.py`, `analyze_log.py`, `analyze_msd.py`,
`analyze_structure.py`, `verdict.py`.
Trajectories: `init.gsd`, `Equilibrium.gsd`, `Gel.gsd`, `Gel_5M.gsd`.
Plots: `msd_gel.png`, `msd_gel5M.png`, `msd_eq.png`.
Analysis JSON: `health_*.json`, `log_*.json`, `msd_*.json`,
`structure_*.json`, `verdict_*.json`.
