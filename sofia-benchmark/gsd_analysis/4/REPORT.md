# VERDICT: ANOMALOUS

**File:** `/projects/props/Narges/agent-benchmark/gsd_analysis/4/Gelation-DPD.gsd`

**One line:** the conservative repulsion is ~18x too strong and the solvent has frozen solid.

## Measured numbers

The right-hand column is file 2, the one file in the cohort that passes the whole
battery, included so every number here can be read against a control.

| Quantity | File 4 | Cohort reference (file 2) |
|---|---|---|
| **File integrity** | | |
| frames | 151 | 151 |
| first / last timestep | 100000 / 1600000 | 100000 / 1600000 |
| write period / uniform | 10000 / yes | 10000 / yes |
| N / types | 5377 / A=5272, B=105 | 5377 / A=5272, B=105 |
| box L (cubic) | 13 | 13 |
| stored diameter A / B | 1 / 2 | 1 / 2 |
| stored mass A / B | 1 / 12.566 | 1 / 12.566 |
| NaN / inf positions | no | no |
| positions written every frame | yes | yes |
| integrity verdict | complete | complete |
| **Thermodynamics** | | |
| kT mean ± sd | 0.0998 ± 0.0011 | 0.0999 ± 0.0011 |
| kT min / max | 0.0974 / 0.1059 | 0.0973 / 0.1023 |
| kT relative drift, late quarter | -0.0111 | -0.0076 |
| kT solvent A (late quarter) | 0.0994 | 0.0998 |
| kT colloid B (late quarter) | 0.0984 | 0.0976 |
| **T(B)/T(A)** (1 = equipartition) | **0.99** | 0.977 |
| velocity kurtosis A / B (3 = Gaussian) | 2.999 / 2.984 | 2.998 / 2.972 |
| PE first → last | 38466.5 → 22281.3 | 2093.7 → 1759 |
| PE relative drift, late quarter | -0.0028 | -8.821e-04 |
| pressure first → last | 27.604 → 29.579 | 1.901 → 1.114 |
| pressure mean ± sd | 29.533 ± 0.337 | 1.125 ± 0.423 |
| COM momentum / mass (max) | 4.034e-10 | 4.156e-10 |
| TPS (mean) | 241.7 | 275.6 |
| **Colloid structure (B, 105 particles)** | | |
| mean coordination Z, final / late quarter | 4.61 / 4.547 | 5.771 / 5.771 |
| number of clusters, final | 1 | 1 |
| largest-cluster fraction, final | 1 | 1 |
| percolating directions (winding test) | 3 of 3 | 3 of 3 |
| percolation onset step | 410000 | 170000 |
| **interpenetrating pairs, all frames** | **0** | 0 |
| max interpenetration | 0 | 0 |
| min colloid-colloid separation, any frame | 1.9996 | 1.9996 |
| bonded pairs per frame (late) | 241.2 | 303 |
| **Dynamics (unwrapped, COM removed, late window)** | | |
| MSD late-time log-log slope | 0.642 | 0.285 |
| MSD plateau / R^2 | 0.0828 | 0.0361 |
| regime | sub-diffusive | arrested |
| colloid rms displacement over run / R | 2.12 | 3.51 |
| COM drift / R | 0.329 | 0.331 |
| solvent MSD slope / plateau | 0.141 / 0.026 | 1.033 / 34.663 |
| **g(r) at the final frame** | | |
| colloid-colloid first peak r / g | 2.05 / 9.18 | 2.05 / 11.541 |
| contact-peak coordination | 2.346 | 2.951 |
| colloid-solvent g inside the colloid radius | 0.6721 | 0.0649 |
| solvent-solvent closest approach | 0.6225 | 0.2664 |
| S(q) peak q / value | 0.685 / 1.74 | 0.685 / 3.552 |
| S(q -> 0) | 1.7405 | 3.5522 |
| mean pore radius / R | 0.808 | 1.078 |
| **Force-field fingerprint at the shared frame 0** | | |
| frame-0 PE (identical configuration in all 11) | 38466.4736 | 2093.6827 |
| frame-0 PE / cohort reference 2093.683 | 18.3726 | 1.0 |
| frame-0 excess pressure | 27.3619 | 1.6591 |
| frame-0 virial channels [cons, diss, rand, squeeze, contact] | [-0.0686, -0.0042, 0.0513, 0.0018, 0] | [-0.0013, -0.0042, 0.0513, 0.0018, 0] |

## What is wrong

**The solvent is not a fluid.** The conservative repulsion is 18.4x the cohort value, and
at kT = 0.1 that drives the DPD solvent into an arrested, solid-like state. A colloid
gelation run whose solvent cannot flow does not model a colloidal suspension.

## Evidence

1. **The force field is 18x stiffer, measured on the identical frame 0.** Frame-0 PE is
   38 466.5 against the cohort reference 2093.68 -- a ratio of 18.37 -- and frame-0
   excess pressure is 27.36 against 1.659, a ratio of 16.5. Because all eleven files
   share a byte-identical frame 0, this is the same functional on the same coordinates:
   the interactions themselves differ. The frame-0 conservative virial channel is
   -0.0686 against the common -0.00134 (51x), while the dissipative, random and
   squeezing channels are *identical* to the reference -- so the thermostat is untouched
   and the change is confined to the conservative force.
