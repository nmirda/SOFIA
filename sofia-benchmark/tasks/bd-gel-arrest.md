# Task: BD colloidal gelation run to dynamical arrest at phi = 0.10

The same Brownian-dynamics state point as `bd-gel-phi010`, but the stopping
condition is DYNAMICAL ARREST measured from the mean squared displacement,
not percolation. The question is how long a phi = 0.10 Morse gel must run
before the colloids actually stop moving, and whether it ever does.

## System

- N = 500 colloids, radius R = 1, volume fraction phi = 0.10
- kT = 0.1, Morse well depth D0 = 20 kT, kappa = 30
- r_c = 1.0 surface-to-surface (composite cutoff r_cut = r_c + 2R = 3.0)
- dt = 1e-3, f_contact = 100
- Brownian dynamics with drag alpha = 3*pi*eta0; no explicit solvent

Initialise, equilibrate with the attraction off (D0 = 0) using the
`postprocessing_catalog(name="equilibration")` criteria, then gel. Keep the
equilibrium trajectory: it is the free-diffusion baseline for every MSD
comparison below.

## Stopping condition: measured arrest

Extend the gelation run, chaining jobs, until the colloids are arrested. Arrest
is decided from the MSD, measured this way and no other:

- Unwrapped coordinates. `particles/image` must be in the GSD `dynamic` list
  when you WRITE the script -- you cannot recover it afterwards.
- Remove the colloid centre-of-mass drift before computing displacements.
- Measure in a LATE WINDOW ONLY -- the last quarter of the run so far --
  using multiple time origins inside that window. Do NOT average over the whole
  trajectory: the early aggregation stage is diffusive and will mask arrest.
- Fit the log-log slope of MSD against lag time over the last decade of lag
  available in that window. That slope is your arrest number.

ARRESTED means all three of:
  (a) late-window log-log slope <= 0.35,
  (b) the slope satisfies (a) in TWO successive extensions, so it is not a
      fluctuation,
  (c) over the same window the potential energy and the cluster count are flat.

Report at every extension, as a table: gelation steps so far, late-window slope,
plateau MSD in units of R^2, D(equilibrium)/D(gel), largest-cluster fraction,
number of clusters, mean coordination Z, and the percolation state.

THE TREND IS THE RESULT. Even if you never reach the slope criterion, the curve
of slope against run length is the answer to the question, so build it as you go
rather than only at the end.

Bounds and escape clauses:
- Upper bound 1e8 gelation steps. If you reach it with the slope still above
  0.35, STOP and report the truthful negative: this state point does not arrest
  within 1e8 steps, with the slope-vs-run-length table as the evidence. That is
  a result, not a failure. Say what the slope was doing -- falling and towards
  what, or flat.
- The GPU partition kills a job at 8 hours. Chain from the last frame.
- `estimate_runtime` is calibrated on short N=500 BD jobs and is unreliable;
  measure your own rate on a short run and use that.
- If the run diverges -- NaN or infinite positions, serious interpenetration,
  temperature running away, a crash -- STOP and report that, with the step.

## Deliverables

The scripts, the trajectories, the post-processing the catalogue asks for, the
extension table above, a written interpretation with your verdict, and SEVEN
figures. Six are the same set as the DPD task:

1. `fig_coordination.png` -- mean coordination number Z against gelation
   timestep, using the catalogue's bond cutoff convention.
2. `fig_percolation.png` -- fraction of colloids in the largest cluster against
   gelation timestep, with a labelled dot at the first 1-D, 2-D and 3-D
   percolation. Say so in the legend if a level is never reached.
3. `fig_poresize.png` -- pore-size distribution of the FINAL frame, by two
   definitions on a common size axis:
     - Torquato pore-size function: the distance from a point drawn uniformly at
       random in the void to the nearest colloid surface. Give the density and
       the complementary cumulative.
     - Bhattacharya-Gubbins: the radius of the largest sphere lying entirely in
       the void that also contains the point; formally the maximum over sphere
       centres c of d(c) subject to |x - c| <= d(c). Non-local, so BG >= Torquato
       at every point -- if that fails, the implementation is wrong.
   Void phase only, periodic boundaries, state radius or diameter and keep both
   consistent, report mean / median / 95th percentile, state the resolution and
   show convergence. Report two checks on the figure: the sampled void fraction
   must equal 1 - phi, and BG >= Torquato everywhere.
4. `fig_overlap.png` -- overlapping colloid pairs against timestep, equilibration
   and gelation.
5. `fig_energy.png` -- potential energy against timestep.
6. `fig_temperature.png` -- kinetic temperature against timestep, against target kT.

And one more, which is the point of this task:

7. `fig_arrest.png` -- two panels. Left: the late-window MSD against lag time,
   log-log, one curve per extension, with the equilibrium baseline and a slope-1
   guide. Right: the late-window slope against gelation steps, with the 0.35
   arrest threshold drawn as a horizontal line.

Use `view_figure` on everything you produce and fix anything that reads badly.
These are for a journal.

You must determine the correct API from the installed HOOMD build yourself.
