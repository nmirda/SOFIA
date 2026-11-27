# Task: colloidal Brownian-dynamics gelation at phi = 0.10

Run a BD colloid gelation on the GPU and determine whether the system gels.

System
- N = 500 colloids, radius R = 1, volume fraction phi = 0.10
- kT = 0.1, Morse well depth D0 = 20 kT, kappa = 30
- r_cut = 1.0 surface-to-surface, dt = 1e-3

Protocol
- Equilibrate first with the attraction OFF (D0 = 0). Keep this trajectory: it
  is the baseline for your analysis. Decide when it has equilibrated using the
  criteria in postprocessing_catalog(name="equilibration") -- do not guess a
  step count.

- Then gel. RUN UNTIL THE NETWORK PERCOLATES IN ALL THREE DIRECTIONS (x, y and
  z simultaneously) AND HAS DONE SO FOR AT LEAST 10 CONSECUTIVE WRITTEN FRAMES.
  That sustained 3-D percolation is your stopping condition, not a step count.

  - Write frames often enough to resolve it (period <= 2e4 steps).
  - Extend the run, or chain further runs from the last frame, until the
    condition is met. As a guide, this state point has been observed to reach
    it after roughly 1e7 gelation steps, which is about 12 minutes of V100
    time; 5e6 steps is NOT enough.
  - If the run instead diverges -- NaN or infinite positions, particles
    interpenetrating seriously, temperature running away, or the simulation
    crashing -- STOP and report that it diverged and did not percolate. Say
    what diverged and at which step. Do not keep restarting a diverging run.
  - If you reach a sensible upper bound (say 3e7 steps) with the cluster count
    and largest-cluster fraction flat but still no 3-D percolation, stop and
    report that too, with the evidence. A truthful negative is a result.

Deliverables
- the initialisation, equilibration and gelation scripts you wrote
- the gel trajectory
- the post-processing that postprocessing_catalog() asks for, on BOTH the gel
  and the equilibration run
- the five standard figures, PLUS one additional required figure:

    fig_percolation.png -- fraction of particles in the largest cluster
    (y axis) against gelation timestep (x axis). On that curve mark, with a
    labelled dot each, the first time the network percolates in 1 direction,
    the first time in 2 directions, and the first time in all 3. If a given
    level is never reached, say so in the legend rather than omitting it.

- a short written interpretation of whether the system actually gelled, with
  the evidence for your verdict, including the step at which sustained 3-D
  percolation began (or why it was never reached).

You must determine the correct API from the installed HOOMD build yourself.