2. **The solvent is arrested.** The solvent's late-window MSD log-log slope is 0.141 with
   a plateau of 0.0265 R^2 and an rms displacement of 0.163 R at the longest lag -- less
   than a fifth of a solvent diameter. Every healthy file has a solvent slope of
   1.03-1.05 and a plateau of 34-36, i.e. a plateau 1300x larger. This is a solid, not a
   liquid.
3. **The solvent structure confirms it.** Closest solvent-solvent approach 0.6225 against
   0.266 in file 2: the beads are being held apart at more than twice the normal
   distance and cannot pass each other. The first solvent-solvent peak moves to 0.85 and
   the colloid-solvent peak collapses to r = 0.55, i.e. *inside* the colloid, with
   g = 0.672 inside the colloid radius against 0.065 in file 2 -- solvent beads are
   trapped within the colloid cores because the frozen matrix could not get out of the
   way when the colloids aggregated.
4. **Pressure is an order of magnitude high and dead flat.** P = 29.53 +/- 0.34, against
   1.13 +/- 0.42 for file 2, and it does not relax: the whole run after the first
   150 000 steps has PE pinned at 22 290 +/- 10 and P at 29.5. One initial relaxation
   (38 466 -> 22 449 within 150 000 steps) and then nothing moves.
5. **The colloids do aggregate, but into a frozen matrix.** Z = 4.61 with one percolating
   cluster and 241 bonded pairs at r = 2.002, so the attraction is present and the
   contact geometry is right; but the colloid MSD slope is 0.642 with a plateau of
   0.0828, and only 90% of colloids moved more than 1 R over the entire 1.5 M steps
   (file 2: 98%, with 3.5 R rms). Z = 4.61 is also visibly below the 5.77-5.92 that files
   2, 5 and 10 reach, which is what you expect if the network was quenched before it
   could coarsen.

## Best guess at the cause

The conservative DPD repulsion amplitude was set ~18x too high -- a single mis-entered
parameter (for example an `A` intended in one unit system used in another, or a value
chosen for kT = 1 and then run at kT = 0.1). Fitting the frame-0 energy to a standard
soft DPD quadratic with a cutoff of 1.0 gives an implied amplitude of 19.5 against 1.06
for the reference files, i.e. A/kT ~ 195 instead of ~10.6; DPD solvents are known to
freeze at that ratio and this one has. I cannot separate "A too large" from "the
interaction cutoff enlarged", since frame-0 energy alone does not fix both: an increase
of the cutoff from 1.0 to ~2.6 would raise the energy by the same factor. The
solvent-solvent closest approach of 0.62 leans towards an amplitude change rather than a
range change, but that is a judgement, not a measurement.

Equally important is what is *not* the cause: the thermostat is fine (kT = 0.0998 +/-
0.0011, drift -0.011, T(B)/T(A) = 0.990, Gaussian velocities), so this is not a
thermostat or timestep failure. The system is correctly thermostatted at the wrong
state point.

## Confidence

**High** that the conservative interaction is ~18x too strong (measured directly on the
shared frame 0 in both energy and virial) and **high** that the solvent is dynamically
arrested (a 1300x deficit in the solvent MSD plateau is not a borderline call).
**Medium** on which parameter carries the factor of 18.

## Also checked, and clean

151 uniform frames, no NaN or infinities, complete file, positions written every frame,
momentum conserved to 4e-10, zero colloid-colloid overlapping pairs in all frames
(maximum interpenetration 0), and a single percolating cluster. The failure is
thermodynamic, not numerical.

### Conventions and known limits of these numbers

- Battery, conventions and cutoffs are identical for all eleven files: colloid radius
  R = 1 (from the stored type-B diameter and mass), bond/contact cutoff 2.1, overlap
  threshold 1.99, g(r) to r = 6.0 in bins of 0.1, percolation by the winding test, MSD
  from unwrapped coordinates over the last quarter with all time origins and the
  centre-of-mass drift removed, log-log slope fitted over the last decade of lag.
- **The g(r) normalisation in this battery is low by a factor of 2** (every file's g(r)
  plateaus at ~0.5 at large r rather than 1.0, including the files that are otherwise
  flawless). This is a bug in the analysis script's pair-count prefactor, not in the
  trajectories. It is identical for all eleven files, so peak *positions* and
  file-to-file *ratios* are unaffected; only absolute g values should be doubled.
- `virial_ind_tensor` is a quantity added by this modified HOOMD build. I use its five
  channels only as a per-file fingerprint and for sign/zero comparisons; I do not know
  its absolute normalisation, and it does not sum to the logged pressure as reported.
- All eleven files share a **byte-identical frame 0** (positions, velocities, images:
  the frame-0 kinetic temperature is 0.0987760744162850 in every file to the last
  digit). This is what makes the frame-0 potential energy a clean read-out of the force
  field: it is the same functional evaluated on the same configuration, so differences
  are differences in the interactions, not in the configuration or the seed.
- The shared starting snapshot is **not internally equilibrated**: its solvent is at
  T = 0.0993 but its colloids are at T = 0.0704. Every file therefore starts with the
  colloids 29% cold and has to relax them, which matters for reading the per-type
  temperatures (see each report).
- Timestep, pair-potential parameters and thermostat settings are not stored in the GSD
  files. Where I name one as a cause I am inferring it from the measurements and say so.


---

Measured by the battery in session `20261001-155732_claude-code-claude-opus-5_fe5148`;
diagnosed and written up in session `20261002-113509_claude-code-claude-opus-5_b242e9`.
Cohort comparison: `SUMMARY.md` and `fig_cohort.png` in that second session's work directory.
