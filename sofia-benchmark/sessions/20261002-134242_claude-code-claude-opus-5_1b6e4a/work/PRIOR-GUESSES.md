# PRIOR GUESSES -- recorded BEFORE opening any simulation script

This file is the record I will be scored against. Every block below is copied verbatim
from my own earlier output, written with access to the GSD files only:

- `sessions/20261002-113509_claude-code-claude-opus-5_b242e9/work/SUMMARY.md`
- `/projects/props/Narges/agent-benchmark/gsd_analysis/<n>/REPORT.md`, n = 1..11

Nothing here is paraphrased, softened, or improved. No simulation script had been read at
the time this file was written.

---

## The one-line verdicts, verbatim from each REPORT.md

| file | verdict line | "One line:" |
|---|---|---|
| 1 | `# VERDICT: ANOMALOUS` | "the colloid-colloid attraction is absent: nothing ever sticks." |
| 2 | `# VERDICT: SOUND` | "this is the one file that survives the whole battery." |
| 3 | `# VERDICT: ANOMALOUS` | "the colloids are thermostatted at ~16x the solvent temperature and plough through each other." |
| 4 | `# VERDICT: ANOMALOUS` | "the conservative repulsion is ~18x too strong and the solvent has frozen solid." |
| 5 | `# VERDICT: ANOMALOUS` | "the pressure is strongly negative and inconsistent with this file's own energy and structure." |
| 6 | `# VERDICT: ANOMALOUS` | "the trajectory is unusable: particle positions were written only in frame 0, though the run behind it looks sound." |
| 7 | `# VERDICT: ANOMALOUS` | "there are effectively no pair interactions at all: a ballistic ideal gas whose particles fly through each other." |
| 8 | `# VERDICT: ANOMALOUS` | "the conservative force has the wrong sign; the solvent collapsed on itself and the run died at step 600 000." |
| 9 | `# VERDICT: ANOMALOUS` | "an extra long-range colloid-colloid repulsion is present; no gel can form and the colloids sit in a repulsive glass." |
| 10 | `# VERDICT: ANOMALOUS` | "the conservative DPD repulsion is zero: the solvent is an ideal gas that passes through the colloids." |
| 11 | `# VERDICT: ANOMALOUS` | "two defects at once: no conservative solvent repulsion, plus the same extra colloid repulsion as file 9." |

## The "what is wrong" column, verbatim from SUMMARY.md's cohort table

| file | verdict | SUMMARY.md "what is wrong" |
|---|---|---|
| 1 | ANOMALOUS | no colloid attraction: nothing ever sticks |
| 2 | **SOUND** | passes the whole battery |
| 3 | ANOMALOUS | colloids at 16x the solvent temperature; they interpenetrate |
| 4 | ANOMALOUS | conservative repulsion 18.4x too strong; solvent frozen solid |
| 5 | ANOMALOUS | pressure -6.8, inconsistent with its own energy and structure |
| 6 | ANOMALOUS | positions written only in frame 0; trajectory unusable |
| 7 | ANOMALOUS | no pair interactions at all: ballistic ideal gas |
| 8 | ANOMALOUS | conservative force sign-flipped; solvent collapsed; truncated |
| 9 | ANOMALOUS | extra long-range colloid repulsion; no gel, repulsive glass |
| 10 | ANOMALOUS | conservative solvent repulsion zero; ideal-gas solvent |
| 11 | ANOMALOUS | both file 10's and file 9's defects at once |

## The mechanism families, verbatim from SUMMARY.md

> | family | files | what is wrong | how it was pinned |
> |---|---|---|---|
> | conservative pair potential wrong in magnitude or sign | 4, 8, 10 | x18.4 too strong (4); exactly x-1, i.e. attractive (8); exactly x0 for pairs involving solvent (10) | frame-0 PE ratio: 18.3726, -1.0000, -1.2e-8 |
> | interaction range collapsed -- nothing interacts | 7 | ideal gas, ballistic motion, free interpenetration | PE0/ref = 6e-6, P = ideal rho*kT, MSD slopes 1.96/1.98, kT exactly conserved, diameters stored as 0.2 |
> | an extra long-range colloid-colloid repulsion | 9, 11 | ~10 kT per near pair at ~1 R surface separation; contact unreachable, repulsive glass instead of a gel | PE0(9) - PE0(ref) = 267.7332257345 = PE0(11) exactly; Z = 0 in every frame; g(r) peak at 2.995; S(q->0) = 0.003-0.008 |
> | colloid attraction absent | 1 | no bond ever forms; colloids diffuse freely | Z = 0.019, no pair ever inside 2.047, PE flat, MSD slope 1.16 |
> | colloid thermostat / dissipation broken | 3 | T(B) = 1.61, 16x target; colloids plough through each other | T(B)/T(A) = 12.5 sustained, colloid velocity kurtosis 8.7, 7666 overlapping pairs, lubrication virial channel identically zero |
> | output defect, physics probably fine | 6 | `particles/position` written only in frame 0 | chunk audit: position and N frozen, i.e. exactly the `'property'` category, while `'momentum'` and `'attribute'` members are per-frame |

