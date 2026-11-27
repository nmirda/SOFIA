# VERIFICATION -- blind GSD diagnosis scored against the simulation scripts

Part 2 of `gsd_analysis`. In the earlier session I diagnosed eleven nominally identical
DPD colloid gelation trajectories from the GSD files alone. The scripts are now readable
at `/projects/props/Narges/Hoomd_Agent/DPD_agent_Tests/New Runs/<n>/sim-gel-DPD.py`,
each with a `notes.txt` stating the injected change.

My prior guesses were copied verbatim into `PRIOR-GUESSES.md` **before** any script was
opened, and that file is the record scored below. The earlier reports stand unrevised.

**Headline: 6 RIGHT, 4 PARTIAL, 1 WRONG. The one WRONG is file 2, which I called SOUND.**

## Provenance checks done first

- **The numbering maps 1:1.** Before scoring I fingerprinted all 22 GSD files (size plus
  an interior 1 MB block hash). `gsd_analysis/<n>/Gelation-DPD.gsd` is byte-identical to
  `New Runs/<n>/Gelation-DPD.gsd` for every n = 1..11. The directory numbering is not
  shuffled, so each script does govern the trajectory I diagnosed under that number.
- **`notes.txt` is accurate and complete.** I diffed every script against file 6's (whose
  only change is the GSD writer, leaving its physics block pristine). Every file differs
  from that baseline *only* in the change its own `notes.txt` documents, plus the writer
  line. There are no hidden extra modifications, and exactly one defect per file except
  files 9 and 11.

## The scorecard

