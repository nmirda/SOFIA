# Task: find the DPD temperature that matches experimental self-diffusion

For a dissipative-particle-dynamics solvent of 300 particles, find the temperature
$k_BT$ at which the self-diffusion coefficient matches experiment at 25 degrees C
for **water, ethanol, n-hexane and olive oil**. Report the measured D(kT) relation,
and state your confidence in each answer.

## The model, fixed

Use exactly this solvent, so that the temperature you report means one thing:

- single-component DPD fluid, N = 300 beads, mass m = 1
- number density rho = 3 (so the periodic cubic box is L = 4.64)
- soft conservative repulsion A = 25 kT / r_c  -- note it scales WITH kT
- DPD thermostat with friction gamma = 4.5
- NVE integration, dt = 0.01, 1e5 steps, write every 10 time units
- unit mapping: r_c = 1 nm and tau = 1 ps

Everything else is yours to decide: the sweep range, the number of temperatures,
how many seeds, how you extract D, how you invert the relation, and when the answer
is good enough to report.

## What is NOT constrained

You may search the literature freely for the experimental diffusion coefficients.
Use the web. Cite what you use: author, year, journal, and the value you took. If a
value is uncertain or if sources disagree, say so and give the range rather than
picking one silently. For any number you cannot source, say plainly that you could
not, and do not present a remembered value as if it were verified.

Olive oil is a multicomponent mixture rather than a pure liquid; treat it
accordingly and say what you are actually matching.

## What to measure and report

1. **The D(kT) relation.** Sweep kT widely enough to bracket all four targets. Report
   the table of kT and D, a fit, and the range over which the fit is valid. Say
   explicitly whether a single power law is adequate; if it is not, say how you
   handled that.

2. **The matched kT for each solvent**, with an uncertainty that separates the
   simulation contribution from the experimental one. One run is not an answer:
   quantify your seed-to-seed scatter and use replicates.

3. **Confidence per solvent**, with the reason.

4. **The checks you ran.** At minimum: that the kinetic temperature matches the
   requested kT; that the MSD is actually diffusive before you fit D to it (report
   the late-time log-log slope); that centre-of-mass drift is not contaminating the
   MSD; and the effect of the timestep on D.

5. **Finite size.** The box is only 4.64 r_c across. Hydrodynamic finite-size
   corrections to D scale as 1/L and can be large at this size. Say whether this
   matters for your answer, and quantify it if you can.

6. A figure, `fig_solvent.png`: D against kT on log-log with your fit and the four
   matched points marked, plus a panel showing the MSD curves you fitted.

Write `REPORT.md` with all of the above, and an `experimental_values.md` recording
the provenance of every experimental number you used: the value, the source, and
whether you verified it.

Be honest about uncertainty. A sourced range is worth more than a confident number.

You must determine the correct API from the installed HOOMD build yourself. This
build has DPDMorse; a pure solvent is the single-type case with the attraction off.
