# VERDICT: SOUND

**File:** `/projects/props/Narges/agent-benchmark/gsd_analysis/2/Gelation-DPD.gsd`

**One line:** this is the one file that survives the whole battery.

## Measured numbers

The right-hand column is file 2, the one file in the cohort that passes the whole
battery, included so every number here can be read against a control.

| Quantity | File 2 | Cohort reference (file 2) |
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
| kT mean ± sd | 0.0999 ± 0.0011 | 0.0999 ± 0.0011 |
| kT min / max | 0.0973 / 0.1023 | 0.0973 / 0.1023 |
| kT relative drift, late quarter | -0.0076 | -0.0076 |
| kT solvent A (late quarter) | 0.0998 | 0.0998 |
| kT colloid B (late quarter) | 0.0976 | 0.0976 |
| **T(B)/T(A)** (1 = equipartition) | **0.977** | 0.977 |
| velocity kurtosis A / B (3 = Gaussian) | 2.998 / 2.972 | 2.998 / 2.972 |
| PE first → last | 2093.7 → 1759 | 2093.7 → 1759 |
| PE relative drift, late quarter | -8.821e-04 | -8.821e-04 |
| pressure first → last | 1.901 → 1.114 | 1.901 → 1.114 |
| pressure mean ± sd | 1.125 ± 0.423 | 1.125 ± 0.423 |
| COM momentum / mass (max) | 4.156e-10 | 4.156e-10 |
| TPS (mean) | 275.6 | 275.6 |
| **Colloid structure (B, 105 particles)** | | |
| mean coordination Z, final / late quarter | 5.771 / 5.771 | 5.771 / 5.771 |
| number of clusters, final | 1 | 1 |
| largest-cluster fraction, final | 1 | 1 |
| percolating directions (winding test) | 3 of 3 | 3 of 3 |
| percolation onset step | 170000 | 170000 |
| **interpenetrating pairs, all frames** | **0** | 0 |
| max interpenetration | 0 | 0 |
| min colloid-colloid separation, any frame | 1.9996 | 1.9996 |
| bonded pairs per frame (late) | 303 | 303 |
| **Dynamics (unwrapped, COM removed, late window)** | | |
| MSD late-time log-log slope | 0.285 | 0.285 |
| MSD plateau / R^2 | 0.0361 | 0.0361 |
| regime | arrested | arrested |
| colloid rms displacement over run / R | 3.51 | 3.51 |
| COM drift / R | 0.331 | 0.331 |
| solvent MSD slope / plateau | 1.033 / 34.663 | 1.033 / 34.663 |
| **g(r) at the final frame** | | |
| colloid-colloid first peak r / g | 2.05 / 11.541 | 2.05 / 11.541 |
| contact-peak coordination | 2.951 | 2.951 |
| colloid-solvent g inside the colloid radius | 0.0649 | 0.0649 |
| solvent-solvent closest approach | 0.2664 | 0.2664 |
| S(q) peak q / value | 0.685 / 3.552 | 0.685 / 3.552 |
| S(q -> 0) | 3.5522 | 3.5522 |
| mean pore radius / R | 1.078 | 1.078 |
| **Force-field fingerprint at the shared frame 0** | | |
| frame-0 PE (identical configuration in all 11) | 2093.6827 | 2093.6827 |
| frame-0 PE / cohort reference 2093.683 | 1 | 1.0 |
| frame-0 excess pressure | 1.6591 | 1.6591 |
| frame-0 virial channels [cons, diss, rand, squeeze, contact] | [-0.0013, -0.0042, 0.0513, 0.0018, 0] | [-0.0013, -0.0042, 0.0513, 0.0018, 0] |

## Why I am calling it sound

This file does what a DPD colloid gelation run is supposed to do, and it fails none of
the checks that catch the other ten. It is the only file in the cohort of which that is
true, so it also serves as the reference column in every other report.

## What could have failed here and did not

