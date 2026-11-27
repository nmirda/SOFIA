# VERDICT: ANOMALOUS

**File:** `/projects/props/Narges/agent-benchmark/gsd_analysis/9/Gelation-DPD.gsd`

**One line:** an extra long-range colloid-colloid repulsion is present; no gel can form and the colloids sit in a repulsive glass.

## Measured numbers

The right-hand column is file 2, the one file in the cohort that passes the whole
battery, included so every number here can be read against a control.

| Quantity | File 9 | Cohort reference (file 2) |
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
| kT mean ± sd | 0.0993 ± 0.0012 | 0.0999 ± 0.0011 |
| kT min / max | 0.0964 / 0.1029 | 0.0973 / 0.1023 |
| kT relative drift, late quarter | 0.008 | -0.0076 |
| kT solvent A (late quarter) | 0.0999 | 0.0998 |
| kT colloid B (late quarter) | 0.0822 | 0.0976 |
| **T(B)/T(A)** (1 = equipartition) | **0.823** | 0.977 |
| velocity kurtosis A / B (3 = Gaussian) | 2.997 / 2.998 | 2.998 / 2.972 |
| PE first → last | 2361.4 → 2264.2 | 2093.7 → 1759 |
| PE relative drift, late quarter | 8.349e-04 | -8.821e-04 |
| pressure first → last | 2.223 → 2.096 | 1.901 → 1.114 |
| pressure mean ± sd | 2.112 ± 0.016 | 1.125 ± 0.423 |
| COM momentum / mass (max) | 3.452e-10 | 4.156e-10 |
| TPS (mean) | 237.2 | 275.6 |
| **Colloid structure (B, 105 particles)** | | |
| mean coordination Z, final / late quarter | 0 / 0 | 5.771 / 5.771 |
| number of clusters, final | 105 | 1 |
| largest-cluster fraction, final | 0.0095 | 1 |
| percolating directions (winding test) | 0 of 3 | 3 of 3 |
| percolation onset step | never | 170000 |
| **interpenetrating pairs, all frames** | **0** | 0 |
| max interpenetration | 0 | 0 |
| min colloid-colloid separation, any frame | never within 2.1 | 1.9996 |
| bonded pairs per frame (late) | 0 | 303 |
| **Dynamics (unwrapped, COM removed, late window)** | | |
| MSD late-time log-log slope | 0.105 | 0.285 |
| MSD plateau / R^2 | 0.0941 | 0.0361 |
| regime | arrested | arrested |
| colloid rms displacement over run / R | 1.5 | 3.51 |
| COM drift / R | 0.66 | 0.331 |
| solvent MSD slope / plateau | 1.031 / 34.128 | 1.033 / 34.663 |
| **g(r) at the final frame** | | |
| colloid-colloid first peak r / g | 3.05 / 3.012 | 2.05 / 11.541 |
| contact-peak coordination | 0 | 2.951 |
| colloid-solvent g inside the colloid radius | 0.0678 | 0.0649 |
| solvent-solvent closest approach | 0.2775 | 0.2664 |
| S(q) peak q / value | 2.642 / 2.716 | 0.685 / 3.552 |
| S(q -> 0) | 0.0031 | 3.5522 |
| mean pore radius / R | 0.437 | 1.078 |
| **Force-field fingerprint at the shared frame 0** | | |
| frame-0 PE (identical configuration in all 11) | 2361.416 | 2093.6827 |
| frame-0 PE / cohort reference 2093.683 | 1.1279 | 1.0 |
| frame-0 excess pressure | 1.9816 | 1.6591 |
| frame-0 virial channels [cons, diss, rand, squeeze, contact] | [0.0035, -0.0042, 0.0513, 0.0018, 0] | [-0.0013, -0.0042, 0.0513, 0.0018, 0] |

### A note on the per-species temperatures

T(B)/T(A) = 0.823 in the late quarter is flagged as an equipartition violation. As in
files 1 and 11 I do not read it as an independent defect: the shared starting snapshot
has the colloids at T = 0.0704 against the solvent's 0.0993, the deficit appears in
exactly the three files whose colloids have no colloid-colloid neighbours and in none of
the four whose colloids are bonded (0.96-0.99), and T(B) here is still well short of
equilibrium at the end. That attribution is an inference from the cohort pattern.

## What is wrong

**The colloids carry an extra repulsion that the rest of the cohort does not have**, worth
267.73 in energy at the shared starting configuration. It holds them more than one
diameter apart, so no bond ever forms and no gel appears; instead they arrest in a
Wigner-glass-like structure.

## Evidence

1. **An exact extra energy term, isolated arithmetically.** Frame-0 PE is 2361.4159626176
   against the cohort reference 2093.6827368832. The difference is
   **267.7332257345**, which is *exactly* file 11's entire frame-0 potential energy
   (267.7332257344614) to the last digit. So, on a configuration that is byte-identical
   across the cohort,

       PE_0(file 9) = PE_0(reference) + PE_0(file 11)

   and the force field decomposes as two additive terms: the standard DPD repulsion that
   files 1/2/3/5/6 have, plus a term that only files 9 and 11 have. File 11 has the extra
   term and not the standard one; file 9 has both.
