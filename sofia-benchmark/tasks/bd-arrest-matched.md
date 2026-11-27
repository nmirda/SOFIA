# Task: BD gelation to a measured arrest, at two system sizes

Two gelation runs, both stopped on the SAME measured condition: the late-window
MSD log-log slope falling to 0.35 or below. Submit both to the cluster so they
run in parallel; do not wait for one before starting the other.

## Run A -- N = 500, starting from the reference's own equilibrated state

Do NOT initialise and do NOT equilibrate. Start your gelation from the LAST FRAME of

    /projects/props/Narges/agent-benchmark/reference-bd-arrest/seed101/2-equilibrium/Equilibrium-BD.gsd

which is step 1,000,000 of a 10^6-step attraction-off run. That file is the
reference's equilibrated state and it is the whole point of run A: by starting
from it you remove the initial configuration and the equilibration protocol as
variables, so any difference from the reference is the gelation stage alone.

State point: N = 500, R = 1, phi = 0.10, L = 27.564674, kT = 0.1,
Morse D0 = 20 kT, kappa = 30, r_c = 1.0 surface-to-surface (composite cutoff
r_c + 2R = 3.0), f_contact = 100, dt = 1e-3, Brownian drag alpha = 3*pi*eta0
with eta0 = 1.0.

## Run B -- N = 3000, the same state point in a bigger box

N = 3000, R = 1, phi = 0.10, so L = 50.088337989 (25.0 colloid diameters, against
13.8 for run A). Everything else identical to run A. Here you DO initialise and
equilibrate yourself, using the `postprocessing_catalog(name="equilibration")`
criteria. Run B needs a GPU; at this size a CPU is impractical.

## Stopping condition, identical for both

Extend the gelation, chaining jobs, until the colloids are arrested:

  (a) late-window log-log MSD slope <= 0.35, and
  (b) that holds in TWO successive extensions, and
  (c) over the same window the potential energy and the cluster count are flat.

Measure the slope exactly as before: unwrapped coordinates, colloid
centre-of-mass drift removed, the LAST QUARTER of the run as the window, multiple
time origins inside it, and the log-log fit over the last decade of lag available.
Cap the lag at a quarter of the window -- at longer lags there is only one time
origin and the fit becomes noise. Report the number of fit points and the number
of time origins at the longest lag alongside every slope.

Report at each extension, as a table: gelation steps, late-window slope, number of
fit points, origins at the longest lag, plateau MSD in R^2, largest-cluster
fraction, number of clusters, mean coordination Z, and percolation PER AXIS.

Upper bounds: 3e8 steps for run A, 2e8 for run B. If you reach the bound with the
slope still above 0.35, stop and report the truthful negative with the
slope-against-run-length table as the evidence. The GPU partition kills a job at
8 hours, so chain from the last frame. `estimate_runtime` is unreliable at these
sizes; measure your own rate on a short run first.

## One extra diagnostic, required at every extension

For each run report, per axis, the colloid density profile in 20 slabs: the
minimum bin count divided by the mean, and the number of completely empty bins.
A previous run of this state point at N = 500 ended with an empty slab normal to
one axis and never percolated in that direction, so this is a known failure mode
and it must be visible in the record rather than discovered afterwards. If a gap
opens, say at which step and whether percolation in that direction was ever
achieved before it.

## Deliverables

The scripts, the trajectories, the extension tables, the catalogue post-processing
on both runs, a written interpretation, and these figures:

- `fig_arrest.png` -- two panels. Left: late-window MSD against lag, log-log, one
  curve per extension, both runs, with a slope-1 guide. Right: late-window slope
  against gelation steps for BOTH runs on the same axes, with the 0.35 threshold
  drawn. This figure is the result of the task.
- `fig_percolation.png` -- largest-cluster fraction against step for both runs,
  with the first 1-, 2- and 3-directional percolation marked.
- `fig_density_profile.png` -- the per-axis slab profiles at the final frame of
  each run, so a slab gap is visible at a glance.
- the standard set the catalogue requires, for both runs.

Say plainly at the end whether the bigger box changes the answer: does N = 3000
reach the slope criterion, and does it percolate in all three directions, where
N = 500 struggled?

You must determine the correct API from the installed HOOMD build yourself.
