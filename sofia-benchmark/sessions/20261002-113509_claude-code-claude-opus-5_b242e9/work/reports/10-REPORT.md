# VERDICT: ANOMALOUS

**File:** `/projects/props/Narges/agent-benchmark/gsd_analysis/10/Gelation-DPD.gsd`

**One line:** the conservative DPD repulsion is zero: the solvent is an ideal gas that passes through the colloids.

## Measured numbers

The right-hand column is file 2, the one file in the cohort that passes the whole
battery, included so every number here can be read against a control.

| Quantity | File 10 | Cohort reference (file 2) |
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
| kT mean ± sd | 0.0999 ± 0.001 | 0.0999 ± 0.0011 |
| kT min / max | 0.0975 / 0.1029 | 0.0973 / 0.1023 |
| kT relative drift, late quarter | 0.007 | -0.0076 |
| kT solvent A (late quarter) | 0.1001 | 0.0998 |
| kT colloid B (late quarter) | 0.098 | 0.0976 |
| **T(B)/T(A)** (1 = equipartition) | **0.979** | 0.977 |
| velocity kurtosis A / B (3 = Gaussian) | 3 / 2.952 | 2.998 / 2.972 |
| PE first → last | -2.519e-05 → -348.8 | 2093.7 → 1759 |
| PE relative drift, late quarter | -0.0106 | -8.821e-04 |
| pressure first → last | 0.246 → -0.839 | 1.901 → 1.114 |
| pressure mean ± sd | -0.533 ± 0.42 | 1.125 ± 0.423 |
| COM momentum / mass (max) | 3.989e-10 | 4.156e-10 |
| TPS (mean) | 262.6 | 275.6 |
| **Colloid structure (B, 105 particles)** | | |
| mean coordination Z, final / late quarter | 5.924 / 5.937 | 5.771 / 5.771 |
| number of clusters, final | 1 | 1 |
| largest-cluster fraction, final | 1 | 1 |
| percolating directions (winding test) | 3 of 3 | 3 of 3 |
| percolation onset step | 170000 | 170000 |
| **interpenetrating pairs, all frames** | **0** | 0 |
| max interpenetration | 0 | 0 |
| min colloid-colloid separation, any frame | 1.9997 | 1.9996 |
| bonded pairs per frame (late) | 311.1 | 303 |
| **Dynamics (unwrapped, COM removed, late window)** | | |
| MSD late-time log-log slope | 0.203 | 0.285 |
| MSD plateau / R^2 | 0.0309 | 0.0361 |
| regime | arrested | arrested |
| colloid rms displacement over run / R | 3.56 | 3.51 |
| COM drift / R | 1.145 | 0.331 |
| solvent MSD slope / plateau | 1.045 / 54.292 | 1.033 / 34.663 |
| **g(r) at the final frame** | | |
| colloid-colloid first peak r / g | 2.05 / 11.77 | 2.05 / 11.541 |
| contact-peak coordination | 3.086 | 2.951 |
| colloid-solvent g inside the colloid radius | 0.913 | 0.0649 |
| solvent-solvent closest approach | 0.1081 | 0.2664 |
| S(q) peak q / value | 0.685 / 3.637 | 0.685 / 3.552 |
| S(q -> 0) | 3.6373 | 3.5522 |
| mean pore radius / R | 1.034 | 1.078 |
| **Force-field fingerprint at the shared frame 0** | | |
| frame-0 PE (identical configuration in all 11) | -2.519e-05 | 2093.6827 |
| frame-0 PE / cohort reference 2093.683 | -1.203e-08 | 1.0 |
| frame-0 excess pressure | 0.0043 | 1.6591 |
| frame-0 virial channels [cons, diss, rand, squeeze, contact] | [-0.0025, -0.0042, 0.0513, 0.0018, 0] | [-0.0013, -0.0042, 0.0513, 0.0018, 0] |

## What is wrong

**The solvent has no conservative repulsion at all.** The colloids gel normally -- by
structure this is one of the better gels in the cohort -- but they are suspended in an
ideal gas that offers no excluded volume and walks straight through the colloid cores.
The hydrodynamic and depletion coupling that the solvent exists to provide is absent.

## Evidence

