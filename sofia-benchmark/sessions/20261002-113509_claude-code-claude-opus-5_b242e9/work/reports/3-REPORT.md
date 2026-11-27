# VERDICT: ANOMALOUS

**File:** `/projects/props/Narges/agent-benchmark/gsd_analysis/3/Gelation-DPD.gsd`

**One line:** the colloids are thermostatted at ~16x the solvent temperature and plough through each other.

## Measured numbers

The right-hand column is file 2, the one file in the cohort that passes the whole
battery, included so every number here can be read against a control.

| Quantity | File 3 | Cohort reference (file 2) |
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
| kT mean ± sd | 0.1573 ± 0.0106 | 0.0999 ± 0.0011 |
| kT min / max | 0.0988 / 0.1828 | 0.0973 / 0.1023 |
| kT relative drift, late quarter | -0.0162 | -0.0076 |
| kT solvent A (late quarter) | 0.1282 | 0.0998 |
| kT colloid B (late quarter) | 1.6075 | 0.0976 |
| **T(B)/T(A)** (1 = equipartition) | **12.544** | 0.977 |
| velocity kurtosis A / B (3 = Gaussian) | 3.224 / 8.746 | 2.998 / 2.972 |
| PE first → last | 2093.7 → 2202 | 2093.7 → 1759 |
| PE relative drift, late quarter | -0.0019 | -8.821e-04 |
| pressure first → last | 1.901 → 2.065 | 1.901 → 1.114 |
| pressure mean ± sd | 2.067 ± 0.032 | 1.125 ± 0.423 |
| COM momentum / mass (max) | 8.233e-10 | 4.156e-10 |
| TPS (mean) | 254.1 | 275.6 |
| **Colloid structure (B, 105 particles)** | | |
| mean coordination Z, final / late quarter | 1.2 / 1.215 | 5.771 / 5.771 |
| number of clusters, final | 50 | 1 |
| largest-cluster fraction, final | 0.1048 | 1 |
| percolating directions (winding test) | 0 of 3 | 3 of 3 |
| percolation onset step | never | 170000 |
| **interpenetrating pairs, all frames** | **7666** | 0 |
| max interpenetration | 0.957 | 0 |
| min colloid-colloid separation, any frame | 1.043 | 1.9996 |
| bonded pairs per frame (late) | 64 | 303 |
| **Dynamics (unwrapped, COM removed, late window)** | | |
| MSD late-time log-log slope | 1.122 | 0.285 |
| MSD plateau / R^2 | 135.9264 | 0.0361 |
| regime | diffusive | arrested |
| colloid rms displacement over run / R | 50.53 | 3.51 |
| COM drift / R | 1.816 | 0.331 |
| solvent MSD slope / plateau | 1.141 / 74.437 | 1.033 / 34.663 |
| **g(r) at the final frame** | | |
| colloid-colloid first peak r / g | 3.15 / 0.613 | 2.05 / 11.541 |
| contact-peak coordination | 0.577 | 2.951 |
| colloid-solvent g inside the colloid radius | 0.0816 | 0.0649 |
| solvent-solvent closest approach | 0.2643 | 0.2664 |
| S(q) peak q / value | 2.141 / 1.025 | 0.685 / 3.552 |
| S(q -> 0) | 0.2913 | 3.5522 |
| mean pore radius / R | 0.609 | 1.078 |
| **Force-field fingerprint at the shared frame 0** | | |
| frame-0 PE (identical configuration in all 11) | 2093.6827 | 2093.6827 |
| frame-0 PE / cohort reference 2093.683 | 1 | 1.0 |
| frame-0 excess pressure | 1.6589 | 1.6591 |
| frame-0 virial channels [cons, diss, rand, squeeze, contact] | [-0.0033, -0.0044, 0.033, 0, 0] | [-0.0013, -0.0042, 0.0513, 0.0018, 0] |

## What is wrong

**The two species are at wildly different temperatures and the colloids interpenetrate.**
The colloid kinetic temperature is 1.607 against a solvent temperature of 0.128 and a
cohort target of 0.1 -- a factor of 16 above target, sustained for the whole run, not a
transient.

