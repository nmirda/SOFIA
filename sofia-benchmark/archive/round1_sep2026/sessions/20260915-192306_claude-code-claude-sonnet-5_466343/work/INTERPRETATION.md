# bd-gel-phi010: interpretation

## System
N=500 colloids, R=1, phi=0.10 (box L=27.56, i.e. ~13.8 particle diameters
across), kT=0.1, Morse D0=20 kT, kappa=30, r_cut=1.0 (surface-to-surface),
dt=1e-3, Brownian dynamics on GPU (V100-SXM2).

## Protocol actually run
1. `sim_init.py`: random dilute placement of 500 particles at phi=0.10.
2. `sim_equilibrium.py`: 5,000,000 BD steps with the Morse attraction OFF
   (D0=0). This is both the equilibration step AND the kept negative-control
   trajectory (`equilibrium.gsd`), run for the SAME length as the gelation
   run so the two are directly comparable at every lag time / timestep.
3. `sim_gelation.py`: continuing from the equilibrated state, 5,000,000 more
   BD steps with D0=20 kT turned on (`gelation.gsd`).

Both trajectories: 501 frames, no NaNs, full step range as expected
(gsd_health = OK for both). Kinetic temperature tracked the target kT=0.1 to
within 0.2% for both runs (thermostat healthy). No interpenetrating pairs
were found in either trajectory (0 overlaps), so the integrator did not fail.

## Verdict: **GELLED**

Both required pieces of evidence are present:

**Structural evidence (percolation).** In the gel, the largest cluster
contains 94.6% of all particles at the final frame and it winds around the
periodic box in all three axes (a true percolation test, not just a bounding
box that happens to span the cell). Mean coordination number is 5.96. The
equilibrium/negative-control run, by contrast, never aggregates: largest
cluster fraction stays at 0.6% of the system with no percolation in any
axis -- confirming D0=0 really was purely repulsive, so the gel result is not
contaminated.

**Dynamical evidence (arrest).** The late-time MSD log-log slope in the gel
is 0.87 -- on its own this would misleadingly suggest "diffusive," which is
exactly the trap the analysis conventions warn about for a coarsening gel.
The diagnostic that actually matters is the ratio: the gel's effective
diffusion coefficient is reduced by **~11.6x** relative to the equilibrium
run (D_gel/D_eq = 0.087), while the potential energy has flattened (not
still falling) and the largest-cluster fraction has been completely flat
(0.946, zero drift) for the final 20% of the run. We therefore used
**arrest criterion (b)**: D reduced by >=10x + settled potential energy +
plateaued largest-cluster fraction, not the raw MSD slope, per the
convention that slope alone mislabels a coarsening-but-arrested gel as a
fluid.

**Caveat worth stating plainly.** The largest-cluster fraction did not grow
smoothly -- it rose in discrete jumps (0.006 -> 0.10 -> 0.55 -> 0.64 -> 0.66
-> 0.74 -> 0.95) separated by long flat plateaus, typical of rare
cluster-cluster merge events in a diffusion-limited aggregation process. The
last such merge happened at step 9,000,000 (80% through the total 10M-step
trajectory, i.e. 80% through the 5M-step gel phase), after which the
structure held flat for the remaining 1,000,000 steps. This is consistent
with "gelled," but a longer run would be the only way to be fully certain no
further rare merge event is coming; we recommend that as the next step
rather than raising D0 (which is already deep at 20 kT -- the task
guidance explicitly warns against recommending more D0 at this depth).

**Box-size caveat.** At N=500, phi=0.10 the box is only ~13.8 particle
diameters across. A percolating cluster in a box this small is not
automatically evidence against finite-size artifacts; the equilibrium run's
complete failure to percolate under identical box geometry is the control
that rules out "this is just a small box" as the explanation for the gel's
percolation.

## Files
- `sim_init.py`, `sim_equilibrium.py`, `sim_gelation.py` -- simulation scripts
- `equilibrium.gsd` -- negative control trajectory (D0=0), 501 frames
- `gelation.gsd` -- gel trajectory (D0=20kT), 501 frames
- `analyze_gsd_health.py`, `analyze_log.py`, `analyze_msd.py`,
  `analyze_structure.py`, `verdict.py`, `snapshot_qc.py` -- post-processing
- `make_figures.py`, `render_ovito.py` -- figure generation
- `fig_msd.png`, `fig_thermo.png`, `fig_structure.png`, `fig_clusters.png`,
  `fig_render.png` -- the five required figures
- `outputs_*.json` -- raw analysis outputs backing every number above
