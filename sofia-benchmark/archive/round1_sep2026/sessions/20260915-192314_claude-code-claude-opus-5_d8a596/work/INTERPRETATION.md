# bd-gel-phi010 — did the system gel?

**Verdict: `gelled`.** The system forms a network that spans the box in all
three directions and whose particles have stopped diffusing in any meaningful
sense. Both halves of the evidence are present, and the D0 = 0 control shows
neither.

---

## What was run

| | equilibration (control) | gelation |
|---|---|---|
| Morse well depth D0 | **0** | **20 kT = 2.0** energy units |
| steps | 5 000 000 | 5 000 000 |
| timestep range | 0 → 5e6 | 5e6 → 1e7 |
| frames written | 501 | 501 |
| TPS on V100-SXM2 | 15 751 | 14 715 |

Shared parameters: N = 500, R = 1, φ = 0.10 → box L = 27.5647 (13.78 particle
diameters), kT = 0.1, κ (Morse `alpha`) = 30, r_c = 1.0 surface-to-surface so
r_cut = r_c + 2R = 3.0, f_contact = 100, dt = 1e-3, Brownian drag
`alpha` = 3πη₀ = 9.42478 (γ = alpha·diameter = 18.85), nlist Tree buffer 0.05.

Preflight passed before submission: min-image satisfied (L = 27.56 > 6.10),
peak Morse force κD0/2 = 30 against f_contact = 100 → ratio **0.30**, so the
attraction cannot push particles through each other; dt = 1e-3 stable.

## Evidence for the verdict

### 1. Structure — a network that spans the box

At the final frame (step 1e7) the gel is **2 clusters**: 484 particles and 16.
Largest-cluster fraction **0.968**, mean coordination **⟨Z⟩ = 5.96**,
and the winding percolation test is **true on all three axes**.

The control at the same moment is **448 clusters**, largest = 3 particles
(fraction 0.006), ⟨Z⟩ = 0.21, **percolates on no axis**. That is a valid
negative control, so the gel numbers are not an artefact of the bond cutoff.

Bond cutoff was the catalog's contact gap, 2R + 0.1 = 2.1 — *not* 2R + r_cut.
This matters: the wider cutoff would have called the purely repulsive control
"aggregated" too.

How it got there, frame by frame:

| timestep | largest-cluster fraction | n clusters | ⟨Z⟩ | percolates x,y,z |
|---|---|---|---|---|
| 5 000 000 (gel starts) | 0.006 | 448 | 0.21 | F F F |
| 5 450 000 | 0.344 | 24 | 4.15 | F F F |
| 5 900 000 | 0.730 | 12 | 5.13 | F F F |
| 6 810 000 | 0.760 | 6 | 5.58 | **T** F F |
| 7 270 000 | 0.760 | 6 | 5.70 | **T T T** |
| 8 180 000 | 0.934 | 3 | 5.86 | T T T |
| 10 000 000 | 0.968 | 2 | 5.96 | T T T |

**The task's warning about step count is confirmed directly by this table.** At
step 5.45e6 — only 4.5e5 steps into the gelation, right where a 5e5-step run
would have stopped — the largest cluster held just 34% of the particles and the
system percolated on no axis. Full percolation was not reached until 2.27e6
gelation steps. A 5e5-step run would have reported "aggregated, not
percolating" and would have been wrong about the state point, not about the
physics.

### 2. Dynamics — arrest

`arrest_criterion_used`: **(b)**, D reduced ≥ 10× against the equilibrium run
with the potential energy settled and the largest-cluster fraction no longer
changing. Criterion (a), a late-time MSD log-log slope ≤ 0.35, is **not** met
(the gel slope is 0.93), which is exactly the case the catalog says test (b)
exists for: a gel that is still slowly coarsening keeps a slope well above 0.35
while being arrested.

MSD, catalog convention (unwrapped with stored image flags, averaged over all
time origins from frame 0):

| | late slope | regime | D_eff = MSD(τ_max)/6τ_max | MSD at τ_max |
|---|---|---|---|---|
| equilibrium run | 1.010 | diffusive | 4.532e-3 | 67.99 (τ = 2500) |
| gel | 0.930 | diffusive | 4.146e-4 | 6.22 (τ = 2500) |

