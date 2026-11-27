# VERDICT: ANOMALOUS

**File:** `/projects/props/Narges/agent-benchmark/gsd_analysis/5/Gelation-DPD.gsd`

**One line:** the pressure is strongly negative and inconsistent with this file's own energy and structure.

## Measured numbers

The right-hand column is file 2, the one file in the cohort that passes the whole
battery, included so every number here can be read against a control.

| Quantity | File 5 | Cohort reference (file 2) |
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
| kT mean ± sd | 0.0998 ± 0.0012 | 0.0999 ± 0.0011 |
| kT min / max | 0.0966 / 0.1032 | 0.0973 / 0.1023 |
| kT relative drift, late quarter | 0.005 | -0.0076 |
| kT solvent A (late quarter) | 0.1 | 0.0998 |
| kT colloid B (late quarter) | 0.0957 | 0.0976 |
| **T(B)/T(A)** (1 = equipartition) | **0.957** | 0.977 |
| velocity kurtosis A / B (3 = Gaussian) | 2.999 / 2.983 | 2.998 / 2.972 |
| PE first → last | 2093.7 → 1769.3 | 2093.7 → 1759 |
| PE relative drift, late quarter | -0.0175 | -8.821e-04 |
| pressure first → last | 1.901 → -9.475 | 1.901 → 1.114 |
| pressure mean ± sd | -6.807 ± 2.73 | 1.125 ± 0.423 |
| COM momentum / mass (max) | 3.914e-10 | 4.156e-10 |
| TPS (mean) | 271.1 | 275.6 |
| **Colloid structure (B, 105 particles)** | | |
| mean coordination Z, final / late quarter | 5.79 / 5.766 | 5.771 / 5.771 |
| number of clusters, final | 1 | 1 |
| largest-cluster fraction, final | 1 | 1 |
| percolating directions (winding test) | 3 of 3 | 3 of 3 |
| percolation onset step | 320000 | 170000 |
| **interpenetrating pairs, all frames** | **0** | 0 |
| max interpenetration | 0 | 0 |
| min colloid-colloid separation, any frame | 1.9993 | 1.9996 |
| bonded pairs per frame (late) | 304.4 | 303 |
| **Dynamics (unwrapped, COM removed, late window)** | | |
| MSD late-time log-log slope | 0.783 | 0.285 |
| MSD plateau / R^2 | 0.1094 | 0.0361 |
| regime | sub-diffusive | arrested |
| colloid rms displacement over run / R | 3.99 | 3.51 |
| COM drift / R | 0.624 | 0.331 |
| solvent MSD slope / plateau | 1.053 / 35.629 | 1.033 / 34.663 |
| **g(r) at the final frame** | | |
| colloid-colloid first peak r / g | 2.05 / 11.503 | 2.05 / 11.541 |
| contact-peak coordination | 2.98 | 2.951 |
| colloid-solvent g inside the colloid radius | 0.0816 | 0.0649 |
| solvent-solvent closest approach | 0.2669 | 0.2664 |
| S(q) peak q / value | 0.685 / 3.716 | 0.685 / 3.552 |
| S(q -> 0) | 3.7164 | 3.5522 |
| mean pore radius / R | 0.989 | 1.078 |
| **Force-field fingerprint at the shared frame 0** | | |
| frame-0 PE (identical configuration in all 11) | 2093.6827 | 2093.6827 |
| frame-0 PE / cohort reference 2093.683 | 1 | 1.0 |
| frame-0 excess pressure | 1.6591 | 1.6591 |
| frame-0 virial channels [cons, diss, rand, squeeze, contact] | [-0.0013, -0.0042, 0.0513, 0.0018, 0] | [-0.0013, -0.0042, 0.0513, 0.0018, 0] |

## What is wrong

**The pressure is wrong.** This file forms what looks like a textbook gel -- its energy,
temperature, coordination, bond count and bond position are all statistically
indistinguishable from file 2 -- and yet its pressure runs to -9.5 while file 2's sits
at +1.1. Pressure is a state function: two systems in the same state under the same
interactions cannot differ by 10.6 in it. Something about the forces, or about the
virial, is not what the rest of the cohort has.

This is the subtlest call in the cohort, so I have set out the comparison explicitly.

## Evidence