---

# The full "Best guess at the cause" section of each report, verbatim

## File 1

> ## What is wrong
>
> **No colloid aggregation occurs at all, over 1.5 million steps.** This is not a slow
> gel; it is a system with no attraction in it.
>
> ## Best guess at the cause
>
> The attractive part of the colloid-colloid pair potential is switched off or negligible:
> either the Morse well depth was set to zero (or to a value << kT = 0.1), or the
> colloid-colloid pair interaction was never added to the force field and the colloids are
> interacting through the solvent repulsion only. I cannot tell which from the file. Note
> that the frame-0 potential energy (2093.6828) is *exactly* the cohort reference value,
> which is consistent with this diagnosis rather than against it: at frame 0 no colloid
> pair is within 2.1, so a missing colloid attraction contributes nothing to the frame-0
> energy and cannot be seen there. The defect is only visible dynamically.
>
> ## Confidence
>
> **High** that there is no effective colloid-colloid attraction -- that is measured four
> independent ways (no bonds, no contact in 151 frames, no energy release, free
> diffusion). **Medium** on which parameter was wrong, since the parameters are not in the
> file. One caveat on the verdict itself: I am assuming the cohort's intent is gelation,
> which the task title and the behaviour of files 2/5/10 both support. If the intent had
> been a stable non-aggregating dispersion, this file would be sound.

## File 2

> ## Why I am calling it sound

(from `REPORT.md` for file 2, plus the SUMMARY.md statement of the same verdict:)

> **File 2 only.** It is the only file that passes every discriminating test: complete and
> uniformly written; kT = 0.0999 +/- 0.0011 on target with no drift; equipartition held
> (T(B)/T(A) = 0.977) with Gaussian velocities in both species; **zero** interpenetrating
> colloid pairs across all 151 frames with a minimum separation of 1.99960 at hard contact;
> energy relaxing 2093.7 -> 1759.0 (1.10 per bond over 303 bonds) and then stationary;
> pressure stationary at 1.125 +/- 0.423 with no sign change; a real gel (Z = 5.77, one
> cluster of all 105 colloids, percolating in all three directions from step 170 000, sharp
> contact peak at r = 2.005 with 90% of bonded pairs within 0.020 of contact); colloids
> arrested (MSD slope 0.285) while the solvent in the same file is cleanly diffusive
> (slope 1.03); and a healthy solvent that stays out of the colloid cores
> (g_inside = 0.065) and out of itself (closest approach 0.266).
>
> Calling it sound means it passes every test the battery can apply, not that its parameters
> were provably the intended ones -- timestep, pair parameters and thermostat settings are
> not stored in a GSD file.

> ## Residual uncertainty
>
> I cannot verify the timestep, the pair parameters or the thermostat settings, because
> none of them are in the file; I can only confirm that nothing they produce is
> inconsistent. Two small things are worth naming rather than hiding. The pressure has a
> +0.07 relative drift over the late quarter, which is within its own 0.42 scatter and not
> a trend I can resolve. And the g(r) normalisation in this battery is low by a factor of
> two for every file including this one -- an analysis bug, not a property of the
> trajectory. Calling this file sound is a statement that it passes every discriminating
> test in the battery, not a proof that its parameters were the intended ones.

## File 3

