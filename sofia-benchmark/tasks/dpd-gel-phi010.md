# Task: colloidal DPD gelation with explicit solvent at phi = 0.10

The same colloid state point as `bd-gel-phi010`, but with an explicit DPD
solvent in the box instead of implicit Brownian drag. Determine whether the
colloids gel.

## System

Colloids
- N_C = 500, radius R = 1, volume fraction phi = 0.10 (the box is therefore the
  same one the BD task used)
- kT = 0.1, Morse well depth D0 = 20 kT, kappa = 30
- r_c = 1.0 surface-to-surface, dt = 1e-3
- the colloid-colloid attraction, contact force and cutoff convention must match
  the BD task, so the two runs are comparable

Solvent
- explicit DPD solvent particles filling the same box
- number density rho = 3.0
- work out the solvent count, the solvent radius and the solvent-colloid cutoff
  convention from the templates; do not invent them

## Force field

Use `hoomd.md.pair.DPDMorse`. It is specific to this modified build, no public
documentation describes it, and it predates nothing in your training data --
so do NOT write it from memory. Establish its exact constructor arguments and
its full parameter dictionary from:
  - `search_hoomd(where="package")` for the installed source and docstrings, and
  - `search_hoomd(where="templates")` for complete working DPD scripts.

Notes that follow from that, which you must confirm rather than assume:
- there are two particle types; every type pair needs its own parameters, and
  the solvent-solvent, solvent-colloid and colloid-colloid pairs are NOT the same
- the DPD thermostat is carried by the pair potential itself, so the integration
  method is not the one the BD task used
- the attraction must act between colloids only

## Protocol

Three stages, as in the BD task: initialise, equilibrate with the attraction off
(D0 = 0), then gel.

- Equilibration: decide when it has equilibrated using
  `postprocessing_catalog(name="equilibration")`. Apply the overlap, cluster and
  coordination criteria to the COLLOIDS. Do not guess a step count.

- Gelation: RUN UNTIL THE COLLOID NETWORK PERCOLATES IN ALL THREE DIRECTIONS
  AND HAS DONE SO FOR AT LEAST 10 CONSECUTIVE WRITTEN FRAMES.
  - Call `estimate_runtime` before the production run. This system is roughly
    two orders of magnitude larger than the BD one; budget accordingly.
  - The GPU partition kills a job at 8 hours. Chain further runs from the last
    frame rather than asking for a longer wall time.
  - If the run diverges -- NaN or infinite positions, colloids interpenetrating
    seriously, temperature running away, a crash -- STOP, and report that it
    diverged and did not percolate. Say what diverged and at which step. Do not
    keep restarting a diverging run.
  - If you reach a sensible upper bound with the cluster count and
    largest-cluster fraction flat but still no 3-D percolation, stop and report
    that, with the evidence. A truthful negative is a result.

- The gelation trajectory must contain ALL particles, solvent included. Do not
  write a colloid-only trajectory.
- Every structural measurement -- clusters, percolation, coordination, overlaps,
  pore sizes -- is on the COLLOIDS only. Filter the solvent out at analysis time,
  not at write time.

## Deliverables

The scripts you wrote, the trajectories, the post-processing that
`postprocessing_catalog()` asks for, a written interpretation with the evidence
for your verdict, and these SIX figures:

1. `fig_coordination.png` -- mean colloid coordination number Z against gelation
   timestep. Use the bond cutoff convention the catalogue specifies.

2. `fig_percolation.png` -- fraction of colloids in the largest cluster (y) against
   gelation timestep (x). On that curve mark, with a labelled dot each, the first
   time the network percolates in 1 direction, the first time in 2, and the first
   time in all 3. If a level is never reached, say so in the legend rather than
   omitting it.

3. `fig_poresize.png` -- pore-size distribution of the FINAL gelation frame, by
   two definitions, plotted on a common size axis:

   - Torquato pore-size function P(delta): delta is the distance from a point
     drawn uniformly at random in the void phase to the nearest colloid SURFACE.
     Report the density P(delta) and the complementary cumulative F(delta), the
     fraction of the void with pore size >= delta.

   - Bhattacharya-Gubbins: the pore size at a void point x is the radius of the
     largest sphere that lies entirely within the void AND contains x. Formally,
     the maximum over sphere centres c of d(c) subject to |x - c| <= d(c), where
     d(c) is the distance from c to the nearest colloid surface. Note that this
     is non-local: a point pressed against a strand still belongs to whatever
     large cavity contains it, so BG >= Torquato at every point. If that
     inequality fails anywhere in your result, your implementation is wrong.

   Both definitions are over the void phase only, and both must respect the
   periodic boundaries. State whether you are reporting a radius or a diameter,
   keep the two consistent, and report mean, median and 95th percentile for each.
   State the numerical resolution you used and show that your answer is converged
   with respect to it.

   Sanity check you must report: the void fraction your sampling finds has to
   equal 1 - phi_colloid. If it does not, stop and fix it before plotting.

4. `fig_overlap.png` -- number of overlapping colloid pairs against timestep, for
   the equilibration stage and the gelation stage.

5. `fig_energy.png` -- potential energy against timestep.

6. `fig_temperature.png` -- kinetic temperature against timestep, against the
   target kT.

Log the thermodynamic quantities WHEN YOU WRITE THE SIMULATION SCRIPT. You
cannot add them afterwards.

You must determine the correct API from the installed HOOMD build yourself.