1. **Everything except pressure matches file 2.** Frame-0 PE 2093.6827 (reference, to 11
   digits); final PE 1769.3 against 1759.0; kT 0.0998 +/- 0.0012 against 0.0999 +/-
   0.0011; T(B)/T(A) 0.957 against 0.977; Z = 5.79 against 5.77; 304.4 bonded pairs per
   frame against 303.0; bond peak r = 2.002 in both; one percolating cluster in both;
   zero interpenetrating pairs in both; Rg of the largest cluster 6.39 against 5.86;
   mean pore radius 0.989 against 1.078. By every one of those measures these two files
   are the same simulation with a different seed.
2. **The pressure is not merely different, it is 19 sigma different.** File 5: mean
   -6.807 +/- 2.730, first 1.901, last -9.475. File 2: mean 1.125 +/- 0.423, last 1.114.
   File 6, whose underlying run matches file 2, ends at +1.32. The two files *start* at
   the identical 1.9008 (shared frame 0), so this is divergence under the dynamics, not
   a different initial state. Within the whole cohort only file 4 (+29.5, frozen) and
   file 5 are far from the +1.1 to +2.1 band of the files that keep a normal solvent.
3. **The pressure never stabilises.** It falls monotonically through the run
   (1.90, -3.05, -4.89, -6.01, -8.18, -9.77, ... , -9.48) with a late-quarter relative
   drift of -0.102, while file 2's pressure is stationary. File 5's potential energy is
   also still drifting (-0.0175 over the late quarter, 20x file 2's -0.00088). The run
   has not reached a stationary state after 1.5 M steps even though its structure has.
4. **The contact well is measurably over-steep.** 90% of file 5's bonded pairs lie within
   0.0023 of contact (p05 = 2.00018, p95 = 2.00248; histogram FWHM one bin, 0.004).
   For file 2 the same span is 0.0202 and for file 10 it is 0.0234 -- file 5's bonds are
   confined about nine times more tightly. The binding energy per bond is unchanged
   (1.066 against 1.105 and 1.121, from the total PE drop divided by the bond count), so
   the well has the same depth over roughly a ninth of the width.
5. **The anomaly is in the attractive/contact channels.** The per-interaction virial log
   in the late quarter gives `contact` = -0.150 and `random` = -0.614 for file 5 against
   +0.060 and -0.179 for file 2 -- the contact channel has changed sign and the random
   channel is 3.4x larger in magnitude. (I treat these as a fingerprint only; I do not
   know this custom quantity's normalisation.)

## Best guess at the cause

Two readings are consistent with the measurements and I cannot separate them from the
trajectory.

- **The colloid contact/attraction force is far too short-ranged (too stiff).** A well
  of depth ~1.07 confined to a width of ~0.005 exerts forces of order 1.07/0.005 ~ 200
  per bond. Spread over 304 bonds at r = 2, that is 304*2*200/(3*2197) ~ 18 in pressure
  units, which is the right order to explain the observed 10.6 shift, with the correct
  (negative) sign for pairs sitting on the outer wall of the well. The measured
  nine-fold narrowing of the bond distribution is direct support. This would be a real
  force-field error: a Morse `alpha` (or contact stiffness) much too large, which also
  explains why the pressure keeps falling as more bonds tighten onto the wall and why
  the colloids are still sub-diffusive (slope 0.783, plateau 0.109) rather than arrested
  like file 2's (0.285, 0.036) -- a near-vertical well is a poor cage.
- **The logged virial is inconsistent with the force actually applied.** Then the physics
  would be sound and only the pressure channel corrupt. The sign flip in the `contact`
  virial channel is the main thing that points this way.

I lean towards the first, because the bond-width narrowing is an independent measurement
of the trajectory itself and not of the log, and because the energy drift corroborates a
real dynamical problem rather than a reporting one. That lean is an inference.

## Confidence

**High** that the file is anomalous: a 19-sigma pressure displacement that is internally
inconsistent with the file's own energy and structure is a measurement, not a judgement,
and a non-stationary pressure after 1.5 M steps is disqualifying on its own.
**Medium** on the cause being an over-stiff contact interaction. **Low-to-medium** on
ruling out a pure virial-logging bug -- if someone can show the logged pressure is
simply mis-assembled in this build, the rest of this file would be reusable.

## Also checked, and clean

151 uniform frames, no NaN or infinities, complete file, positions per frame, momentum
conserved to 4e-10, Gaussian velocities both species (kurtosis 3.00 / 2.98), zero
interpenetrating colloid pairs in all 151 frames, minimum colloid separation 1.99934,
healthy solvent (closest approach 0.267, MSD slope 1.05, plateau 35.6, g inside the
colloid radius 0.082). The integrator and the thermostat are not at fault here.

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