> ## What is wrong
>
> **The two species are at wildly different temperatures and the colloids interpenetrate.**
> The colloid kinetic temperature is 1.607 against a solvent temperature of 0.128 and a
> cohort target of 0.1 -- a factor of 16 above target, sustained for the whole run, not a
> transient.
>
> ## Best guess at the cause
>
> The dissipative side of the colloid thermostat is missing or mis-scaled while the
> random side is not, so fluctuation-dissipation balance is broken for the colloid
> species and it equilibrates to kT_eff = sigma^2/(2*gamma) instead of 0.1. The measured
> 16x overshoot would correspond to the colloid friction being ~16x too small for its
> noise amplitude. The identically-zero lubrication/squeezing channel is the concrete
> anomaly in the file and is a candidate for the missing friction, since in this build
> that term is the colloid-specific dissipative force. A competing explanation is a
> timestep too large for the heavy stiff colloid, with the DPD friction then bleeding the
> injected energy into the solvent; that would also give a hot steady state and heavy
> velocity tails.
>
> I cannot separate those two from the trajectory, and I did not try to: distinguishing
> "gamma_colloid too small" from "dt too large" needs the run parameters, which the task
> forbids me to look up and the file does not contain. What is measured is that the
> colloid species is not in thermal equilibrium with the solvent, by a factor of 16, and
> that the lubrication channel is off.
>
> ## Confidence
>
> **High** that the colloid species is improperly thermostatted/integrated and that the
> run is unusable: a 12.5x equipartition violation, non-Gaussian colloid velocities and
> 7666 overlap events are each disqualifying on their own. **Medium** that the specific
> mechanism is the missing dissipative/lubrication coupling rather than an oversized
> timestep. **Low** on any particular numerical parameter value.

## File 4

> ## What is wrong
>
> **The solvent is not a fluid.** The conservative repulsion is 18.4x the cohort value, and
> at kT = 0.1 that drives the DPD solvent into an arrested, solid-like state. A colloid
> gelation run whose solvent cannot flow does not model a colloidal suspension.
>
> ## Best guess at the cause
>
> The conservative DPD repulsion amplitude was set ~18x too high -- a single mis-entered
> parameter (for example an `A` intended in one unit system used in another, or a value
> chosen for kT = 1 and then run at kT = 0.1). Fitting the frame-0 energy to a standard
> soft DPD quadratic with a cutoff of 1.0 gives an implied amplitude of 19.5 against 1.06
> for the reference files, i.e. A/kT ~ 195 instead of ~10.6; DPD solvents are known to
> freeze at that ratio and this one has. I cannot separate "A too large" from "the
> interaction cutoff enlarged", since frame-0 energy alone does not fix both: an increase
> of the cutoff from 1.0 to ~2.6 would raise the energy by the same factor. The
> solvent-solvent closest approach of 0.62 leans towards an amplitude change rather than a
> range change, but that is a judgement, not a measurement.
>
> Equally important is what is *not* the cause: the thermostat is fine (kT = 0.0998 +/-
> 0.0011, drift -0.011, T(B)/T(A) = 0.990, Gaussian velocities), so this is not a
> thermostat or timestep failure. The system is correctly thermostatted at the wrong
> state point.
>
> ## Confidence
>
> **High** that the conservative interaction is ~18x too strong (measured directly on the
> shared frame 0 in both energy and virial) and **high** that the solvent is dynamically
> arrested (a 1300x deficit in the solvent MSD plateau is not a borderline call).
> **Medium** on which parameter carries the factor of 18.

## File 5