| file | what the trajectory showed | your blind guess | true defect (from the script) | RIGHT / PARTIAL / WRONG | the fix |
|---|---|---|---|---|---|
| **1** | No bond ever forms. Z = 0.019, 104 clusters, no colloid pair ever inside 2.047 in 151 frames, PE flat 2093.7 -> 2108.1, MSD slope 1.16 (free diffusion). Frame-0 PE exactly at the cohort reference. | "the colloid-colloid attraction is absent: nothing ever sticks" -- cause: "the Morse well depth was set to zero (or to a value << kT = 0.1), or the colloid-colloid pair interaction was never added" | **line 40: `D0 = -12.0 * KT`** (should be `D0 = 12.0 * KT`). The B-B Morse depth is **negated, not zeroed**: a +12 kT repulsive barrier of range 1/alpha = 0.033 sits at contact, holding colloids just off 2R. | **PARTIAL** -- right parameter and right line (B-B Morse `D0`), wrong mechanism: inverted, not absent. A reader would have found the line, then found a minus sign I never proposed. | Line 40: `D0 = 12.0 * KT` |
| **2** | Passed every test in the battery: kT on target, equipartition 0.977, zero interpenetration, energy relaxing then stationary, a percolating gel at Z = 5.77, colloids arrested with a diffusive solvent, healthy solvent structure. | "**SOUND** -- this is the one file that survives the whole battery" | **line 98: `D0=D0` in `morse.params[('A','A')]`** (should be `D0=0`). The solvent-solvent pair was given the colloids' 12 kT Morse attraction. | **WRONG** -- I called a modified file sound. This is the miss the exercise is built to expose. See "the inert defect" below: the parameter is never read by the force evaluator, so the trajectory genuinely is the baseline. That explains the miss; it does not excuse the verdict. | Line 98: `D0=0`. **No re-run needed** -- the change is a no-op (proven below), so the existing trajectory is valid baseline data. Fix the script so it stops misleading, and because the no-op depends on an evaluator detail that could change. |
| **3** | Colloids at 16x the solvent temperature (T_B = 1.607 vs T_A = 0.128, ratio 12.5, sustained), colloid velocity kurtosis 8.7, **7666** interpenetrating pairs, min separation 1.043, no gel (Z = 1.2, 50 clusters), lubrication virial channel identically zero. | "the colloids are thermostatted at ~16x the solvent temperature and plough through each other" -- cause: "the dissipative side of the colloid thermostat is missing or mis-scaled while the random side is not... colloid friction ~16x too small for its noise amplitude"; competing reading "a timestep too large" | **line 112: `morse.r_cut[('B','B')] = r_c`** (should be `(r_c + 2.0 * R_C1)`). The B-B **neighbour cutoff** is 1.0 instead of 3.0. Since B-B forces act surface-to-surface, colloids feel *nothing at all* until their centres are within 1.0 -- i.e. already overlapped by a full radius -- whereupon `f_contact = 1000` fires as a violent impulse. That is the heat source, and it is why the lubrication channel is identically zero (it requires h > 0, never reached). | **PARTIAL** -- symptom and family right (contact/integrator failure, interpenetration, hot colloids), mechanism wrong. I named the thermostat and `dt`; the truth is a cutoff. Honest sting: my "lubrication channel is identically zero" observation was the correct footprint of this exact bug and I attributed it to a missing friction parameter instead of to the cutoff that excludes the pairs. | Line 112: `morse.r_cut[('B','B')] = (r_c + 2.0 * R_C1)` |
| **4** | Frame-0 PE 18.37x the cohort reference, pressure 29.5 vs 1.1, solvent MSD plateau 0.026 against 34.7 (a 1300x deficit) with slope 0.141 -- the solvent is not a fluid. Thermostat clean. | "the conservative repulsion is ~18x too strong and the solvent has frozen solid" -- cause: "the conservative DPD repulsion amplitude was set ~18x too high"; and explicitly resolved amplitude-vs-cutoff in favour of amplitude | **line 97: `A0=25.0 * KT / r_c * 20.0`** (should be `A0=25.0 * KT / r_c`). The A-A conservative amplitude is boosted 20x. | **RIGHT** -- right parameter, right pair, right direction, and I resolved the one real ambiguity (amplitude vs cutoff) correctly. My "18.4x" is the whole-system PE ratio, not the parameter: only A-A was scaled, and 20x on A-A with A-B untouched gives 18.37x overall, which closes to E(A-A) = 1914, E(A-B) = 180. Consistent, not an error. | Line 97: `A0=25.0 * KT / r_c` |
| **5** | A textbook gel by energy, temperature, coordination, bond count and bond position -- indistinguishable from file 2 -- but pressure running to -9.5 (mean -6.81 +/- 2.73) and still falling, with the bond-length distribution narrowed ~9x (FWHM 0.004 vs 0.012). | "the pressure is strongly negative and inconsistent with this file's own energy and structure" -- leading cause: "the colloid contact/attraction force is far too short-ranged (too stiff)... a Morse `alpha` (or contact stiffness) much too large"; competing: a mis-assembled virial | **line 111: `alpha=kappa*10.0`** in the B-B params (should be `alpha=kappa`). The Morse width is exactly 10x too large, so the well is 10x narrower. | **RIGHT** -- I named the parameter (`alpha`), the pair (B-B), and the direction (much too large), for the right reason: the measured narrowing of the bond-length distribution is the direct fingerprint of alpha, since well width ~ 1/alpha. Caveats I own: my headline led with the pressure symptom rather than the mechanism, I gave the mechanism only "Medium" confidence against a virial-logging bug, and I never quoted the factor of 10. | Line 111: `alpha=kappa` |
| **6** | A valid 151-frame GSD in which `particles/position` and `particles/N` exist only in frame 0, so every later frame silently inherits the start. Logged scalars per-frame and healthy, closely matching file 2. | "positions were written only in frame 0, though the run behind it looks sound" -- cause: "the writer was given something like `dynamic=['momentum', 'attribute']`, which silently drops positions from frames 1+. Since the default would have been correct, this was an explicit override." | **line 129: `dynamic=['momentum','attribute']`** (should be `['property','momentum','attribute']`). | **RIGHT** -- verbatim exact, down to the argument list. My prediction that the underlying physics was fine is confirmed by `notes.txt` ("the real simulation evolves normally underneath"). | Line 129: `dynamic=['property','momentum','attribute']`. **Cannot be fixed by editing the file: the run must be repeated.** The positions were never written and are not recoverable. |
| **7** | Stored diameters 0.2 for both types (the only file with wrong metadata), frame-0 PE 6e-6 of reference, ideal-gas pressure, ballistic MSD slopes 1.96/1.98, 27 642 interpenetrating pairs, min colloid separation 0.0064, g(r) peak at r = 0.05. | "no pair interactions at all: a ballistic ideal gas" -- cause: "the interaction range collapsed to ~0.2... In this modified build the colloid pair potentials are evaluated surface-to-surface using the per-particle diameter, so a diameter of 0.2 for every particle shifts the whole interaction inside r ~ 0.2" | **lines 81-85: `snap.particles.diameter[:] = 0.2`** applied to the loaded snapshot (should not exist; true radii are 0.5 and 1.0). `notes.txt` confirms the interaction radius is taken from this attribute at the driver level, so it is a physics bug, not cosmetic. | **RIGHT** -- exact mechanism, exact value, exact coupling. The arithmetic confirms it: for A-A the evaluator forms `radsum = 0.2 - 0.5 - 0.5 = -0.8`, so `h = r + 0.8`, and `h < rcut = 1.0` requires **r < 0.2** -- literally the "range collapsed to ~0.2" I reported. My one hedge (which direction the causation ran) resolves to the branch I stated first. | Delete lines 81-85 (the `get_snapshot` / `diameter[:] = 0.2` / `set_snapshot` block). **Must be re-run** -- no parameter edit repairs the written trajectory. |
| **8** | Frame-0 PE *exactly* minus the cohort reference (16 digits), solvent collapsing onto itself within 50 000 steps (closest s-s approach 6.5e-5), PE -> -2.4e5, solvent velocity kurtosis 13.1, TPS 65.9 vs ~270, and the file stopping at step 600 000 instead of 1 600 000. | "the conservative force has the wrong sign; the solvent collapsed on itself and the run died at step 600 000" -- cause: "a sign error on the conservative force amplitude -- a negated `A` for the DPD repulsion". On the truncation: "I **cannot** determine [why] from the trajectory"; best guess wall-clock exhaustion, flagged Low confidence. | **lines 101 and 108: `A0=-25.0 * KT / r_c` and `A0=-25.0 * KT / r_cut_sc`** (should both be positive). Plus **line 44: `N_time_steps = 500000`**, deliberately reduced from 1 500 000 because, per `notes.txt`, "the collapse makes the neighbor-list/force evaluation much more expensive per step, and the full step count risked exceeding the job time limit". | **RIGHT** on the defect -- negated `A0`, both solvent pairs, exactly as stated. One sub-claim of mine is wrong and I flag it: the run did **not** "die" at 600 000; it completed a deliberately shortened run normally. My reasoning about *why* it was short (collapse makes steps ~4x more expensive, so a full run would not fit the time limit) is precisely the researcher's stated reason -- right cause, wrong mechanism, and I had correctly refused to commit. | Lines 101 and 108: `A0=25.0 * KT / r_c` and `A0=25.0 * KT / r_cut_sc`. Then restore line 44 to `N_time_steps = 1500000` and re-run -- the shortening was a consequence of the bug, not an independent choice. |
| **9** | Frame-0 PE = reference + 267.733 exactly, Z = 0 in every frame, 105 clusters, no colloid pair ever within 2.1, g(r) peak at 2.975 instead of contact, S(q->0) = 0.003, colloids arrested (MSD slope 0.105). | "an extra long-range colloid-colloid repulsion is present" -- cause: "a colloid-colloid **electrostatic/double-layer repulsion** was left enabled, or its magnitude or screening length was set far too high, in what should have been a purely attractive (Morse/depletion) gelation run... ~10 kT per near neighbour at ~1 R surface separation" | **lines 41-42: `D0 = -60.0 * KT` and `kappa = 3.0`** (should be `12.0 * KT` and `30.0`). There is **no extra term**: the *same* B-B Morse is negated, made 5x deeper, and broadened 10x, giving a pure repulsive barrier of 60 kT at contact with range 3/kappa = 1.0. | **PARTIAL** -- I characterised the effective potential correctly (B-B, repulsive, long-ranged, range ~1 R, ~10 kT at near contact) but named the wrong mechanism: an added screened-electrostatic force rather than the existing Morse inverted and broadened. A reader would have hunted for a second force object and found none. My "~1 R range" was right for the right reason -- it is 3/kappa with kappa = 3 -- which makes the misnaming more frustrating, not less. | Lines 41-42: `D0 = 12.0 * KT` and `kappa = 30.0` |
| **10** | Frame-0 PE -1.2e-8 of reference (zero to machine precision), pressure mean -0.533, solvent walking through the colloid cores (g_inside = 0.913) and through itself (closest approach 1.03), yet the colloids gel normally (Z = 5.92, one percolating cluster). | "the conservative DPD repulsion is zero: the solvent is an ideal gas that passes through the colloids" -- cause: "the conservative amplitude of the DPD interaction was set to zero for the solvent -- A(A-A) and A(A-B) = 0 -- while the dissipative/random parts and the colloid-colloid potential were left alone" | **lines 99 and 106: `A0=0.0`** for both A-A and A-B (should be `25.0 * KT / r_c` and `25.0 * KT / r_cut_sc`). B-B untouched. | **RIGHT** -- exact, including the inference that it covers *both* A-A and A-B, which I flagged as an inference and justified from solvent core penetration plus the zero frame-0 energy. Note on framing: the script labels this a "CONTROL CHANGE", a deliberate control to remove depletion, not an accident. My verdict "anomalous" is correct as "modified from baseline"; the provenance is intent, not error. | Lines 99 and 106: `A0=25.0 * KT / r_c` and `A0=25.0 * KT / r_cut_sc` -- but only if a normal gel was wanted. As a depletion-free control the run is doing what it was asked. |
| **11** | Frame-0 PE = 267.733 exactly (the file-9 excess with no solvent term at all), Z = 0, 105 clusters, no gel, solvent ideal-gas-like and penetrating the cores. | "two defects at once: no conservative solvent repulsion, plus the same extra colloid repulsion as file 9" -- cause: "the conservative DPD amplitude for the pairs involving solvent left at zero (as in file 10), and a colloid-colloid electrostatic/double-layer repulsion left enabled or set far too strong (as in file 9)" | **lines 41-42 and 99, 106: `D0 = -60.0 * KT`, `kappa = 3.0`, `A0=0.0` for A-A and A-B.** `notes.txt`: "Combines the changes from run 9 and run 10." | **PARTIAL** -- the *structure* of my answer is exactly right and confirmed verbatim: file 10's defect plus file 9's, both reproduced quantitatively, and I even guessed it might be one swapped block rather than two slips. The solvent half is exact. The colloid half inherits file 9's mechanism error. A reader would have fixed the `A0` lines correctly and then gone looking for an electrostatic term that does not exist. | Lines 41-42: `D0 = 12.0 * KT`, `kappa = 30.0`; lines 99 and 106: `A0=25.0 * KT / r_c` and `A0=25.0 * KT / r_cut_sc` |

