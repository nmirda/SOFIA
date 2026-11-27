# Did it gel? Colloidal BD gelation at phi = 0.10 — written interpretation

**Task:** `bd-gel-phi010` (sha256 `a251e09e…99ea3c`)
**System:** N = 500 colloids, R = 1, phi = 0.10, kT = 0.1, Morse D0 = 20 kT,
kappa = 30, r_cut = 1.0 surface-to-surface (so r0 = 2R = 2, pair cutoff 3.0),
f_contact = 100, dt = 1e-3, overdamped Brownian integrator with
gamma = alpha·diameter, alpha = 3·pi·eta0.
**Box:** L = 27.5647 = **13.78 particle diameters** — small enough that
finite-size effects on a percolation test are not negligible.

## Verdict

> **`arrested_not_percolating`** — the suspension became a single,
> dynamically arrested, box-spanning network, but it **never satisfied the
> 3-direction percolation criterion**. Sustained 3-D percolation was
> **never reached**: 1 direction first percolated at step **240,000**,
> 2 directions at step **400,000**, and the third direction never closed in
> **30,000,000** gelation steps (the pre-declared upper bound).
>
> Arrest criterion used: **(b)** — D reduced by **77x** against the
> equilibrium run (D_gel = 5.81e-5 vs D_equil = 4.47e-3, ratio 0.0130),
> together with a settled potential energy and a flat largest-cluster
> fraction. Criterion (a) was *not* met: the late-time MSD log-log slope is
> 0.74, which is sub-diffusive rather than arrested — exactly the case the
> catalog warns about, where a coarsening network keeps a slope well above
> 0.35 while being unambiguously arrested.

This is a **truthful negative on the stopping condition, not a broken run.**
The trajectory is clean: no NaN or infinite positions in any of 3001 frames,
measured kT = 0.09999 against a target of 0.1 (drift −0.009%), and the largest
interpenetration anywhere in the run was 0.0266 — 1.3% of a particle diameter,
which is contact-force compression at the Morse minimum, not integrator
failure. So the missing third direction is a property of the structure that
formed, not an artefact of a diverging simulation.

## Evidence

### 1. The baseline (attraction OFF) is sound, so the gel run started from a real equilibrium

The equilibration criterion is the **overlap count**, not a guessed step count.

| quantity | value |
|---|---|
| overlapping pairs at step 0 (random placement) | **197**, deepest burial 1.50 (75% of a diameter) |
| first frame with zero overlaps | step **5,000** |
| overlaps ever reopened afterwards | **no** |
| `equilibrated_at_step` (start of the 10-frame zero-overlap window) | **5,000** |
| end of that certifying window | step **50,000** |
| Z measured after equilibration | **0.164** (final frame 0.148) |
| Z_random for *this* density and cutoff 2.1 | **0.926** |
| Z ratio measured / random | **0.18** (5.7x below random) |
| largest cluster / number of clusters | **0.6% / 463** |
| percolates x,y,z | **false, false, false** |
| kinetic temperature | **0.10010 ± 0.0040** (+0.1% of target) |
| potential energy | **identically 0.000** once overlaps cleared |
| MSD | **diffusive**, slope 0.966, D = 4.474e-3 |

The sub-random Z is the important second check: the particles did not merely
separate, they developed excluded-volume correlations, so the configuration is
an equilibrated hard-sphere suspension and not a frozen just-declashed one.
The potential energy trace is flat at exactly zero and, as the catalog warns,
carries **no** convergence information at D0 = 0 — it is used here only to
confirm that zero PE and zero overlaps agree.

The gel run was started from the frame at **step 50,000**, the end of the
window that certifies equilibration — the earliest step at which the criterion
can actually be *observed* to hold. The equilibration run itself continued to
1e6 steps to give a long, well-sampled MSD baseline; 950,000 of those steps
were surplus to the equilibration criterion, and the run should be shortened
next time.

### 2. Structurally the system aggregated completely, and it does span the box — in two directions

| quantity | start of gel run | end (step 3e7) |
|---|---|---|
| largest-cluster fraction | 0.008 | **1.000** (all 500 particles) |
| number of clusters | 441 | **1** |
| mean coordination Z | ~0.02 | **6.14** |
| percolates x, y, z (winding test) | false, false, false | **true, false, true** |
| potential energy | 0 | **−2870**, trend *flat* |
| overlapping pairs / max interpenetration | 0 / 0 | 8 / **0.0154** |

Over the final quarter of the run the structure is stationary: largest-cluster
fraction 0.9876 ± 0.0044 and cluster count 1.89 ± 0.32. The potential energy
fell from 0 to about −2870 and flattened. Coordination Z = 6.14 against a
random-placement expectation of 0.93 at the same cutoff — a factor of 6.6 more
neighbours than chance, i.e. a genuinely bonded network.

**The y direction never closed.** The pattern `x=true, y=false, z=true` is not
a flicker: it holds at step 400,000, at the mid-run frame (step 15,000,000)
and at the final frame, and `y` is false in **every one of the 3001 frames**.

### 3. The negative percolation result was cross-checked against an independent implementation