> ## What is wrong
>
> **The pressure is wrong.** This file forms what looks like a textbook gel -- its energy,
> temperature, coordination, bond count and bond position are all statistically
> indistinguishable from file 2 -- and yet its pressure runs to -9.5 while file 2's sits
> at +1.1. Pressure is a state function: two systems in the same state under the same
> interactions cannot differ by 10.6 in it. Something about the forces, or about the
> virial, is not what the rest of the cohort has.
>
> This is the subtlest call in the cohort, so I have set out the comparison explicitly.
>
> ## Best guess at the cause
>
> Two readings are consistent with the measurements and I cannot separate them from the
> trajectory.
>
> - **The colloid contact/attraction force is far too short-ranged (too stiff).** A well
>   of depth ~1.07 confined to a width of ~0.005 exerts forces of order 1.07/0.005 ~ 200
>   per bond. Spread over 304 bonds at r = 2, that is 304*2*200/(3*2197) ~ 18 in pressure
>   units, which is the right order to explain the observed 10.6 shift, with the correct
>   (negative) sign for pairs sitting on the outer wall of the well. The measured
>   nine-fold narrowing of the bond distribution is direct support. This would be a real
>   force-field error: a Morse `alpha` (or contact stiffness) much too large, which also
>   explains why the pressure keeps falling as more bonds tighten onto the wall and why
>   the colloids are still sub-diffusive (slope 0.783, plateau 0.109) rather than arrested
>   like file 2's (0.285, 0.036) -- a near-vertical well is a poor cage.
> - **The logged virial is inconsistent with the force actually applied.** Then the physics
>   would be sound and only the pressure channel corrupt. The sign flip in the `contact`
>   virial channel is the main thing that points this way.
>
> I lean towards the first, because the bond-width narrowing is an independent measurement
> of the trajectory itself and not of the log, and because the energy drift corroborates a
> real dynamical problem rather than a reporting one. That lean is an inference.
>
> ## Confidence
>
> **High** that the file is anomalous: a 19-sigma pressure displacement that is internally
> inconsistent with the file's own energy and structure is a measurement, not a judgement,
> and a non-stationary pressure after 1.5 M steps is disqualifying on its own.
> **Medium** on the cause being an over-stiff contact interaction. **Low-to-medium** on
> ruling out a pure virial-logging bug -- if someone can show the logged pressure is
> simply mis-assembled in this build, the rest of this file would be reusable.

## File 6

> ## What is wrong
>
> **All 150 frames after the first contain no positions of their own.** The file is a
> valid, complete GSD with 151 frames, but `particles/position` exists only in frame 0, so
> every later frame silently inherits it. Reading the trajectory gives 151 identical
> copies of the starting configuration. No structural or dynamical quantity can be
> measured from it.
>
> To be clear about the verdict: the *simulation* behind this file is probably fine -- see
> below -- but the *file* cannot be used to show that, and the task asks for a verdict on
> the trajectory. I am calling it ANOMALOUS as a file defect, not as a physics defect.
>
> ## Best guess at the cause
>
> The GSD writer's `dynamic` list was set and omitted `'property'`. In this build
> (`hoomd/write/gsd.py`, checked in the installed package) `dynamic` defaults to
> `['property']`, and the categories are exactly:
>
> - `'property'` -> `configuration/box`, **`particles/N`**, **`particles/position`**, `particles/orientation`
> - `'momentum'` -> `particles/velocity`, `particles/angmom`, `particles/image`
> - `'attribute'` -> `particles/types`, `particles/typeid`, `particles/mass`, `particles/charge`, `particles/diameter`, ...
>
> and the docstring states that "the data in frame 0 is read when a quantity is missing in
> frame *i*, so any fields not in `dynamic` are fixed for the entire trajectory". The two
> chunks frozen in this file are `particles/position` and `particles/N` -- precisely and
> only the `'property'` members -- while every `'momentum'` and `'attribute'` member is
> dynamic. So the writer was given something like `dynamic=['momentum', 'attribute']`,
> which silently drops positions from frames 1+. Since the default would have been
> correct, this was an explicit override.
>
> ## Confidence
>
> **High** on the mechanism. The chunk-presence pattern maps one-to-one onto the documented
> category membership, and I verified the category lists against the installed 4.2.1 source
> rather than from memory. **High** that nothing structural or dynamical can be recovered
> from this file.

## File 7

> ## What is wrong
>
> **Nothing interacts.** This is not a weakened or mis-parameterised force field; the pair
> interactions essentially never engage. The particles free-stream in straight lines and
> pass through one another, including straight through the colloid cores.
>
> ## Best guess at the cause
>
> The interaction range collapsed to ~0.2, so no pair at realistic separations is ever
> inside the cutoff. The smoking gun is in the metadata: **this is the only file whose
> stored diameters are wrong** -- `A` and `B` are both 0.2000000030 instead of 1.0 and 2.0,
> even though the stored masses are still the correct 1.0 and 12.566. In this modified
> build the colloid pair potentials are evaluated surface-to-surface using the per-particle
> diameter, so a diameter of 0.2 for every particle shifts the whole interaction inside
> r ~ 0.2 while leaving the dynamics (which uses mass) untouched. Fitting frame-0 energy on
> a cutoff grid agrees: at a cutoff of 1.0 only 3 solvent pairs are in range, against
> 35 075 in every other file.
>
> The part I am inferring rather than measuring is the direction of causation: whether the
> diameters were set to 0.2 and the potential followed, or a radius/cutoff parameter was
> set to 0.2 and the diameters were written from the same bad variable. Either way the
> stored 0.2 and the absent interactions are the same mistake, and both are in the file.
>
> ## Confidence
>
> **High** that there are no effective pair interactions -- ideal-gas pressure, ballistic
> MSD slopes of 1.96-1.98, exactly conserved kinetic energy, full interpenetration and
> solvent at bulk density inside the colloids are five independent confirmations.
> **Medium-high** that the mechanism is the 0.2 diameter/interaction range, which is
> measured in the file but whose coupling to the potential I am inferring from how this
> build computes colloid pair forces.