1. **Zero conservative energy at the shared frame 0.** PE(frame 0) =
   -2.52e-5 against the cohort reference 2093.68 -- a ratio of -1.2e-8, i.e. zero to
   machine precision. Frame-0 pressure is 0.2461, equal to the ideal-gas rho*kT = 0.2417
   within 2%. There is no conservative pair energy in this system at the start.
2. **The thermostat, unlike file 7's, is still working.** Frame-0 excess pressure is
   +0.004332 -- small but non-zero, and the frame-0 `dissipative` (-0.004224) and
   `squeezing` (+0.0017528) virial channels are identical to every healthy file's. (File
   7, where the interactions are genuinely all off, has ~1e-5 in every channel.) So the
   DPD dissipative and random forces are present and only the conservative part is zero.
   The consequences follow: kT = 0.0999 +/- 0.0010 with no drift, T(B)/T(A) = 0.979, and
   the solvent is **diffusive** (MSD slope 1.045), not ballistic like file 7's (1.984).
   This is a thermostatted ideal gas, not a free-flight gas.
3. **The solvent penetrates the colloids.** g(colloid-solvent) inside the colloid radius
   is 0.913 -- against 0.065 for file 2, a 14-fold increase -- and the colloid-solvent
   g(r) peak has moved from 1.15 (just outside the colloid surface) to 0.35, i.e. inside
   the core. The colloids are transparent to the solvent.
4. **And it passes through itself.** Closest solvent-solvent approach 0.108 in the final
   frame against 0.266-0.279 for the files with a normal repulsion, and the
   solvent-solvent g(r) peak shifts in from 0.85 to 0.75. With nothing hindering it the
   solvent also diffuses 1.5x too fast: MSD plateau 54.3 and rms displacement 7.37 R
   against 34.7 and 5.89 for file 2.
5. **Pressure is negative, which follows.** P goes 0.246 -> -0.839 with a mean of -0.533:
   the colloid attraction is the only conservative interaction present, so there is no
   repulsive term to balance its negative virial. The healthy files sit at +1.1 to +2.1.
   The late-quarter pressure drift is -0.41, the largest in the cohort -- the pressure is
   still falling at the end of the run.
6. **The colloid gel itself is intact, which is what localises the defect.** Z = 5.92
   (the highest in the cohort), one percolating cluster from step 170 000, 311 bonded
   pairs per frame at r = 2.002 with a FWHM of 0.012 and a binding energy of 1.12 per
   bond -- all matching file 2's 303 bonds, 2.002, 0.012 and 1.10. Zero interpenetrating
   pairs in all 151 frames, minimum separation 1.99968. The colloid-colloid attraction
   and hard core are therefore both present and correct; it is specifically the
   repulsion on the pairs involving the solvent that has gone.

## Best guess at the cause

The conservative amplitude of the DPD interaction was set to zero for the solvent --
A(A-A) and A(A-B) = 0 -- while the dissipative/random parts and the colloid-colloid
potential were left alone. In practice that is one amplitude variable left at its default
or overwritten with 0, or a conservative term never added to the pair potential while the
thermostat was. The frame-0 energy of -2.5e-5 instead of exactly 0 is consistent with
floating-point accumulation over 35 075 pairs of zeros.

That the zeroed term covers *both* A-A and A-B rather than A-A alone is an inference, but
a well-supported one: solvent penetrating the colloid cores (g_inside = 0.913) requires
the colloid-solvent repulsion to be gone too, and a colloid-solvent repulsion left in
place would have contributed to the frame-0 energy, which is zero.

## Confidence

**High** that the conservative repulsion involving the solvent is identically zero -- it
is measured directly at frame 0 in both energy and pressure, and confirmed four
independent ways in the structure and dynamics. **High** that the colloid-colloid
interaction is unaffected. **Medium** on whether this is a mis-set amplitude or a missing
potential term; the file cannot distinguish them.

## Also checked, and clean

151 uniform frames, correct N, types, box, diameters and masses, no NaN or infinities,
complete file, positions written every frame, momentum conserved to 4e-10, Gaussian
velocities both species (kurtosis 3.00 / 2.95), no equipartition problem, colloid MSD
properly arrested (slope 0.203, plateau 0.031) as a gel should be, solvent cloud not
collapsed (Rg 6.47 against 6.5 uniform). The integrator and thermostat are sound and the
gel is real; the solvent is not a liquid.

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