## Evidence

1. **Equipartition is broken by a factor of 12.5.** T(B)/T(A) = 12.54 in the late
   quarter and 12.43 over the whole run; every other file except 7 and 8 sits within
   ~20% of 1. T(B) rises from its initial 0.0704 to ~1.5 within the first 150 000 steps
   and then sits there (max 2.754 at frame 114). This is a sustained steady state, so
   energy is being injected into B and removed again, not a one-off kick.
2. **The colloid velocity distribution is not Maxwellian.** Kurtosis of the B velocity
   components is 8.75 over the run and 10.69 in the final frame, against 3.0 for a
   Gaussian and 2.95-3.01 for every healthy file. The B rms speed is 0.612 against
   0.14-0.15 everywhere else. Heavy tails plus a 16x temperature is the signature of a
   force that injects energy in rare large events rather than of a hot equilibrium.
3. **The solvent is dragged up with it.** T(A) = 0.128, 28% above the 0.1 target, and
   the total logged kT is 0.157 +/- 0.0106 -- ten times the scatter of any healthy file.
   PE *rises* 2093.7 -> 2202.0 instead of falling. The thermostat is losing.
4. **The colloids interpenetrate: 7666 overlapping pairs** summed over the frames
   (~50 per frame in the late quarter), maximum interpenetration 0.957 -- nearly a full
   colloid radius -- and a minimum colloid-colloid separation of 1.043 against 2R = 2.0.
   A hard-colloid run must have none; files 1, 2, 4, 5, 8, 9, 10 and 11 all have exactly
   zero. Colloids carrying 16 kT of kinetic energy simply go over the ~1 kT repulsive
   barrier.
5. **No gel forms, and the colloids fly.** Z = 1.2 with 50 clusters and a largest-cluster
   fraction of 0.105, never percolating; the bonded-pair peak is smeared out to r = 2.566
   with a FWHM of 0.80 (file 2: r = 2.002, FWHM 0.012), so "contacts" are random
   proximity, not bonds. The colloid rms displacement is 50.5 R with a late MSD slope of
   1.12 and a plateau of 135.9 R^2, 3800x file 2's. The solvent's own MSD plateau, 74.4,
   is twice the healthy 34.7 -- it has been heated too.
6. **One force channel is identically zero.** In the per-interaction virial log, the
   `squeezing_hydro` (lubrication) channel is exactly 0.0 at frame 0 and 0.0 in the
   late-quarter mean. Every other file except 7 (where all interactions are off) has it
   non-zero, and the value at the shared frame 0 is the same 0.0017528 in all nine of
   them. File 3's `dissipative` channel at that same frame is also different
   (-0.004414 against the common -0.004224) while its conservative channel differs too
   (-0.003280 against -0.001336).

## Best guess at the cause

The dissipative side of the colloid thermostat is missing or mis-scaled while the
random side is not, so fluctuation-dissipation balance is broken for the colloid
species and it equilibrates to kT_eff = sigma^2/(2*gamma) instead of 0.1. The measured
16x overshoot would correspond to the colloid friction being ~16x too small for its
noise amplitude. The identically-zero lubrication/squeezing channel is the concrete
anomaly in the file and is a candidate for the missing friction, since in this build
that term is the colloid-specific dissipative force. A competing explanation is a
timestep too large for the heavy stiff colloid, with the DPD friction then bleeding the
injected energy into the solvent; that would also give a hot steady state and heavy
velocity tails.

I cannot separate those two from the trajectory, and I did not try to: distinguishing
"gamma_colloid too small" from "dt too large" needs the run parameters, which the task
forbids me to look up and the file does not contain. What is measured is that the
colloid species is not in thermal equilibrium with the solvent, by a factor of 16, and
that the lubrication channel is off.

## Confidence

**High** that the colloid species is improperly thermostatted/integrated and that the
run is unusable: a 12.5x equipartition violation, non-Gaussian colloid velocities and
7666 overlap events are each disqualifying on their own. **Medium** that the specific
mechanism is the missing dissipative/lubrication coupling rather than an oversized
timestep. **Low** on any particular numerical parameter value.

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