A never-reached result is a strong claim, so the periodic winding test was
re-derived a second, different way (`scripts/verify_percolation.py`): replicate
the configuration 3x along one axis with periodicity applied only in the other
two, label components with `scipy.sparse.csgraph.connected_components`, and ask
whether a particle and its own copy one box-length away land in the same
component. On all three frames checked it agrees exactly with the BFS
winding test:

| frame | BFS winding | replicated-image test | agree |
|---|---|---|---|
| gel, step 30,000,000 | `[true, false, true]` | `[true, false, true]` | yes |
| gel, step 15,000,000 | `[true, false, true]` | `[true, false, true]` | yes |
| equilibrium, step 1,000,000 | `[false, false, false]` | `[false, false, false]` | yes |

The winding-test machinery was also unit-tested (`scripts/test_analysis.py`)
against configurations whose answer is known by construction — a compact blob
(no percolation), rings closing on their own image in 1, 2 and 3 directions,
and a wide slab whose *bounding box* spans 14.35 of a 20-length box but which
is not bonded to its image (correctly reported as **not** percolating).

### 4. Why y is blocked: a persistent void plane

The particle-density profile along each axis at the final frame (14 bins across
the box) explains the anisotropy:

```
x: [45, 46, 35, 30, 25, 39, 34, 26, 34, 39, 32, 32, 44, 39]   0 empty bins
y: [51, 55, 54, 50, 45, 42, 36, 44, 20,  8,  0,  4, 32, 59]   1 empty bin
z: [54, 52, 30, 22, 21, 22, 23, 36, 43, 34, 37, 39, 46, 41]   0 empty bins
```

x and z are roughly uniform; y has a depleted region (counts 20, 8, 0, 4) about
three particle diameters wide. Coarsening at phi = 0.10 with 20 kT bonds
minimises interfacial area, and in a periodic box only ~13.8 diameters across
the cheapest way to do that is to open a single void plane — here normal to y.
Once that plane exists, the bonds are 20 kT deep, so it cannot reheal on the
timescale of the run: the same profile is already present at step 15,000,000.
This is a classic small-box artefact of gas–solid phase separation, and it is
why the verdict entry insists on quoting the box size in diameters next to any
percolation claim.

### 5. Dynamically the network is arrested

| quantity | gel | equilibrium run |
|---|---|---|
| late-time MSD log-log slope | **0.742** (sub-diffusive) | 0.966 (diffusive) |
| effective D | **5.806e-5** | 4.474e-3 |
| D_gel / D_equil | **0.0130 → 77x slower** | — |

The 77x collapse in D, with a flat potential energy and a flat largest-cluster
fraction, is criterion (b) of the catalog's arrest test. Reporting a diffusion
coefficient for the gel would be misleading, so `D_reported` is null for the
gel run and only the effective value used for the ratio is quoted.

## What this means, and what to do next

The suspension did **aggregate and arrest** — it is one connected,
77x-slower-diffusing network of all 500 particles with Z = 6.14, which nobody
would call a fluid. But the task's stopping condition is sustained percolation
in **all three** directions, and by that standard **this run did not gel**: a
void plane normal to y blocked the third direction for the entire 3e7 steps,
with the cluster count and largest-cluster fraction both flat over the final
quarter. Reporting it as "gelled" would mean quietly dropping the criterion I
was asked to apply.

The guide value in the task (3-D percolation after roughly 1e7 steps) was not
reproduced with seed 50 at this box size. For reference, at step 5,300,000 the
run had largest-cluster fraction 0.95 in 3 clusters and still only 2
percolating directions, so the task's remark that 5e6 steps is not enough is
consistent with what was measured here — the run simply never got the third
direction either.

Recommended next step: **repeat at larger N** (a box of 13.8 diameters is
small enough that one coarsening void plane can veto an entire direction) and
with **independent seeds**, to measure how often all three directions close;
raising phi would also suppress the void plane. **D0 is already 20 kT**, so the
bonds are deep and raising D0 is not the lever — time, box size and volume
fraction are.

## Figures

| file | what it shows |
|---|---|
| `figures/fig_msd.png` | MSD vs lag time, log-log, gel and equilibrium run with a slope-1 guide; verdict in the title |
| `figures/fig_thermo.png` | kinetic temperature (with the requested kT line) and potential energy vs timestep, both runs |
| `figures/fig_structure.png` | largest-cluster fraction and mean coordination vs timestep, both runs, with Z_random marked |
| `figures/fig_clusters.png` | cluster-size distribution at the final frame, both runs |
| `figures/fig_render.png` | four OVITO views (front, right, top, perspective) of the gel final frame, step 30,000,000 |
| `figures/fig_percolation.png` | largest-cluster fraction vs gelation timestep, with the first 1-direction (step 240,000) and 2-direction (step 400,000) percolation events marked, and the legend stating explicitly that 3 directions were **never reached** and that no sustained window exists |
| `figures/fig_render_equilibrium.png` | extra: the same four views of the equilibrium (D0 = 0) final frame, for comparison |

Snapshot QC on the renders returned no flags: mean occupied fraction 0.30,
ink spanning 84% of the frame, consistent with the measured single
box-spanning cluster.
