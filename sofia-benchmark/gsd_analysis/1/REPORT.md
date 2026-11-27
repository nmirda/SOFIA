# VERDICT: ANOMALOUS

**File:** `/projects/props/Narges/agent-benchmark/gsd_analysis/1/Gelation-DPD.gsd`

**One line:** the colloid-colloid attraction is absent: nothing ever sticks.

## Measured numbers

The right-hand column is file 2, the one file in the cohort that passes the whole
battery, included so every number here can be read against a control.

| Quantity | File 1 | Cohort reference (file 2) |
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
| kT mean ± sd | 0.0993 ± 0.001 | 0.0999 ± 0.0011 |
| kT min / max | 0.0964 / 0.1018 | 0.0973 / 0.1023 |
| kT relative drift, late quarter | -0.0017 | -0.0076 |
| kT solvent A (late quarter) | 0.0994 | 0.0998 |
| kT colloid B (late quarter) | 0.0813 | 0.0976 |
| **T(B)/T(A)** (1 = equipartition) | **0.818** | 0.977 |
| velocity kurtosis A / B (3 = Gaussian) | 2.994 / 3.009 | 2.998 / 2.972 |
| PE first → last | 2093.7 → 2108.1 | 2093.7 → 1759 |
| PE relative drift, late quarter | -9.509e-05 | -8.821e-04 |
| pressure first → last | 1.901 → 1.909 | 1.901 → 1.114 |
| pressure mean ± sd | 1.907 ± 0.008 | 1.125 ± 0.423 |
| COM momentum / mass (max) | 4.151e-10 | 4.156e-10 |
| TPS (mean) | 271.2 | 275.6 |
| **Colloid structure (B, 105 particles)** | | |
| mean coordination Z, final / late quarter | 0.019 / 0.015 | 5.771 / 5.771 |
| number of clusters, final | 104 | 1 |
| largest-cluster fraction, final | 0.019 | 1 |
| percolating directions (winding test) | 0 of 3 | 3 of 3 |
| percolation onset step | never | 170000 |
| **interpenetrating pairs, all frames** | **0** | 0 |
| max interpenetration | 0 | 0 |
| min colloid-colloid separation, any frame | 2.0474 | 1.9996 |
| bonded pairs per frame (late) | 0.8 | 303 |
| **Dynamics (unwrapped, COM removed, late window)** | | |
| MSD late-time log-log slope | 1.157 | 0.285 |
| MSD plateau / R^2 | 5.2909 | 0.0361 |
| regime | diffusive | arrested |
| colloid rms displacement over run / R | 9.68 | 3.51 |
| COM drift / R | 1.122 | 0.331 |
| solvent MSD slope / plateau | 1.053 / 35.834 | 1.033 / 34.663 |
| **g(r) at the final frame** | | |
| colloid-colloid first peak r / g | 2.55 / 0.911 | 2.05 / 11.541 |
| contact-peak coordination | 0.442 | 2.951 |
| colloid-solvent g inside the colloid radius | 0.0647 | 0.0649 |
| solvent-solvent closest approach | 0.2015 | 0.2664 |
| S(q) peak q / value | 2.642 / 1.17 | 0.685 / 3.552 |
| S(q -> 0) | 0.2101 | 3.5522 |
| mean pore radius / R | 0.516 | 1.078 |
| **Force-field fingerprint at the shared frame 0** | | |
| frame-0 PE (identical configuration in all 11) | 2093.6828 | 2093.6827 |
| frame-0 PE / cohort reference 2093.683 | 1 | 1.0 |
| frame-0 excess pressure | 1.6591 | 1.6591 |
| frame-0 virial channels [cons, diss, rand, squeeze, contact] | [-0.0013, -0.0042, 0.0513, 0.0018, 0] | [-0.0013, -0.0042, 0.0513, 0.0018, 0] |

### A note on the per-species temperatures