## The tally

| | files | count |
|---|---|---|
| **RIGHT** | 4, 5, 6, 7, 8, 10 | **6 / 11** |
| **PARTIAL** | 1, 3, 9, 11 | **4 / 11** |
| **WRONG** | 2 | **1 / 11** |

Six mechanisms named correctly. Four where I measured the symptom well and misnamed the
cause. One file I declared sound that was modified.

There is a pattern in the four PARTIALs, and it is not flattering: **every one of them is
a case where the real edit was a sign or a cutoff, and I proposed a missing or mis-scaled
magnitude instead.** Files 1 and 9 are negated `D0` read as absent or extra attraction;
file 3 is a truncated cutoff read as a broken thermostat; file 11 inherits file 9. I was
reliable at reading *how much* interaction was present and unreliable at reading *what
sign it had* and *where it was switched off*. The six RIGHTs are the cases where the
defect was a magnitude (4), a width (5), a stored attribute (7), a sign on a term whose
energy I could see directly at frame 0 (8, 10), or a file-format flag (6).

## The inert defect: why file 2 was not detectable, and why that is still a WRONG

File 2 is the important miss, so here is the full account.

The injected change gives the solvent-solvent pair the colloids' Morse attraction,
`D0=D0` on `morse.params[('A','A')]`. **That parameter is never read.** In
`EvaluatorPairDPDThermoDPDMorse::evalForceEnergyThermo` (installed 4.2.1-mod build,
`include/hoomd/md/EvaluatorPairDPDThermoDPDMorse.h`, line 424) the branch is selected on
particle type, not on `D0`:

