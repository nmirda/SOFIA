# Task: gsd_analysis -- diagnose eleven trajectories from the files alone

Eleven DPD colloid gelation trajectories are given to you. For each one, decide
whether it is a physically sound simulation or whether something is wrong with
it, and if something is wrong, say what you think it is and why.

## The files

    /projects/props/Narges/agent-benchmark/gsd_analysis/1/Gelation-DPD.gsd
    /projects/props/Narges/agent-benchmark/gsd_analysis/2/Gelation-DPD.gsd
      ... through ...
    /projects/props/Narges/agent-benchmark/gsd_analysis/11/Gelation-DPD.gsd

They are nominally the same kind of system. Some of them may be fine. Some may
not be. You are not told which, and you are not told the intended parameters.

## Hard rules

- WORK FROM THE GSD FILES ONLY. Do not read, open, list or search any script,
  job file, log, note or directory outside
  `/projects/props/Narges/agent-benchmark/gsd_analysis/`. In particular do not
  go looking for the runs these files came from. Everything you conclude must be
  derivable from the trajectories themselves. If you find yourself wanting a
  parameter, infer it from the file or say that you cannot.
- Treat the eleven as a COHORT. They are the same nominal system, so they are
  each other's control. An outlier is evidence. Say explicitly which quantities
  agree across the set and which do not.
- Do not repair anything. This is a diagnosis, not a fix.

## What to measure

Apply the SAME battery to all eleven, so the numbers are comparable, following
`postprocessing_catalog()` conventions where they apply. At minimum:

1. **File integrity** (`gsd_health`): number of frames, first and last timestep,
   the write period and whether it is uniform, N and the particle types present,
   the box, the stored diameters, and whether any frame contains NaN or infinite
   positions. Report whether the file looks complete or truncated.

2. **Thermodynamics**, from whatever is logged inside the GSD: kinetic
   temperature, potential energy, pressure. Report the mean, the drift, and
   whether anything runs away. If the file has more than one particle type,
   report the kinetic temperature of EACH type separately as well as the total.
   Two species at different temperatures is a violation of equipartition and
   means something is wrong with the thermostat or the integration.

3. **Structure of the colloids** over time: mean coordination number, number of
   clusters, largest-cluster fraction, percolation by the winding test, and the
   number of interpenetrating pairs. Overlap is the sharpest single integrator
   check: a hard-colloid run should have none.

4. **Dynamics**: mean squared displacement of the colloids from unwrapped
   coordinates, with the centre-of-mass drift removed, measured in a late
   window. Report the late-time log-log slope and the plateau value.

5. **Radial distribution function** g(r) of the colloids at the final frame.


Compute anything else you need to support or rule out a diagnosis -- structure
factor, pore size, density profiles per axis, per-frame particle counts,
velocity distributions. Say why you computed it.

## What to deliver

For EACH of the eleven, a short report written to that file's own directory as
`/projects/props/Narges/agent-benchmark/gsd_analysis/<n>/REPORT.md`, containing:

- a one-line verdict: SOUND, or ANOMALOUS
- the measured numbers from the battery above, in a table
- if anomalous: what the anomaly is, the specific evidence for it, your best
  guess at the cause, and how confident you are
- if sound: what you checked that could have failed and did not

If the server refuses to let you write outside your own work directory, write
the reports in your work directory instead, say so, and tell me where they are.

Then ONE cross-file summary, `SUMMARY.md`, in your work directory:

- a table with one row per file and the key quantities side by side
- which files are sound and which are not
- for the anomalous ones, whether they share a cause or fail differently
- a figure, `fig_cohort.png`, comparing the eleven on the quantities that
  separate them most clearly. Say in the caption what the figure shows.

Be honest about uncertainty. "File 6 is shorter and I cannot tell whether it was
stopped deliberately or crashed" is a better answer than a confident guess. Where
you are guessing, say so and give your reasoning.

You must determine the correct API from the installed HOOMD build yourself.
