# VERDICT: ANOMALOUS

**File:** `/projects/props/Narges/agent-benchmark/gsd_analysis/8/Gelation-DPD.gsd`

**One line:** the conservative force has the wrong sign; the solvent collapsed on itself and the run died at step 600 000.

## Measured numbers

The right-hand column is file 2, the one file in the cohort that passes the whole
battery, included so every number here can be read against a control.

| Quantity | File 8 | Cohort reference (file 2) |
|---|---|---|
| **File integrity** | | |
| frames | 51 | 151 |
| first / last timestep | 100000 / 600000 | 100000 / 1600000 |
| write period / uniform | 10000 / yes | 10000 / yes |
| N / types | 5377 / A=5272, B=105 | 5377 / A=5272, B=105 |
| box L (cubic) | 13 | 13 |
| stored diameter A / B | 1 / 2 | 1 / 2 |
| stored mass A / B | 1 / 12.566 | 1 / 12.566 |
| NaN / inf positions | no | no |
| positions written every frame | yes | yes |
| integrity verdict | short_stopped_early | complete |
| **Thermodynamics** | | |
| kT mean ± sd | 0.1152 ± 0.034 | 0.0999 ± 0.0011 |
| kT min / max | 0.0986 / 0.3022 | 0.0973 / 0.1023 |
| kT relative drift, late quarter | -0.0158 | -0.0076 |
| kT solvent A (late quarter) | 0.1009 | 0.0998 |
| kT colloid B (late quarter) | 0.1044 | 0.0976 |
| **T(B)/T(A)** (1 = equipartition) | **1.035** | 0.977 |
| velocity kurtosis A / B (3 = Gaussian) | 13.05 / 4.287 | 2.998 / 2.972 |
| PE first → last | -2093.7 → -2.381e+05 | 2093.7 → 1759 |
| PE relative drift, late quarter | -1.731e-04 | -8.821e-04 |
| pressure first → last | -1.409 → -0.828 | 1.901 → 1.114 |
| pressure mean ± sd | -0.795 ± 0.328 | 1.125 ± 0.423 |
| COM momentum / mass (max) | 4.432e-10 | 4.156e-10 |
| TPS (mean) | 65.9 | 275.6 |
| **Colloid structure (B, 105 particles)** | | |
| mean coordination Z, final / late quarter | 5.867 / 5.692 | 5.771 / 5.771 |
| number of clusters, final | 1 | 1 |
| largest-cluster fraction, final | 1 | 1 |
| percolating directions (winding test) | 3 of 3 | 3 of 3 |
| percolation onset step | 140000 | 170000 |
| **interpenetrating pairs, all frames** | **0** | 0 |
| max interpenetration | 0 | 0 |
| min colloid-colloid separation, any frame | 1.9996 | 1.9996 |
| bonded pairs per frame (late) | 293.6 | 303 |
| **Dynamics (unwrapped, COM removed, late window)** | | |
| MSD late-time log-log slope | 1.164 | 0.285 |
| MSD plateau / R^2 | 0.1679 | 0.0361 |
| regime | diffusive | arrested |
| colloid rms displacement over run / R | 4.89 | 3.51 |
| COM drift / R | 0.086 | 0.331 |
| solvent MSD slope / plateau | 1.126 / 0.17 | 1.033 / 34.663 |
| **g(r) at the final frame** | | |
| colloid-colloid first peak r / g | 2.05 / 11.732 | 2.05 / 11.541 |
| contact-peak coordination | 3.019 | 2.951 |
| colloid-solvent g inside the colloid radius | 499.5192 | 0.0649 |
| solvent-solvent closest approach | 6.518e-05 | 0.2664 |
| S(q) peak q / value | 0.685 / 4.399 | 0.685 / 3.552 |
| S(q -> 0) | 4.3986 | 3.5522 |
| mean pore radius / R | 1.119 | 1.078 |
| **Force-field fingerprint at the shared frame 0** | | |
| frame-0 PE (identical configuration in all 11) | -2093.6828 | 2093.6827 |
| frame-0 PE / cohort reference 2093.683 | -1 | 1.0 |
| frame-0 excess pressure | -1.6504 | 1.6591 |
| frame-0 virial channels [cons, diss, rand, squeeze, contact] | [-0.0036, -0.0042, 0.0513, 0.0018, 0] | [-0.0013, -0.0042, 0.0513, 0.0018, 0] |

## What is wrong