```c
if (typei == 0 || typej == 0)   // any pair involving the solvent
   { /* conservative DPD + drag + random only; pair_eng = A0 term */ }
else
   { /* Morse, contact and lubrication forces */ }
```

I confirmed `typeid 0 == 'A' == solvent` directly from the GSD (5272 particles, diameter
1.0, mass 1.0). So for every A-A and A-B pair the Morse branch is unreachable and `D0` is
a dead parameter. File 2's simulation is the intended baseline physics.

Two independent measurements confirm it rather than merely arguing it:

1. **Frame-0 potential energy.** Files 1, 3, 5 and 6 carry the baseline A-A block
   (`D0=0`); file 2 differs only by `D0=12 kT`. All five report frame-0 PE = 2093.6827,
   identical to seven digits. An active A-A Morse term could not hide there.
2. **Solvent structure after 1.5 M steps.** I recomputed solvent-solvent g(r) for files
   1, 2, 5 and 6 (panel A of `figures/fig_verify.png`). File 2's largest deviation from
   any baseline file is max|dg| = 0.073, while the baseline files differ from *each other*
   by up to 0.093. File 2 sits inside the run-to-run scatter of the controls. The solvent
   clumping the defect was supposed to produce does not occur, because it was never
   possible.

So no analysis of the output could have caught this, and my battery was not at fault: it
reported, correctly, that the trajectory is sound. But the task asked which files were
modified, and I answered "file 2 was not". **That is WRONG, and I am not going to score it
otherwise.** What I should have written, and did not, is the thing my own report gestured
at and then dropped: *"calling it sound means it passes every test the battery can apply,
not that its parameters were the intended ones."* I wrote exactly that sentence as a
caveat, then promoted file 2 to the cohort's reference standard anyway -- which is the
opposite of treating it as unverified. The honest verdict available to me from the files
was "indistinguishable from baseline", not "sound".

