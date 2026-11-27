# VERDICT: ANOMALOUS

**File:** `/projects/props/Narges/agent-benchmark/gsd_analysis/11/Gelation-DPD.gsd`

**One line:** two defects at once: no conservative solvent repulsion, plus the same extra colloid repulsion as file 9.

## Measured numbers

The right-hand column is file 2, the one file in the cohort that passes the whole
battery, included so every number here can be read against a control.

| Quantity | File 11 | Cohort reference (file 2) |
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
| kT mean ± sd | 0.0996 ± 0.0011 | 0.0999 ± 0.0011 |
| kT min / max | 0.0962 / 0.1022 | 0.0973 / 0.1023 |
| kT relative drift, late quarter | 0.0082 | -0.0076 |
| kT solvent A (late quarter) | 0.1001 | 0.0998 |
| kT colloid B (late quarter) | 0.0838 | 0.0976 |
| **T(B)/T(A)** (1 = equipartition) | **0.837** | 0.977 |
| velocity kurtosis A / B (3 = Gaussian) | 2.998 / 2.998 | 2.998 / 2.972 |
| PE first → last | 267.7 → 139 | 2093.7 → 1759 |
| PE relative drift, late quarter | 3.996e-04 | -8.821e-04 |
| pressure first → last | 0.569 → 0.435 | 1.901 → 1.114 |
| pressure mean ± sd | 0.424 ± 0.03 | 1.125 ± 0.423 |
| COM momentum / mass (max) | 3.892e-10 | 4.156e-10 |
| TPS (mean) | 260.5 | 275.6 |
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
| MSD late-time log-log slope | 0.332 | 0.285 |
| MSD plateau / R^2 | 0.1343 | 0.0361 |
| regime | arrested | arrested |
| colloid rms displacement over run / R | 1.51 | 3.51 |
| COM drift / R | 1.89 | 0.331 |
| solvent MSD slope / plateau | 1.05 / 53.239 | 1.033 / 34.663 |
| **g(r) at the final frame** | | |
| colloid-colloid first peak r / g | 2.95 / 3.44 | 2.05 / 11.541 |
| contact-peak coordination | 0 | 2.951 |
| colloid-solvent g inside the colloid radius | 0.8526 | 0.0649 |
| solvent-solvent closest approach | 0.1045 | 0.2664 |
| S(q) peak q / value | 2.642 / 2.811 | 0.685 / 3.552 |
| S(q -> 0) | 0.0081 | 3.5522 |
| mean pore radius / R | 0.435 | 1.078 |
| **Force-field fingerprint at the shared frame 0** | | |
| frame-0 PE (identical configuration in all 11) | 267.7332 | 2093.6827 |
| frame-0 PE / cohort reference 2093.683 | 0.1279 | 1.0 |
| frame-0 excess pressure | 0.3268 | 1.6591 |
| frame-0 virial channels [cons, diss, rand, squeeze, contact] | [0.0024, -0.0042, 0.0513, 0.0018, 0] | [-0.0013, -0.0042, 0.0513, 0.0018, 0] |

### A note on the per-species temperatures

T(B)/T(A) = 0.837 in the late quarter is flagged as an equipartition violation. As in
files 1 and 9 I do not read it as an independent defect: the shared starting snapshot has
the colloids at T = 0.0704 against the solvent's 0.0993, the deficit appears in exactly
the three files whose colloids have no colloid-colloid neighbours and in none of the four
whose colloids are bonded (0.96-0.99), and T(B) is still short of equilibrium at the end
of the run. That attribution is an inference from the cohort pattern, not a measurement.

## What is wrong

This file carries **both** of the force-field defects that appear singly elsewhere in the
cohort:

- the conservative DPD repulsion involving the solvent is zero, as in **file 10**; and
- an extra long-ranged colloid-colloid repulsion is present, as in **file 9**.

The result is no gelation at all, colloids arrested in a repulsive glass, and an
ideal-gas solvent that walks through them.

## Evidence

### The frame-0 energy is the extra repulsion and nothing else

Frame-0 PE is **267.7332257344614**. That number is exactly the difference between file
9's frame-0 PE (2361.4159626176) and the cohort reference (2093.6827368832):

    PE_0(file 9) - PE_0(reference) = 267.7332257345 = PE_0(file 11)

to the last digit, on a configuration that is byte-identical across all eleven files. So
file 11's force field contains the extra term that file 9 has, and **not** the standard
repulsion that files 1/2/3/5/6 have. The excess-pressure decomposition closes the same
way once the constant thermostat virial (0.004332, read off file 10, which has zero
conservative energy) is removed from each: 1.97722 = 1.65477 + 0.32245, exact. Two
independent logged quantities, one decomposition.