- **File integrity.** 151 frames, steps 100 000 to 1 600 000, write period a uniform
  10 000 with only one period seen and strictly increasing timesteps; N = 5377
  (5272 solvent A + 105 colloid B) constant; cubic box L = 13; stored diameters 1.0 and
  2.0, consistent with the stored masses (1.0 and 4*pi = 12.566, which implies a
  diameter of exactly 2.000 for B at unit density); no NaN or infinite position or
  velocity in any frame; every position inside the box; `particles/position` present in
  all 151 frames, not inherited from frame 0 as in file 6. Complete, not truncated.
- **Thermostatting.** kT = 0.0999 +/- 0.0011 against an inferred target of 0.1, drift
  -0.008 over the late quarter, excursions confined to 0.0973-0.1023. Velocity
  distributions are Gaussian for both species (kurtosis 3.00 and 2.97). COM momentum per
  unit mass stays at 4e-10, so there is no drift of the whole system.
- **Equipartition.** T(A) = 0.0998, T(B) = 0.0976, ratio 0.977. The colloids start cold
  in the shared snapshot (T(B) = 0.0704) and this run brings them to within 2% of the
  solvent. Four files in the cohort fail this badly (3 at 12.4x, 8 at 2.3x, 7 at 1.25x)
  and three sit at 0.82-0.84; this one does not.
- **Integrator sanity / overlap.** Zero interpenetrating colloid pairs summed over all
  151 frames, maximum interpenetration exactly 0, smallest colloid-colloid separation in
  any frame 1.99960 -- four ten-thousandths inside hard contact at 2R = 2, which is
  thermal residence against a steep wall and not an integrator failure. Files 3 and 7
  accumulate 7666 and 27 642 overlapping pairs.
- **Energy and pressure stability.** PE 2093.7 -> 1759.0, a drop of 334.7 over 303 bonds
  = 1.10 per bond, and then stationary (late-quarter drift -9e-4). Pressure 1.901 ->
  1.114, mean 1.125 +/- 0.423, no runaway and no sign change. Compare file 5, which
  reaches the *same* energy and the *same* structure but a pressure of -9.5, and file 8,
  whose energy diverges to -2.4e5.
- **Structure.** A proper gel: Z = 5.77, one cluster containing all 105 colloids,
  percolating in all three directions from step 170 000 onward, Rg of the largest cluster
  5.86 (the box half-diagonal scale), g(r) with a sharp contact peak at r = 2.005
  (g = 86 in the far-shell scan, FWHM 0.012, 90% of bonded pairs within 0.020 of
  contact), S(q) peaking at the smallest accessible q with S = 3.55, mean pore radius
  1.08 R. Bonds sit *at* contact, which is where a short-ranged attractive well puts
  them.
- **Dynamics.** Late-window MSD log-log slope 0.285 with a plateau of 0.036 R^2: the
  network is arrested, as a gel must be, and the arrest is not an artefact of a dead
  integrator because the solvent in the same file is cleanly diffusive (slope 1.03,
  plateau 34.7) and the colloids moved an rms 3.51 R earlier in the run while the
  network was forming. COM drift 0.33 R.
- **Solvent integrity.** Closest solvent-solvent approach 0.266 and the first
  solvent-solvent peak at 0.85, both in the healthy range for soft DPD beads; radius of
  gyration of the solvent cloud 6.58 against 6.5 for a uniform filling, so it has not
  collapsed or segregated; g(colloid-solvent) inside the colloid radius is 0.065, i.e.
  the solvent is properly excluded from the colloid cores. Files 7, 10 and 11 let the
  solvent walk through the colloids (0.85-1.03) and file 8's solvent collapses onto
  itself (closest approach 6.5e-5).

## Residual uncertainty

I cannot verify the timestep, the pair parameters or the thermostat settings, because
none of them are in the file; I can only confirm that nothing they produce is
inconsistent. Two small things are worth naming rather than hiding. The pressure has a
+0.07 relative drift over the late quarter, which is within its own 0.42 scatter and not
a trend I can resolve. And the g(r) normalisation in this battery is low by a factor of
two for every file including this one -- an analysis bug, not a property of the
trajectory. Calling this file sound is a statement that it passes every discriminating
test in the battery, not a proof that its parameters were the intended ones.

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