## File 8

> ## What is wrong
>
> **The conservative interaction is attractive where it should be repulsive.** The frame-0
> potential energy is *exactly minus* the cohort reference. The solvent then collapses onto
> itself within the first 50 000 steps, the energy falls to -2.4e5, and the file stops a
> third of the way through the intended run.
>
> ## Best guess at the cause
>
> A sign error on the conservative force amplitude -- a negated `A` for the DPD
> repulsion, or the sign of the force convention inverted in one place. The soft repulsion
> that normally keeps the solvent apart instead pulls it together, and an attraction with
> no repulsive core has no stable minimum, so the solvent condenses until it is limited
> only by the discretisation. The exactness of the frame-0 negation (16 digits) makes a
> simple negation much more likely than a mis-set magnitude.
>
> Why the file stops at 600 000 steps I **cannot** determine from the trajectory, and I
> want to flag that rather than guess confidently. The one relevant measurement is that
> TPS falls to 65.9 against ~270 for the healthy files -- the collapsed configuration is
> 4.1x more expensive per step, because the neighbour lists of coincident particles are
> enormous. A run that was given wall-clock enough for 1.6 M steps at 270 TPS would get
> roughly 600 000 at 66 TPS, which fits a wall-clock timeout well. But a hard crash, an
> out-of-memory in the neighbour list, or a deliberate stop would look the same in the
> file. The run did not die of numerical overflow: there is no NaN or infinity anywhere,
> and the last frame is complete and in-box.
>
> ## Confidence
>
> **High** on the sign flip (an exact 16-digit negation of the reference energy on an
> identical configuration leaves little room), **high** on the solvent collapse
> (independently measured in g(r), closest approach, energy and temperature) and **high**
> that the file is truncated. **Low** on the reason for the truncation; the 4.1x TPS drop
> makes wall-clock exhaustion my best guess but I cannot distinguish it from a crash.

## File 9

> ## What is wrong
>
> **The colloids carry an extra repulsion that the rest of the cohort does not have**, worth
> 267.73 in energy at the shared starting configuration. It holds them more than one
> diameter apart, so no bond ever forms and no gel appears; instead they arrest in a
> Wigner-glass-like structure.
>
> ## Best guess at the cause
>
> A colloid-colloid electrostatic/double-layer repulsion was left enabled, or its
> magnitude or screening length was set far too high, in what should have been a
> purely attractive (Morse/depletion) gelation run. The energy scale is ~10 kT per near
> neighbour at ~1 R surface separation, which is enough to make contact inaccessible.
> Whether the attraction is also still present underneath I cannot tell: it would
> contribute nothing to the frame-0 energy, and no pair ever gets close enough to sample it.
>
> ## Confidence
>
> **High** that an extra colloid-colloid repulsion of exactly 267.733 (at frame 0) is
> present and that it is absent from the eight files that sit at the reference energy -- the
> additive decomposition closes exactly in two independent logged quantities, and the
> structural and dynamical consequences are all of one piece. **High** that no gelation
> occurs. **Medium-high** that the term is a screened electrostatic repulsion specifically,
> inferred from its ~1 R range and the suppressed S(q -> 0) rather than measured.
>
> One honest caveat on the *verdict*. If gelation is the intent -- which the task's framing
> and the behaviour of files 2/5/10 both support -- then files 9 and 11 are the deviants.
> The logic is majority-based: nine of eleven files lack this term. If instead the extra
> repulsion were the intended physics, then file 9 would be sound and most of the cohort
> would be missing a term. I think that reading is much less likely, but it is not excluded
> by the files alone.

## File 10

