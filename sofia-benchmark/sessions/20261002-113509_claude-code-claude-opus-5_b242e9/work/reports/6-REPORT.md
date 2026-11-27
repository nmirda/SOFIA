# VERDICT: ANOMALOUS

**File:** `/projects/props/Narges/agent-benchmark/gsd_analysis/6/Gelation-DPD.gsd`

**One line:** the trajectory is unusable: particle positions were written only in frame 0, though the run behind it looks sound.

## Measured numbers

The right-hand column is file 2, the one file in the cohort that passes the whole
battery, included so every number here can be read against a control.

| Quantity | File 6 | Cohort reference (file 2) |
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
| positions written every frame | no | yes |
| integrity verdict | positions_not_written_per_frame | complete |
| **Thermodynamics** | | |
| kT mean ± sd | 0.1 ± 0.0012 | 0.0999 ± 0.0011 |
| kT min / max | 0.0973 / 0.1034 | 0.0973 / 0.1023 |
| kT relative drift, late quarter | -1.365e-04 | -0.0076 |
| kT solvent A (late quarter) | 0.1002 | 0.0998 |
| kT colloid B (late quarter) | 0.096 | 0.0976 |
| **T(B)/T(A)** (1 = equipartition) | **0.957** | 0.977 |
| velocity kurtosis A / B (3 = Gaussian) | 3.001 / 2.958 | 2.998 / 2.972 |
| PE first → last | 2093.7 → 1797.1 | 2093.7 → 1759 |
| PE relative drift, late quarter | 0.0016 | -8.821e-04 |
| pressure first → last | 1.901 → 1.322 | 1.901 → 1.114 |
| pressure mean ± sd | 1.139 ± 0.382 | 1.125 ± 0.423 |
| COM momentum / mass (max) | 4.439e-10 | 4.156e-10 |
| TPS (mean) | 275 | 275.6 |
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
| MSD late-time log-log slope | n/a | 0.285 |
| MSD plateau / R^2 | n/a | 0.0361 |
| regime | n/a | arrested |
| colloid rms displacement over run / R | 7.15 | 3.51 |
| COM drift / R | n/a | 0.331 |
| solvent MSD slope / plateau | n/a / n/a | 1.033 / 34.663 |
| **g(r) at the final frame** | | |
| colloid-colloid first peak r / g | 2.95 / 1.84 | 2.05 / 11.541 |
| contact-peak coordination | 0 | 2.951 |
| colloid-solvent g inside the colloid radius | 0.0683 | 0.0649 |
| solvent-solvent closest approach | 0.3062 | 0.2664 |
| S(q) peak q / value | 2.642 / 2.243 | 0.685 / 3.552 |
| S(q -> 0) | 0.0132 | 3.5522 |
| mean pore radius / R | 0.451 | 1.078 |
| **Force-field fingerprint at the shared frame 0** | | |
| frame-0 PE (identical configuration in all 11) | 2093.6827 | 2093.6827 |
| frame-0 PE / cohort reference 2093.683 | 1 | 1.0 |
| frame-0 excess pressure | 1.6591 | 1.6591 |
| frame-0 virial channels [cons, diss, rand, squeeze, contact] | [-0.0013, -0.0042, 0.0513, 0.0018, 0] | [-0.0013, -0.0042, 0.0513, 0.0018, 0] |

## What is wrong

**All 150 frames after the first contain no positions of their own.** The file is a
valid, complete GSD with 151 frames, but `particles/position` exists only in frame 0, so
every later frame silently inherits it. Reading the trajectory gives 151 identical
copies of the starting configuration. No structural or dynamical quantity can be
measured from it.

To be clear about the verdict: the *simulation* behind this file is probably fine -- see
below -- but the *file* cannot be used to show that, and the task asks for a verdict on
the trajectory. I am calling it ANOMALOUS as a file defect, not as a physics defect.

## Evidence

1. **The chunk audit is unambiguous.** `particles/position`: present in 1 of 151 frames,
   inherited from frame 0. `particles/N`: same. By contrast `particles/velocity`,
   `particles/image`, `particles/typeid`, `particles/mass`, `particles/diameter` and all
   five logged quantities are present in all 151 frames and are *not* inherited.
2. **The positions are bitwise constant.** 150 of 150 later frames have positions exactly
   equal to frame 0; the radius of gyration of the solvent cloud is 6.4239058296680005
   in the first frame and the last; mean coordination is 0.0 and the number of clusters
   105 in every frame.
3. **But the physics underneath did evolve, and the two statements are incompatible.**
   The logged potential energy falls 2093.68 -> 1797.1 and the pressure 1.901 -> 1.322
   over the same 151 frames. A configuration that does not move cannot change its
   potential energy by 300. So it is the stored positions that are stale, not the
   simulation that was static.
4. **Velocities and image flags did evolve too.** They are written per frame; 28 of the
   105 colloids changed image flag at least once, implying net displacements of order the
   box size. The particles moved; the writer did not record where.

## Best guess at the cause

The GSD writer's `dynamic` list was set and omitted `'property'`. In this build
(`hoomd/write/gsd.py`, checked in the installed package) `dynamic` defaults to
`['property']`, and the categories are exactly:

- `'property'` -> `configuration/box`, **`particles/N`**, **`particles/position`**, `particles/orientation`
- `'momentum'` -> `particles/velocity`, `particles/angmom`, `particles/image`
- `'attribute'` -> `particles/types`, `particles/typeid`, `particles/mass`, `particles/charge`, `particles/diameter`, ...

and the docstring states that "the data in frame 0 is read when a quantity is missing in
frame *i*, so any fields not in `dynamic` are fixed for the entire trajectory". The two
chunks frozen in this file are `particles/position` and `particles/N` -- precisely and
only the `'property'` members -- while every `'momentum'` and `'attribute'` member is
dynamic. So the writer was given something like `dynamic=['momentum', 'attribute']`,
which silently drops positions from frames 1+. Since the default would have been
correct, this was an explicit override.

## Confidence

**High** on the mechanism. The chunk-presence pattern maps one-to-one onto the documented
category membership, and I verified the category lists against the installed 4.2.1 source
rather than from memory. **High** that nothing structural or dynamical can be recovered
from this file.

## What the file still tells me, and how far I trust it

The logged scalars are per-frame and genuine, and they look sound: kT = 0.1000 +/- 0.0012
with a late-quarter drift of -1.4e-4 (the flattest temperature in the cohort);
T(B)/T(A) = 0.957, no equipartition problem; Gaussian velocities (kurtosis 3.00 / 2.96);
COM momentum 4e-10; PE 2093.68 -> 1797.1, a drop of 297 that is close to file 2's 335 and
on the same relaxation curve; pressure 1.901 -> 1.322, mean 1.139 +/- 0.383, against file
2's 1.125 +/- 0.423; frame-0 PE and all five frame-0 virial channels identical to file 2's
to the digits printed. On the logged evidence this run had the same force field as file 2
and relaxed the same way, so I would expect the underlying trajectory to be a sound gel.

I want to be careful not to oversell that. "The energy trace resembles file 2's" is much
weaker evidence than the direct structural and dynamical checks I could run on the other
ten files, and it would not catch a defect that leaves energy and pressure intact -- which
is exactly what file 1 (no attraction: PE flat, pressure normal, no gel) and file 5
(normal energy, impossible pressure) demonstrate is possible in this cohort. Specifically,
from this file I **cannot** measure coordination, cluster count, largest-cluster fraction,
percolation, interpenetrating pairs, MSD, or any g(r) or S(q). The overlap check -- the
sharpest integrator test in the battery -- is exactly the one I cannot perform.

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