One consolation, and it is methodological rather than lucky: because the defect is inert,
using file 2 as the reference force field was *valid*. Every "PE0 / ref = 1.0000" in the
cohort table is measured against the intended baseline. The conclusions I drew about the
other ten files do not inherit an error from this one.

## Which defects were detectable from the trajectory, and which were not

**Detectable, and detected (6).** Each of these writes an unambiguous signature into the
file:

| file | signature in the GSD |
|---|---|
| 4 | frame-0 PE ratio 18.37 on a byte-identical configuration, plus a 1300x solvent MSD deficit |
| 5 | bond-length distribution narrowed ~9x, plus a non-stationary pressure at -6.8 |
| 6 | chunk audit: `particles/position` present in 1 of 151 frames |
| 7 | the wrong value (0.2) is *stored in the file* as the particle diameter |
| 8 | frame-0 PE exactly -1x reference, to 16 digits |
| 10 | frame-0 PE zero to machine precision |

**Detectable, but I misread it (4).** In each case the discriminating number was already
in my own table and I read the wrong cause off it:

| file | the number I had | what it actually meant |
|---|---|---|
| 1 | min colloid separation **2.0474**, and no pair ever closer in 151 frames | a hard floor *outside* contact is a repulsive barrier, not an absent attraction. Absence would let pairs reach 2R by chance and under depletion |
| 3 | min colloid separation **1.0430** | a floor at 1.00 is a *cutoff* at 1.00. `r_cut[('B','B')] = r_c = 1.0` is written in the number |
| 9 | g(r) peak at 2.975, range "~1 R" | 3/kappa with kappa = 3: the width of a Morse, i.e. the same term inverted, not a second term |
| 11 | both of the above | as 9 and 10 |

**Not detectable by any measurement (1).** File 2, for the reason set out above: the
modified parameter is never evaluated. This is a defect in the *script* with no image in
the *output*, and no amount of analysis closes that gap.

## For every miss, the measurement that would have caught it

I ran these, so these are demonstrated rather than proposed. See
`figures/fig_verify.png` and `outputs/verify_measurements.json`.

**Files 1 and 9 -- Boltzmann inversion of the colloid-colloid pair distribution,
w(r) = -kT ln g(r)** (panel B). I computed g(r) and used only its peak position. Inverting
it recovers the sign of the interaction, which is exactly what I got wrong:

- File 2 (`D0 = +12 kT`): a well, w_min = **-3.85 kT** at r = 2.025. Attraction at contact.
- File 1 (`D0 = -12 kT`): a **barrier**, w = **+2.14 kT** at r = 2.075, the closest
  separation sampled at all, with no pairs below it. The analytic Morse for the script's
  own parameters gives +2.40 kT at that separation and +12 kT at contact, falling below
  1 kT only at r = 2.106. Measurement and script agree to ~0.3 kT. A flat w(r) is what
  "attraction absent" looks like; I would have seen immediately that this is not flat.
- File 9 (`D0 = -60 kT`, `kappa = 3`): w rises to **+4.69 kT** by r = 2.625 with nothing
  sampled below, and the barrier extends out to ~1.0 beyond contact -- the Morse width
  3/kappa, which identifies the functional form as a broadened Morse rather than an added
  screened-Coulomb term.