2. **The pressure decomposition closes too, once a constant is removed.** Frame-0 excess
   pressures are 1.98155 (file 9), 1.65910 (reference), 0.32678 (file 11) and 0.00433
   (file 10). File 10 has zero conservative energy, so its 0.00433 is the thermostat's
   own virial, a constant background. Subtracting it from each:
   1.97722 = 1.65477 + 0.32245 -- exact. Two independent logged quantities give the same
   additive decomposition, which is what makes me confident this is a real extra
   interaction rather than an arithmetic coincidence.
3. **The extra term acts between colloids, not on the solvent.** This is the key
   identification and it comes from file 11, which has the term *without* the standard
   repulsion: there the solvent walks through the colloid cores
   (g(colloid-solvent) inside the colloid radius = 0.853) and passes within 0.105 of
   itself, so the extra term is neither colloid-solvent nor solvent-solvent. In file 9
   itself the solvent is entirely normal -- closest approach 0.277, MSD slope 1.03 and
   plateau 34.1 against 35-36 for the healthy files, g inside the colloid radius 0.068 --
   so the extra 267.73 cannot be a change in the solvent repulsion. It is between
   colloids.
4. **Its range is about one colloid diameter beyond contact.** At frame 0 there are about
   273 colloid pairs within r = 3.0 (Z = 5.2 at that cutoff) and no pair at all inside
   2.5, so the 267.73 corresponds to roughly 1.0 energy unit -- about 10 kT -- per pair
   at a surface-to-surface separation of ~1 R. That is a strong, long-ranged repulsion,
   of the screened-electrostatic/Yukawa kind rather than a hard core.
5. **No colloid pair ever reaches the bond cutoff in 1.5 M steps.** Mean coordination is
   exactly 0.0 in every frame, 105 clusters, largest-cluster fraction 1/105, never
   percolating, 0 bonded pairs sampled; the minimum colloid-colloid separation never gets
   inside the 2.1 search cutoff at all, and the final-frame closest approach is 2.611.
   Files 2/5/10 start from the identical configuration and percolate within
   170 000-320 000 steps.
6. **The structure is a repulsive glass, and that is a positive identification, not just
   an absence.** The colloid g(r) has a sharp peak at r = 2.995 with g = 5.20 -- well
   beyond contact at 2.0, and *sharper than the shared starting configuration's* peak at
   2.965 with g = 3.28, so the repulsion has organised the colloids rather than merely
   failed to stick them. S(q -> 0) = 0.0031, which is 68x lower than file 1's 0.210 and
   1100x lower than file 2's 3.55: long-wavelength density fluctuations are almost
   completely suppressed, the hallmark of a long-ranged repulsion. Z at a 3.2 cutoff is
   9.03, a dense first shell of non-touching neighbours.
7. **And the colloids are kinetically caged.** Late-window MSD log-log slope 0.105 with a
   plateau of 0.094 R^2 -- the most arrested colloids in the cohort -- and an rms
   displacement of only 1.50 R over the whole run, against 9.68 R for file 1's free
   colloids. Arrest without a single bond is exactly what a repulsive glass looks like
   and is not something a missing attraction alone would produce (compare file 1, which
   has no bonds either but diffuses freely with a plateau of 5.29).

## Best guess at the cause

A colloid-colloid electrostatic/double-layer repulsion was left enabled, or its
magnitude or screening length was set far too high, in what should have been a
purely attractive (Morse/depletion) gelation run. The energy scale is ~10 kT per near
neighbour at ~1 R surface separation, which is enough to make contact inaccessible.
Whether the attraction is also still present underneath I cannot tell: it would
contribute nothing to the frame-0 energy, and no pair ever gets close enough to sample it.

## Confidence

**High** that an extra colloid-colloid repulsion of exactly 267.733 (at frame 0) is
present and that it is absent from the eight files that sit at the reference energy -- the
additive decomposition closes exactly in two independent logged quantities, and the
structural and dynamical consequences are all of one piece. **High** that no gelation
occurs. **Medium-high** that the term is a screened electrostatic repulsion specifically,
inferred from its ~1 R range and the suppressed S(q -> 0) rather than measured.

One honest caveat on the *verdict*. If gelation is the intent -- which the task's framing
and the behaviour of files 2/5/10 both support -- then files 9 and 11 are the deviants.
The logic is majority-based: nine of eleven files lack this term. If instead the extra
repulsion were the intended physics, then file 9 would be sound and most of the cohort
would be missing a term. I think that reading is much less likely, but it is not excluded
by the files alone.

## Also checked, and clean

151 uniform frames, correct N, types, box, diameters and masses, no NaN or infinities,
complete file, positions written every frame. kT = 0.0993 +/- 0.0012 with no runaway;
Gaussian velocities both species (kurtosis 3.00 / 3.00); momentum conserved to 3e-10;
zero interpenetrating colloid pairs in all 151 frames; energy and pressure both
stationary (PE 2361.4 -> 2264.2, drift 8e-4; P 2.112 +/- 0.016). The integrator and
thermostat are sound; the force field has an extra term in it.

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