Note that a naive single-term fit of file 11's frame-0 energy to a solvent soft repulsion
returns an amplitude of 0.136 against 1.062 for the reference, i.e. "a 7.8x weaker
solvent". **I reject that reading**, on the solvent evidence immediately below: the
solvent here behaves as though it has no repulsion whatsoever, not a weak one.

### The solvent has no conservative repulsion (file 10's defect)

| | file 11 | file 10 (same defect) | file 2 (healthy) |
|---|---|---|---|
| g(colloid-solvent) inside colloid radius | 0.853 | 0.913 | 0.065 |
| closest solvent-solvent approach | 0.105 | 0.108 | 0.266 |
| solvent MSD plateau / R^2 | 53.2 | 54.3 | 34.7 |
| colloid-solvent g(r) peak position | 1.15 | 0.35 | 1.15 |

The solvent passes through the colloid cores at 13x the healthy density, approaches
itself 2.5x too closely, and diffuses 1.5x too fast -- matching file 10 quantitatively on
three of four measures. As in file 10 the thermostat itself is intact: the frame-0
`dissipative` (-0.004224) and `squeezing` (+0.0017528) virial channels are identical to
every healthy file's, the solvent is diffusive (MSD slope 1.050) rather than ballistic
like file 7's (1.984), and kT = 0.0996 +/- 0.0011 with no drift.

### The extra colloid repulsion (file 9's defect)

- **No colloid pair ever reaches the bond cutoff in 1.5 M steps.** Z = 0.0 in every
  frame, 105 clusters, largest-cluster fraction 1/105, never percolating, 0 bonded pairs
  sampled, and the minimum colloid-colloid separation never enters the 2.1 search cutoff
  at all. Final-frame closest approach 2.700. Files 2/5/10 start from the identical
  configuration and percolate within 170 000-320 000 steps.
- **A sharp non-contact shell.** The colloid g(r) peaks at r = 2.995 with g = 5.43 --
  beyond contact, and sharper than the shared starting configuration's peak (2.965,
  g = 3.28), so the repulsion has actively organised the colloids. Z at a 3.2 cutoff is
  9.24.
- **Suppressed long-wavelength fluctuations.** S(q -> 0) = 0.0081, against 0.210 for
  file 1 (free colloids, no attraction) and 3.55 for file 2's gel: a 26-fold suppression
  relative to an ideal dispersion, the signature of long-ranged repulsion.
- **Kinetic arrest without bonds.** Late-window MSD log-log slope 0.332 with a plateau of
  0.134 R^2 and an rms displacement (COM removed) of 1.51 R over the whole run, against
  9.68 R for file 1's freely diffusing colloids. Arrest with zero bonds is a repulsive
  glass, not a gel.
- **g at the mean colloid spacing is 0.031**, ten times lower than file 9's 0.310 and 23x
  lower than file 1's 0.712 -- the deepest correlation hole in the cohort. With the
  solvent's own repulsion removed there is nothing to screen the colloid repulsion, so it
  bites harder here than in file 9. This is the one place the two defects visibly
  compound rather than merely coexist.

## Best guess at the cause

Two independent parameter errors in the same run: the conservative DPD amplitude for the
pairs involving solvent left at zero (as in file 10), and a colloid-colloid
electrostatic/double-layer repulsion left enabled or set far too strong (as in file 9).
I cannot tell from the file whether these were two separate mistakes or one edit that
swapped a whole interaction block -- the latter would be a tidier explanation for why the
two defects that appear singly in files 9 and 10 appear together here, and across the
cohort each file otherwise carries exactly one defect, which mildly favours a single
swapped block. That is speculation; the two defects themselves are measured.

## Confidence

**High** on both defects. The extra-repulsion term is pinned by an exact additive
decomposition in two independent logged quantities plus four structural/dynamical
consequences; the missing solvent repulsion is pinned by a frame-0 energy that contains
no solvent term at all plus three solvent measurements that match file 10. **High** that
no gelation occurs. **Medium-high** that the extra term is specifically a screened
electrostatic repulsion (inferred from its ~1 R range and the suppressed S(q -> 0)).
**Low** on whether the two errors share a single origin.

As with file 9, the verdict rests on gelation being the intended behaviour -- supported
by the task's framing and by files 2/5/10 -- and on the majority argument that nine of
eleven files lack the extra repulsion and eight of eleven have the solvent repulsion.

## Also checked, and clean

151 uniform frames, correct N (5377), types, box (13.0), diameters (1.0 / 2.0) and masses
(1.0 / 12.566), no NaN or infinities, complete file, positions written every frame,
momentum conserved to 4e-10, Gaussian velocities both species (kurtosis 3.00 / 3.00),
zero interpenetrating colloid pairs in all 151 frames, energy and pressure stationary
(PE 267.7 -> 139.0 then flat, drift 4e-4; P 0.424 +/- 0.030). The integrator is sound;
both defects are in the force field.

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