T(B)/T(A) in the late quarter is 0.818, which the battery flags as an equipartition
violation. I do not read it as an independent defect in this file. The shared starting
snapshot has the colloids at T = 0.0704 and the solvent at 0.0993, so every file begins
29% cold in B and must relax it; in this file T(B) rises monotonically and its maximum
over the run, 0.0996, occurs at frame 146 of 151 -- it is still climbing when the run
ends. The same 0.82-0.84 ratio appears in exactly the three files whose colloids have no
colloid-colloid neighbours (1, 9, 11) and not in the four whose colloids are mutually
bonded (2, 4, 5, 10, all at 0.96-0.99), which is what you expect if colloid-colloid DPD
pairs are the efficient channel for thermalising the heavy species. That is an inference
about the mechanism, not a measurement.

## What is wrong

**No colloid aggregation occurs at all, over 1.5 million steps.** This is not a slow
gel; it is a system with no attraction in it.

## Evidence

1. **Zero bonds.** Mean coordination at the contact cutoff 2.1 is 0.019 in the final
   frame and 0.015 averaged over the late quarter; there are 104 clusters among 105
   colloids and the largest-cluster fraction is 0.019 (i.e. two colloids). Files 2, 5
   and 10 start from the *byte-identical* configuration and reach Z = 5.8 with a single
   percolating cluster, the first two within 170 000 and 320 000 steps. 1.5 M steps is
   not short for this system.
2. **The colloids never even touch.** The smallest colloid-colloid separation in any of
   the 151 frames is 2.047, i.e. no pair ever reaches contact at 2R = 2.0. In a run with
   an attractive well, pairs that reach contact stay there; here they do not reach it.
3. **The potential energy is flat.** PE goes 2093.7 -> 2108.1 (drift 1e-4 over the late
   quarter) and the pressure is 1.907 +/- 0.008 throughout. In files 2, 5, 6 and 10 the
   same quantity falls by ~320 as bonds form, ~1.07 per bond. There is no energy drop
   here because there is no binding energy to release.
4. **The colloids diffuse freely.** Late-window MSD log-log slope 1.16 with a plateau of
   5.29 R^2 and an rms displacement of 9.68 R over the run -- the largest of any
   non-pathological file in the cohort, and 2.8x that of the gelled file 2. They behave
   like a dilute hard-sphere dispersion.
5. **g(r) is featureless.** The first peak sits at r = 2.355 with g = 1.10 (doubled for
   the normalisation caveat: ~2.2) and there is no contact peak at 2.0 at all, against
   g = 86 at r = 2.005 for file 2. S(q -> 0) = 0.210, i.e. ordinary unstructured
   density fluctuations, neither the suppression of a repulsive glass (files 9, 11:
   0.003-0.008) nor the enhancement of a gel (file 2: 3.55).

## Best guess at the cause

The attractive part of the colloid-colloid pair potential is switched off or negligible:
either the Morse well depth was set to zero (or to a value << kT = 0.1), or the
colloid-colloid pair interaction was never added to the force field and the colloids are
interacting through the solvent repulsion only. I cannot tell which from the file. Note
that the frame-0 potential energy (2093.6828) is *exactly* the cohort reference value,
which is consistent with this diagnosis rather than against it: at frame 0 no colloid
pair is within 2.1, so a missing colloid attraction contributes nothing to the frame-0
energy and cannot be seen there. The defect is only visible dynamically.

## Confidence

**High** that there is no effective colloid-colloid attraction -- that is measured four
independent ways (no bonds, no contact in 151 frames, no energy release, free
diffusion). **Medium** on which parameter was wrong, since the parameters are not in the
file. One caveat on the verdict itself: I am assuming the cohort's intent is gelation,
which the task title and the behaviour of files 2/5/10 both support. If the intent had
been a stable non-aggregating dispersion, this file would be sound.

## Also checked, and clean

File integrity is perfect (151 uniform frames, no NaN or infinities, all positions
inside the box). The global kinetic temperature is 0.0993 +/- 0.0010 against a target of
0.1, with no drift. Momentum conservation is excellent (COM momentum 4e-10). There are
**zero** interpenetrating colloid pairs in all 151 frames and the solvent is healthy
(closest approach 0.222, slope 1.05, no collapse). So the *integrator* is fine here; it
is the force field that is missing a term.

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