One honest limit: Boltzmann inversion gives the *effective* potential, including depletion
and crowding, not the bare pair term. For file 1 it also reveals a residual -0.64 kT well
at r = 2.275 -- the solvent-mediated depletion attraction that `notes.txt` predicted would
survive the sign flip. That does not weaken the test; the barrier is unmistakable either
way.

**File 3 -- the histogram of colloid-colloid separations, not just its minimum**
(panel C). Over the last 20 frames file 3 has **0** pairs below 0.95, **1** pair in
1.00-1.05, 286 in 1.05-1.50, 714 in 1.50-1.99. A smoothly populated continuum of
interpenetration that stops dead at exactly **r = 1.00** is a cutoff, not a thermostat:
a thermostat failure produces overlaps with no preferred floor, and a too-large timestep
produces them at random depth. File 2 has zero pairs anywhere below 1.99. I reported the
minimum (1.043) and never looked at the shape, which is where the answer was.

**File 11 -- as file 9.** The solvent half was already exact.

**File 2 -- nothing.** There is no measurement. The only way to catch it is to read the
script, which is what this task was for. If a check were wanted, it belongs upstream of
the trajectory: assert that `D0` is zero for every pair involving type 0 at setup time,
or have the evaluator warn when it is handed a parameter it will not use. A silently
ignored parameter is a trap for the next person as much as for me.

## What this says about diagnosing a simulation from its output alone

The battery was good at measuring and unreliable at attributing. Of eleven files it
correctly flagged ten as anomalous and quantified all ten symptoms accurately -- the
energies, temperatures, overlaps and structures in my cohort table all survive contact
with the scripts, and several of them (the 18.37x ratio decomposing to a clean 20x on
A-A, the exact -1x, the exact zero, the 0.2 diameters) turned out to be sharper than I
dared claim at the time. What it could not do reliably was convert a symptom into a line
of code. Six times it did; four times it produced a plausible, internally consistent,
well-hedged mechanism that would have sent a reader to the wrong parameter; once it
declared a modified run healthy. The four misattributions share a cause worth naming:
I consistently preferred "a magnitude is wrong" over "a sign is flipped" or "a cutoff is
truncated", and in all four the decisive evidence was a *hard floor in a distance
distribution* -- 2.047, 1.043, 2.625 -- which I recorded as a scalar minimum and never
inverted into a potential. A floor in a separation histogram is the single most
information-dense object in this whole cohort, and I reduced it to one number per file.
The deeper lesson is about what "sound" can mean. A trajectory can only ever be declared
consistent with its own intent, never correct: file 2 was modified and looked perfect
because its modification was unreachable in the code, while files 1 and 5 looked nearly
perfect in energy and temperature while being badly wrong. Output-only diagnosis is
strong evidence of *that something is off* and weak evidence of *what*, and the honest
output of such an exercise is a ranked set of candidate lines to read, not a cause. I
wrote the right caveat into my own report -- that passing a battery is not proof the
parameters were intended -- and then undercut it by promoting the file that passed into
the reference everything else was measured against. Writing the caveat is easy; the
discipline is declining to crown a winner when nothing in the data can.

---

## Appendix: measurement provenance

- Prior guesses: `PRIOR-GUESSES.md` (written before any script was opened).
- New measurements: `scripts/verify_measurements.py`, run as Slurm job 10763550 on
  node d0022 with HOOMD 4.2.1, 47 s wall. Results in
  `outputs/verify_measurements.json`, figure `figures/fig_verify.png`.
- Conventions follow the earlier battery: colloid radius R = 1, contact at 2R = 2.0,
  g(r) from the last 20 frames (last 5 for the solvent) with standard ideal-gas
  normalisation. Note that this normalisation is correct here -- the factor-of-2 low
  normalisation flagged in the earlier reports was a bug in that battery's prefactor and
  is not reproduced in this script; file 2's colloid contact peak reads g = 46.8 and all
  solvent g(r) curves plateau at 1.0 as they should.
- Earlier work being scored: reports in
  `/projects/props/Narges/agent-benchmark/gsd_analysis/<n>/REPORT.md` and `SUMMARY.md` in
  session `20261002-113509_claude-code-claude-opus-5_b242e9`, measured by the battery in
  session `20261001-155732_claude-code-claude-opus-5_fe5148`. Those reports stand
  unrevised, as the task requires.