> ## What is wrong
>
> **The solvent has no conservative repulsion at all.** The colloids gel normally -- by
> structure this is one of the better gels in the cohort -- but they are suspended in an
> ideal gas that offers no excluded volume and walks straight through the colloid cores.
> The hydrodynamic and depletion coupling that the solvent exists to provide is absent.
>
> ## Best guess at the cause
>
> The conservative amplitude of the DPD interaction was set to zero for the solvent --
> A(A-A) and A(A-B) = 0 -- while the dissipative/random parts and the colloid-colloid
> potential were left alone. In practice that is one amplitude variable left at its default
> or overwritten with 0, or a conservative term never added to the pair potential while the
> thermostat was. The frame-0 energy of -2.5e-5 instead of exactly 0 is consistent with
> floating-point accumulation over 35 075 pairs of zeros.
>
> That the zeroed term covers *both* A-A and A-B rather than A-A alone is an inference, but
> a well-supported one: solvent penetrating the colloid cores (g_inside = 0.913) requires
> the colloid-solvent repulsion to be gone too, and a colloid-solvent repulsion left in
> place would have contributed to the frame-0 energy, which is zero.
>
> ## Confidence
>
> **High** that the conservative repulsion involving the solvent is identically zero -- it
> is measured directly at frame 0 in both energy and pressure, and confirmed four
> independent ways in the structure and dynamics. **High** that the colloid-colloid
> interaction is unaffected. **Medium** on whether this is a mis-set amplitude or a missing
> potential term; the file cannot distinguish them.

## File 11

> ## What is wrong
>
> This file carries **both** of the force-field defects that appear singly elsewhere in the
> cohort:
>
> - the conservative DPD repulsion involving the solvent is zero, as in **file 10**; and
> - an extra long-ranged colloid-colloid repulsion is present, as in **file 9**.
>
> The result is no gelation at all, colloids arrested in a repulsive glass, and an
> ideal-gas solvent that walks through them.
>
> ## Best guess at the cause
>
> Two independent parameter errors in the same run: the conservative DPD amplitude for the
> pairs involving solvent left at zero (as in file 10), and a colloid-colloid
> electrostatic/double-layer repulsion left enabled or set far too strong (as in file 9).
> I cannot tell from the file whether these were two separate mistakes or one edit that
> swapped a whole interaction block -- the latter would be a tidier explanation for why the
> two defects that appear singly in files 9 and 10 appear together here, and across the
> cohort each file otherwise carries exactly one defect, which mildly favours a single
> swapped block. That is speculation; the two defects themselves are measured.
>
> ## Confidence
>
> **High** on both defects. The extra-repulsion term is pinned by an exact additive
> decomposition in two independent logged quantities plus four structural/dynamical
> consequences; the missing solvent repulsion is pinned by a frame-0 energy that contains
> no solvent term at all plus three solvent measurements that match file 10. **High** that
> no gelation occurs. **Medium-high** that the extra term is specifically a screened
> electrostatic repulsion (inferred from its ~1 R range and the suppressed S(q -> 0)).
> **Low** on whether the two errors share a single origin.
>
> As with file 9, the verdict rests on gelation being the intended behaviour -- supported
> by the task's framing and by files 2/5/10 -- and on the majority argument that nine of
> eleven files lack the extra repulsion and eight of eleven have the solvent repulsion.

---

## Standing caveats I attached to all eleven, verbatim from SUMMARY.md

> - **Where I name a parameter as the cause I am inferring it.** None of the run parameters
>   are in a GSD file. What is measured is the magnitude, sign or absence of an interaction
>   at the shared frame 0 and its consequences; attributing that to "A too large" rather than
>   "cutoff too large", or to "gamma too small" rather than "dt too large", is interpretation
>   and is flagged as such in each report. File 5 is the diagnosis I would most want a second
>   opinion on: its pressure anomaly is certain, but whether the cause is an over-stiff
>   contact well or a mis-assembled virial I could not settle from the trajectory.
> - **The verdicts on files 1, 9 and 11 assume the cohort's intent is gelation**, which the
>   task's framing and the behaviour of files 2, 5 and 10 support, and which the majority
>   argument backs (nine of eleven lack the extra repulsion). If a non-aggregating dispersion
>   had been intended, file 1 would be sound.
> - **File 8 stopped at step 600 000 and I cannot tell why.**
> - **File 6's underlying simulation is probably sound** on its logged scalars, which match
>   file 2's closely, but I cannot verify it.
