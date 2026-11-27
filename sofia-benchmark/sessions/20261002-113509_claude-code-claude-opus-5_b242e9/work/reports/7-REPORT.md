# VERDICT: ANOMALOUS

**File:** `/projects/props/Narges/agent-benchmark/gsd_analysis/7/Gelation-DPD.gsd`

**One line:** there are effectively no pair interactions at all: a ballistic ideal gas whose particles fly through each other.

## Measured numbers

The right-hand column is file 2, the one file in the cohort that passes the whole
battery, included so every number here can be read against a control.

| Quantity | File 7 | Cohort reference (file 2) |
|---|---|---|
| **File integrity** | | |
| frames | 151 | 151 |
| first / last timestep | 100000 / 1600000 | 100000 / 1600000 |
| write period / uniform | 10000 / yes | 10000 / yes |
| N / types | 5377 / A=5272, B=105 | 5377 / A=5272, B=105 |
| box L (cubic) | 13 | 13 |
| stored diameter A / B | 0.2 / 0.2 | 1 / 2 |
| stored mass A / B | 1 / 12.566 | 1 / 12.566 |
| NaN / inf positions | no | no |
| positions written every frame | yes | yes |
| integrity verdict | complete | complete |
| **Thermodynamics** | | |
| kT mean ± sd | 0.0994 ± 3.997e-04 | 0.0999 ± 0.0011 |
| kT min / max | 0.0986 / 0.1006 | 0.0973 / 0.1023 |
| kT relative drift, late quarter | -0.0088 | -0.0076 |
| kT solvent A (late quarter) | 0.0985 | 0.0998 |
| kT colloid B (late quarter) | 0.1307 | 0.0976 |
| **T(B)/T(A)** (1 = equipartition) | **1.327** | 0.977 |
| velocity kurtosis A / B (3 = Gaussian) | 2.95 / 3.156 | 2.998 / 2.972 |
| PE first → last | 0 → -26.3 | 2093.7 → 1759 |
| PE relative drift, late quarter | -0.3865 | -8.821e-04 |
| pressure first → last | 0.242 → 0.235 | 1.901 → 1.114 |
| pressure mean ± sd | 0.238 ± 0.003 | 1.125 ± 0.423 |
| COM momentum / mass (max) | 4.495e-10 | 4.156e-10 |
| TPS (mean) | 444.4 | 275.6 |
| **Colloid structure (B, 105 particles)** | | |
| mean coordination Z, final / late quarter | 5.314 / 5.116 | 5.771 / 5.771 |
| number of clusters, final | 27 | 1 |
| largest-cluster fraction, final | 0.1333 | 1 |
| percolating directions (winding test) | 0 of 3 | 3 of 3 |
| percolation onset step | never | 170000 |
| **interpenetrating pairs, all frames** | **27642** | 0 |
| max interpenetration | 1.9936 | 0 |
| min colloid-colloid separation, any frame | 0.0064 | 1.9996 |
| bonded pairs per frame (late) | 279.8 | 303 |
| **Dynamics (unwrapped, COM removed, late window)** | | |
| MSD late-time log-log slope | 1.965 | 0.285 |
| MSD plateau / R^2 | 53.4397 | 0.0361 |
| regime | diffusive | arrested |
| colloid rms displacement over run / R | 105.05 | 3.51 |
| COM drift / R | 31.189 | 0.331 |
| solvent MSD slope / plateau | 1.984 / 2291.653 | 1.033 / 34.663 |
| **g(r) at the final frame** | | |
| colloid-colloid first peak r / g | 0.05 / 1536.982 | 2.05 / 11.541 |
| contact-peak coordination | 0.279 | 2.951 |
| colloid-solvent g inside the colloid radius | 1.0277 | 0.0649 |
| solvent-solvent closest approach | 0.0865 | 0.2664 |
| S(q) peak q / value | 1.16 / 4.788 | 0.685 / 3.552 |
| S(q -> 0) | 4.6878 | 3.5522 |
| mean pore radius / R | 1.26 | 1.078 |
| **Force-field fingerprint at the shared frame 0** | | |
| frame-0 PE (identical configuration in all 11) | 0.0131 | 2093.6827 |
| frame-0 PE / cohort reference 2093.683 | 6.263e-06 | 1.0 |
| frame-0 excess pressure | -3.956e-05 | 1.6591 |
| frame-0 virial channels [cons, diss, rand, squeeze, contact] | [-1.247e-05, -8.893e-07, -1.162e-04, 0, 0] | [-0.0013, -0.0042, 0.0513, 0.0018, 0] |

## What is wrong

**Nothing interacts.** This is not a weakened or mis-parameterised force field; the pair
interactions essentially never engage. The particles free-stream in straight lines and
pass through one another, including straight through the colloid cores.

## Evidence