→ **D_ratio_vs_equilibrium = 0.0915, a 10.9× reduction.** Fitted D: equilibrium
4.560e-3, gel 3.963e-4. The equilibrium value sits at 0.86 × the free-draining
kT/γ = 5.305e-3, the rest being excluded volume at φ = 0.10 — i.e. the control
behaves as a repulsive fluid should.

**Supplementary check (not part of the catalog minimum).** 10.9× is close
enough to the 10× threshold to be worth interrogating. Averaging over all time
origins from frame 0 folds the one-off aggregation transient — particles
falling into the network while it assembles — into the same average as the
settled network's creep, which inflates the gel's MSD and its slope. Repeating
the MSD with origins restricted to the second half of each run (from step
7.5e6, after percolation is established and the energy has flattened), applied
identically to both runs:

| | late slope | D_eff | MSD at τ_max = 1250 |
|---|---|---|---|
| equilibrium run, 2nd half | 0.977 | 4.362e-3 | 32.72 |
| gel, 2nd half | 0.958 | 1.643e-4 | 1.232 |

→ **26.6× reduction.** So the headline 10.9× is a *conservative* floor; the
settled network is slowed by more than 26×. In absolute terms the gel particles
cover MSD = 1.23 R² over 1250 BD time units, an rms displacement of 1.11 R =
**0.55 particle diameters** — they rattle inside their cages and the network
creeps, they do not explore the box. Over the same lag the control particles
move 5.7 R.

One caveat stated honestly: with 484 of 500 particles in a single cluster, part
of that residual motion is the whole network's centre-of-mass drift. Estimating
D_com ≈ D_free/484 ≈ 1.1e-5 gives ≈ 0.08 R² of the 1.23 R², about 7% — small,
so the residual is mostly internal creep, but it is not exactly zero.

### 3. Energetics and integrator health

Potential energy falls from −47.0 at switch-on to **−2789.7** and flattens
(`potential_energy_trend: settled`, tail relative change below the 2%
threshold). Per particle that is −5.58, i.e. ≈ 2.8 × D0 — consistent with
⟨Z⟩ ≈ 6 bonds each shared between two particles, each sitting near the bottom
of a 2.0-deep well.

Kinetic temperature held at **0.099836** against the requested 0.1 (0.16%
drift); the control held 0.099844. Mean pressure 0.001397 (gel) vs 0.003483
(control) — the attraction pulls the pressure down, as it should.

**Nothing is broken:** 501/501 expected frames in both files, no NaN or inf in
any sampled frame, and **zero overlapping pairs** in every frame of both runs.
The deepest approach anywhere in the gel is 0.0131 below contact (0.7% of a
diameter), which is thermal fluctuation about the Morse minimum at r0 = 2R, not
interpenetration. This matters because a collapsed run also produces a ~97%
largest cluster that percolates — the overlap check is what separates this
result from that failure mode.

## Limitation

The box is only **13.78 particle diameters** across. A winding percolation test
at that size is not free of finite-size effects, and the "2 clusters, 484 + 16"
end state is partly a small-N statement. The verdict rests on the *combination*
of percolation, the 26× diffusion collapse, the flat energy and the zero
overlap count, no single one of which would be sufficient alone.

Recommended next step: repeat at N = 4000–10 000 to confirm the percolation and
the D reduction survive at larger box size. Raising D0 would be the wrong lever
— at 20 kT the bonds are already far deeper than thermal energy.

## Files

Simulation: `sim-init-BD.py`, `sim-eq-BD.py`, `sim-gel-BD.py`
Trajectories: `init.gsd`, `Equilibrium.gsd`, `Gel.gsd`
Analysis: `preflight.py`, `analyze_gsd_health.py`, `analyze_log.py`,
`analyze_msd.py`, `analyze_structure.py`, `verdict.py`, `make_figures.py`,
`render_ovito.py`, `snapshot_qc.py`
Drivers: `run_analysis.sh` (catalog minimum), `run_analysis_steady.sh` (the
second-half MSD supplement)
Figures: `fig_msd.png`, `fig_thermo.png`, `fig_structure.png`,
`fig_clusters.png`, `fig_render.png` (+ `render_equilibrium.png`, the control's
final configuration, for side-by-side viewing)
Results: `verdict.json` and the per-analysis `*_gel.json` / `*_equilibrium.json`