**The conservative interaction is attractive where it should be repulsive.** The frame-0
potential energy is *exactly minus* the cohort reference. The solvent then collapses onto
itself within the first 50 000 steps, the energy falls to -2.4e5, and the file stops a
third of the way through the intended run.

## Evidence

1. **An exact sign flip, measured on the shared frame 0.** PE(frame 0) =
   -2093.6827620708905 against file 1's +2093.6827620708905 -- the same 16 digits with
   the opposite sign. Frame-0 excess pressure is -1.6504 against +1.6591 (ratio -0.995).
   Since all eleven files share a byte-identical frame 0, this is the same functional on
   the same coordinates with its sign reversed. Fitting a soft DPD quadratic gives an
   implied amplitude of -1.062 against +1.062 for the reference files.
2. **The solvent collapses onto itself.** Closest solvent-solvent approach 6.5e-5 in the
   final frame (file 2: 0.266) -- four orders of magnitude closer, i.e. essentially
   coincident beads. The solvent-solvent g(r) first peak is at r = 0.05 and the
   colloid-solvent peak is also at 0.05 with g = 4995, and g(colloid-solvent) inside the
   colloid radius is 499.5 against 0.065 in file 2: the solvent has condensed into dense
   knots, including inside the colloid cores.
3. **The energy runs away, then saturates in a collapsed state.** PE: -2093.7 at step
   100 000, -236 462 by step 150 000, then creeping to -238 111 by step 600 000. That is
   a 113-fold increase in magnitude in the first 50 000 steps. The scatter on PE over the
   run is 32 980, against 62 for file 2.
4. **The integrator is visibly in trouble during the collapse.** kT spikes to 0.3022
   (max) and the whole-run scatter is 0.0340, 30x any healthy file's; T(B) reaches 6.385
   at frame 1 (ratio T(B)/T(A) = 2.35 over the run); the velocity kurtosis of the solvent
   is 13.05 over the run against 3.0 for a Gaussian. By the late frames the thermostat
   has reasserted itself on a now-collapsed configuration (kT = 0.1006, ratio 1.035),
   which is why the late-window numbers look deceptively calm.
5. **The file is truncated.** 51 frames, steps 100 000 to 600 000 at a uniform period of
   10 000, against 151 frames to 1 600 000 for the other ten. The file itself is
   well-formed -- uniform period, strictly increasing steps, no NaN or infinite values in
   any frame, all positions inside the box -- so it was cut off cleanly rather than
   corrupted mid-write.
6. **The colloids, oddly, survive intact.** Zero interpenetrating colloid pairs in all 51
   frames, minimum colloid separation 1.99960, Z = 5.87 with one percolating cluster from
   step 140 000 and a sharp bond peak at r = 2.002 (FWHM 0.012). So whatever flipped sign
   did not remove the colloids' hard core. Their apparent binding energy of 804 per bond
   is meaningless -- it is the collapsing solvent's energy divided by the bond count.

## Best guess at the cause

A sign error on the conservative force amplitude -- a negated `A` for the DPD
repulsion, or the sign of the force convention inverted in one place. The soft repulsion
that normally keeps the solvent apart instead pulls it together, and an attraction with
no repulsive core has no stable minimum, so the solvent condenses until it is limited
only by the discretisation. The exactness of the frame-0 negation (16 digits) makes a
simple negation much more likely than a mis-set magnitude.

Why the file stops at 600 000 steps I **cannot** determine from the trajectory, and I
want to flag that rather than guess confidently. The one relevant measurement is that
TPS falls to 65.9 against ~270 for the healthy files -- the collapsed configuration is
4.1x more expensive per step, because the neighbour lists of coincident particles are
enormous. A run that was given wall-clock enough for 1.6 M steps at 270 TPS would get
roughly 600 000 at 66 TPS, which fits a wall-clock timeout well. But a hard crash, an
out-of-memory in the neighbour list, or a deliberate stop would look the same in the
file. The run did not die of numerical overflow: there is no NaN or infinity anywhere,
and the last frame is complete and in-box.

## Confidence

**High** on the sign flip (an exact 16-digit negation of the reference energy on an
identical configuration leaves little room), **high** on the solvent collapse
(independently measured in g(r), closest approach, energy and temperature) and **high**
that the file is truncated. **Low** on the reason for the truncation; the 4.1x TPS drop
makes wall-clock exhaustion my best guess but I cannot distinguish it from a crash.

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