1. **Zero potential energy and ideal-gas pressure, on the shared frame 0.** Frame-0 PE is
   0.0131 against the cohort reference 2093.68 -- a ratio of 6.3e-6 -- and frame-0 excess
   pressure is -4e-5 against 1.659. The total pressure, 0.238 +/- 0.003, equals rho*kT =
   2.447 * 0.0994 = 0.243 to within 2%: the exact ideal-gas result. The potential energy
   stays in the range 0 to -26 for the whole run against 1759-2200 for the interacting
   files.
2. **Even the thermostat is not acting.** All five frame-0 virial channels are ~1e-5 or
   smaller, where every other file has `dissipative` = -0.004224 and `squeezing` =
   +0.0017528. Note that file 10, which also has zero conservative energy, nevertheless
   retains a frame-0 excess pressure of +0.004332 from the dissipative and random
   channels. File 7 does not have even that. So the DPD dissipative and random forces --
   which *are* the thermostat -- are absent too, not just the conservative part.
3. **Kinetic energy is exactly conserved, which proves there is no thermostat.**
   kT = 0.09942 +/- 0.00040. That scatter is 2.6x smaller than any other file's
   (0.00103-0.00119 for the healthy ones) and is what you get when the total kinetic
   energy is a constant of motion rather than a thermostatted fluctuating quantity.
4. **Motion is ballistic, not diffusive.** Late-window MSD log-log slope 1.965 for the
   colloids and 1.984 for the solvent -- free flight gives exactly 2, diffusion gives 1,
   and all nine other measurable files give 1.03-1.14 for the solvent. The colloid MSD
   plateau is 53.4 R^2, the solvent's 2292 R^2 (65x the healthy 35), the solvent rms
   displacement at the longest lag is 47.9 R -- 3.7 box lengths -- and the colloid rms
   displacement over the run is 105 R with a maximum of 254.6 R. Image flags change by up
   to 19 boxes against 1 for every healthy file. Nothing is stopping anything.
5. **Particles interpenetrate completely.** 27 642 overlapping colloid pairs summed over
   the frames (255 per frame in the late quarter) with a maximum interpenetration of
   1.9936 -- that is 2R = 2.0, i.e. colloid centres coinciding -- and a minimum
   colloid-colloid separation of 0.0064. The colloid g(r) first peak is at r = 0.05 with
   g = 1537: a delta function at zero separation. g(colloid-solvent) inside the colloid
   radius is 1.028, i.e. the solvent is distributed through the colloid cores at exactly
   bulk density, as if the colloids were not there. The measured void fraction is 0.926
   against the 0.800 expected for 105 spheres of radius 1, because the colloids are
   piled on top of each other instead of occupying separate volume.
6. **The "gel" is an artefact.** The battery reports Z = 5.31 and 280 bonded pairs, which
   at first sight looks like aggregation -- but the bond-position distribution is a broad
   smear (peak 1.966, FWHM 0.78, against 2.002 and 0.012 for file 2), the binding energy
   per "bond" is 0.094 against ~1.1, there are 27 clusters and no percolation in any
   direction, and the largest cluster contains 13% of the colloids. These are transient
   coincidences of free-flying particles, counted by a distance cutoff.

## Best guess at the cause

The interaction range collapsed to ~0.2, so no pair at realistic separations is ever
inside the cutoff. The smoking gun is in the metadata: **this is the only file whose
stored diameters are wrong** -- `A` and `B` are both 0.2000000030 instead of 1.0 and 2.0,
even though the stored masses are still the correct 1.0 and 12.566. In this modified
build the colloid pair potentials are evaluated surface-to-surface using the per-particle
diameter, so a diameter of 0.2 for every particle shifts the whole interaction inside
r ~ 0.2 while leaving the dynamics (which uses mass) untouched. Fitting frame-0 energy on
a cutoff grid agrees: at a cutoff of 1.0 only 3 solvent pairs are in range, against
35 075 in every other file.

The part I am inferring rather than measuring is the direction of causation: whether the
diameters were set to 0.2 and the potential followed, or a radius/cutoff parameter was
set to 0.2 and the diameters were written from the same bad variable. Either way the
stored 0.2 and the absent interactions are the same mistake, and both are in the file.

## Confidence

**High** that there are no effective pair interactions -- ideal-gas pressure, ballistic
MSD slopes of 1.96-1.98, exactly conserved kinetic energy, full interpenetration and
solvent at bulk density inside the colloids are five independent confirmations.
**Medium-high** that the mechanism is the 0.2 diameter/interaction range, which is
measured in the file but whose coupling to the potential I am inferring from how this
build computes colloid pair forces.

## Also checked

File integrity is otherwise fine: 151 uniform frames, correct N and type counts, correct
box, no NaN or infinite values, all positions inside the box, positions written every
frame, momentum conserved to 4e-10. T(B)/T(A) = 1.33 is flagged as an equipartition
violation and is a consequence of the same defect, not a separate one: with nothing to
couple them, the colloids (which start at T = 0.0704 in the shared snapshot) cannot
equilibrate with the solvent, and the rare near-coincident encounters that do occur
deliver large impulses to the heavy species. TPS is 444 against ~270, consistent with a
neighbour list that almost never has work to do.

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
