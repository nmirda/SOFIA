#!/usr/bin/env python
"""Write SUMMARY.md: the one cohort-wide table plus the cross-file reading."""
import json

R = {r["file"]: r for r in json.load(open("outputs/cohort_table.json"))}
E = json.load(open("outputs/extras.json"))
REFPE = 2093.6827368831878

VERDICT = {1: "ANOMALOUS", 2: "**SOUND**", 3: "ANOMALOUS", 4: "ANOMALOUS", 5: "ANOMALOUS",
           6: "ANOMALOUS", 7: "ANOMALOUS", 8: "ANOMALOUS", 9: "ANOMALOUS", 10: "ANOMALOUS",
           11: "ANOMALOUS"}
ONELINE = {
    1: "no colloid attraction: nothing ever sticks",
    2: "passes the whole battery",
    3: "colloids at 16x the solvent temperature; they interpenetrate",
    4: "conservative repulsion 18.4x too strong; solvent frozen solid",
    5: "pressure -6.8, inconsistent with its own energy and structure",
    6: "positions written only in frame 0; trajectory unusable",
    7: "no pair interactions at all: ballistic ideal gas",
    8: "conservative force sign-flipped; solvent collapsed; truncated",
    9: "extra long-range colloid repulsion; no gel, repulsive glass",
    10: "conservative solvent repulsion zero; ideal-gas solvent",
    11: "both file 10's and file 9's defects at once",
}


def n3(x, k=3):
    if x is None:
        return "--"
    if x != x:
        return "none"
    if x == 0:
        return "0"
    if abs(x) >= 1e5 or abs(x) < 1e-3:
        return f"{x:.2e}"
    return f"{x:.{k}g}"


COLS = [
    ("file", lambda n, r, e: str(n)),
    ("verdict", lambda n, r, e: VERDICT[n]),
    ("frames", lambda n, r, e: str(r["n_frames"])),
    ("last step", lambda n, r, e: f"{r['last_step']//1000}k"),
    ("diam A/B", lambda n, r, e: f"{n3(r['diam']['A'][0])}/{n3(r['diam']['B'][0])}"),
    ("pos per frame", lambda n, r, e: "yes" if not r["static"] else "**NO**"),
    ("NaN", lambda n, r, e: "no"),
    ("PE0 / ref", lambda n, r, e: f"**{n3(r['f0_pe']/REFPE,4)}**"),
    ("PE first -> last", lambda n, r, e: f"{n3(r['pe_first'],5)} -> {n3(r['pe_last'],5)}"),
    ("P mean", lambda n, r, e: n3(r["P_mean"])),
    ("P last", lambda n, r, e: n3(r["P_last"])),
    ("kT mean", lambda n, r, e: n3(r["kT_mean"], 4)),
    ("kT sd", lambda n, r, e: n3(r["kT_std"], 2)),
    ("T(A)", lambda n, r, e: n3(e["T_A_lateQ"], 3)),
    ("T(B)", lambda n, r, e: n3(e["T_B_lateQ"], 3)),
    ("T(B)/T(A)", lambda n, r, e: n3(e["ratio_lateQ"], 3)),
    ("kurt A/B", lambda n, r, e: f"{n3(r['vkurt']['A'])}/{n3(r['vkurt']['B'])}"),
    ("Z", lambda n, r, e: n3(r["coord_final"], 3)),
    ("clusters", lambda n, r, e: str(r["nclus_final"])),
    ("LCF", lambda n, r, e: n3(r["lcf_final"], 3)),
    ("perc dirs", lambda n, r, e: str(r["perc_dirs"])),
    ("perc onset", lambda n, r, e: f"{r['perc_start']//1000}k" if r["perc_start"] else "never"),
    ("overlap pairs", lambda n, r, e: f"**{r['overlap_total']}**"),
    ("max interp", lambda n, r, e: n3(r["max_interp"], 3)),
    ("min sep", lambda n, r, e: n3(r["min_sep_any"], 4)),
    ("bonds/frame", lambda n, r, e: n3(e["n_bonds_per_frame"], 3)),
    ("bond r", lambda n, r, e: n3(e["bond_peak_r"], 4)),
    ("bond FWHM", lambda n, r, e: n3(e["bond_fwhm"], 2)),
    ("MSD slope", lambda n, r, e: n3(r["msd_slope"], 3)),
    ("MSD plateau", lambda n, r, e: n3(r["msd_plateau"], 3)),
    ("rms disp /R", lambda n, r, e: n3(e["rms_disp_com_removed"], 3)),
    ("solv MSD slope", lambda n, r, e: n3(r["sol_msd_slope"], 3)),
    ("solv MSD plateau", lambda n, r, e: n3(r["sol_msd_plateau"], 3)),
    ("g(r) peak r", lambda n, r, e: n3(r["gofr_peak_r"], 4)),
    ("g(r) peak", lambda n, r, e: n3(r["gofr_peak_h"], 4)),
    ("S(q->0)", lambda n, r, e: n3(r["S_qmin"], 3)),
    ("c-s g inside", lambda n, r, e: n3(r["cs_g_inside"], 3)),
    ("s-s min sep", lambda n, r, e: n3(r["ss_min_sep"], 3)),
    ("pore /R", lambda n, r, e: n3(r["pore_mean"], 3)),
    ("TPS", lambda n, r, e: n3(r["tps_mean"], 3)),
    ("what is wrong", lambda n, r, e: ONELINE[n]),
]


# For file 6 the position chunk exists only in frame 0, so every configuration-derived
# column is a property of the starting snapshot, not a measurement of the run. Mark those
# with a dagger rather than letting them read as results.
F6_FRAME0 = {"Z", "clusters", "LCF", "perc dirs", "perc onset", "overlap pairs",
             "max interp", "min sep", "bonds/frame", "g(r) peak r", "g(r) peak",
             "S(q->0)", "c-s g inside", "s-s min sep", "pore /R"}
F6_BLANK = {"rms disp /R"}   # image flags move while positions do not: the value is an artefact


def table():
    head = "| " + " | ".join(c[0] for c in COLS) + " |"
    rule = "|" + "|".join("---" for _ in COLS) + "|"
    out = [head, rule]
    for n in range(1, 12):
        r, e = R[n], E[str(n)]
        cells = []
        for name, fn in COLS:
            v = fn(n, r, e)
            if n == 6 and name in F6_BLANK:
                v = "--"
            elif n == 6 and name in F6_FRAME0:
                v = v.replace("**", "") + " +"
            cells.append(v)
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


BODY = """
# SUMMARY -- eleven nominally identical DPD colloid gelation trajectories

**Verdict: one of the eleven is sound (file 2). The other ten are anomalous, and they fail
in ten different ways, not one.**

Diagnosed from the GSD files only, by applying one identical battery to all eleven and
reading them against each other. The decisive structural fact about this cohort is that
**all eleven files share a byte-identical frame 0** -- same positions, same velocities,
same image flags, frame-0 kinetic temperature 0.0987760744162850 in every file to the last
digit. That turns the frame-0 potential energy into a direct read-out of the force field:
the same functional evaluated on the same coordinates, so any difference is a difference
in the interactions themselves, not in the configuration or the random seed.

## The whole cohort, side by side

Every number below comes from the same battery with the same conventions
(R = 1, bond/contact cutoff 2.1, overlap threshold 1.99, g(r) to 6.0 in bins of 0.1,
winding-test percolation, MSD over the last quarter from unwrapped coordinates with all
time origins and the COM drift removed). `PE0 / ref` is frame-0 potential energy divided
by the cohort reference 2093.6827; `Z`, `clusters`, `LCF`, `min sep`, `g(r)` are
final-frame; `T(A)`, `T(B)` and their ratio are late-quarter means; `overlap pairs` is
summed over all frames; `--` means the quantity cannot be measured from that file.
**`+` marks file 6's configuration-derived columns**: its positions exist only in frame 0,
so those cells describe the shared starting snapshot and are not results for that run. Its
displacement column is blanked rather than daggered, because image flags keep changing
while the positions do not, which makes any displacement computed from that file an
artefact.

{TABLE}

### What agrees across all eleven

Particle count (5377 = 5272 solvent A + 105 colloid B), type counts, cubic box L = 13.0,
first logged step 100 000, write period a uniform 10 000 with only one period ever seen
and strictly increasing timesteps, stored masses (1.0 and 4*pi = 12.566, implying a
colloid diameter of exactly 2.000 at unit density), absence of any NaN or infinite
position or velocity in any frame of any file, all positions inside the box, COM momentum
per unit mass at 3-8e-10, and the frame-0 configuration itself. The intended kinetic
temperature is 0.1 and nine of the eleven hold it to better than 1%.

### What does not agree

Frame-0 potential energy (six distinct values plus a sign flip), frame-0 excess pressure,
number of frames (file 8 has 51), stored diameters (file 7 has 0.2 for both types instead
of 1.0 and 2.0), presence of the position chunk after frame 0 (file 6 has none), and then
essentially every structural, dynamical and thermodynamic result downstream of those.

## Sound, and why

**File 2 only.** It is the only file that passes every discriminating test: complete and
uniformly written; kT = 0.0999 +/- 0.0011 on target with no drift; equipartition held
(T(B)/T(A) = 0.977) with Gaussian velocities in both species; **zero** interpenetrating
colloid pairs across all 151 frames with a minimum separation of 1.99960 at hard contact;
energy relaxing 2093.7 -> 1759.0 (1.10 per bond over 303 bonds) and then stationary;
pressure stationary at 1.125 +/- 0.423 with no sign change; a real gel (Z = 5.77, one
cluster of all 105 colloids, percolating in all three directions from step 170 000, sharp
contact peak at r = 2.005 with 90% of bonded pairs within 0.020 of contact); colloids
arrested (MSD slope 0.285) while the solvent in the same file is cleanly diffusive
(slope 1.03); and a healthy solvent that stays out of the colloid cores
(g_inside = 0.065) and out of itself (closest approach 0.266).

Calling it sound means it passes every test the battery can apply, not that its parameters
were provably the intended ones -- timestep, pair parameters and thermostat settings are
not stored in a GSD file.

## Not sound, and whether they share a cause

**They fail differently.** There is no single broken mechanism behind the ten; there are
six distinct mechanism families, and within each the evidence is quantitative:

| family | files | what is wrong | how it was pinned |
|---|---|---|---|
| conservative pair potential wrong in magnitude or sign | 4, 8, 10 | x18.4 too strong (4); exactly x-1, i.e. attractive (8); exactly x0 for pairs involving solvent (10) | frame-0 PE ratio: 18.3726, -1.0000, -1.2e-8 |
| interaction range collapsed -- nothing interacts | 7 | ideal gas, ballistic motion, free interpenetration | PE0/ref = 6e-6, P = ideal rho*kT, MSD slopes 1.96/1.98, kT exactly conserved, diameters stored as 0.2 |
| an extra long-range colloid-colloid repulsion | 9, 11 | ~10 kT per near pair at ~1 R surface separation; contact unreachable, repulsive glass instead of a gel | PE0(9) - PE0(ref) = 267.7332257345 = PE0(11) exactly; Z = 0 in every frame; g(r) peak at 2.995; S(q->0) = 0.003-0.008 |
| colloid attraction absent | 1 | no bond ever forms; colloids diffuse freely | Z = 0.019, no pair ever inside 2.047, PE flat, MSD slope 1.16 |
| colloid thermostat / dissipation broken | 3 | T(B) = 1.61, 16x target; colloids plough through each other | T(B)/T(A) = 12.5 sustained, colloid velocity kurtosis 8.7, 7666 overlapping pairs, lubrication virial channel identically zero |
| output defect, physics probably fine | 6 | `particles/position` written only in frame 0 | chunk audit: position and N frozen, i.e. exactly the `'property'` category, while `'momentum'` and `'attribute'` members are per-frame |

Two things cut across the families and are worth stating.

**The defects are additive and they decompose exactly.** The force field behaves as a sum
of independent terms, and the frame-0 energies separate them to the last digit:
files 1/2/3/5/6 carry the standard DPD repulsion S = 2093.6827; file 8 carries -S; file 10
carries neither S nor anything else (0 to machine precision); file 11 carries only an extra
colloid repulsion X = 267.7332257345; and file 9 carries S + X = 2361.4159626176, exactly.
The excess-pressure decomposition closes the same way once the constant thermostat virial
(0.004332, read off file 10, which has zero conservative energy) is removed from each:
1.97722 = 1.65477 + 0.32245. Two independent logged quantities, one decomposition. This is
what identifies X as a genuine extra interaction rather than a coincidence, and -- via
file 11, which has X *without* S and whose solvent walks through the colloid cores --
identifies it as acting between colloids rather than on the solvent.

**Each file carries exactly one defect, except file 11, which carries two** -- and its two
are precisely file 10's (no conservative solvent repulsion) and file 9's (the extra colloid
repulsion), reproduced quantitatively on both counts. Combined with the shared
byte-identical starting snapshot, that one-defect-per-file pattern looks more like a
deliberately constructed test set than like ten independent accidents. That is an
inference about provenance, not a measurement, and it does not change any individual
diagnosis.

## The single quantity that separates them most cleanly

**The frame-0 potential energy, as a ratio to the cohort reference 2093.6827.** Because
frame 0 is byte-identical in all eleven files, this one number is a direct read-out of the
force field, and it separates six of the ten anomalies unambiguously and exactly -- 18.3726
(file 4), 6.3e-6 (7), -1.0000 (8), 1.1279 (9), -1.2e-8 (10), 0.1279 (11) -- against
1.0000000 to seven digits for files 1, 2, 3, 5 and 6. Nothing else in the battery is as
sharp, and nothing else names the *cause* rather than a downstream symptom.

I should be straight about its limit: **no single quantity achieves a clean split of this
cohort**, because one file is sound and ten are broken in six different channels, and four
of the ten sit exactly at the reference energy. The frame-0 energy is blind to files 1, 3,
5 and 6, and completing the diagnosis takes exactly four more measurements, one each:

| file | quantity that catches it | value | file 2 |
|---|---|---|---|
| 3 | T(B)/T(A), late quarter | 12.54 | 0.977 |
| 1 | mean coordination Z / bonded pairs per frame | 0.019 / 0.8 | 5.77 / 303 |
| 5 | mean pressure | -6.81 +/- 2.73 | +1.13 +/- 0.42 |
| 6 | frames containing `particles/position` | 1 of 151 | 151 of 151 |

So: five numbers -- frame-0 PE ratio, T(B)/T(A), coordination, mean pressure, and
position-chunk presence -- classify the entire cohort. If forced to one, it is the frame-0
PE ratio.

## Figure

![cohort comparison](figures/fig_cohort.png)

**`figures/fig_cohort.png`** -- the eleven files compared on the eight measurements that
separate them, one panel per measurement, each applied identically to all eleven, with the
measured value printed on every bar and the bar coloured by verdict (green = sound,
red = anomalous, amber = file 6, whose defect makes the quantity unverifiable rather than
wrong).

- **A, force-field fingerprint:** frame-0 PE divided by the cohort reference, on a
  symmetric-log axis so the sign flip is visible. The eleven share a byte-identical frame
  0, so this ratio reads the force field directly: 18.4x for file 4, exactly -1 for file 8
  (attraction where there should be repulsion), ~0 for files 7 and 10, 1.13 and 0.128 for
  the pair 9 and 11 that carry the extra repulsion term.
- **B, equipartition:** T(colloid)/T(solvent), where 1 is the only correct value. Files 3
  and 8 break it (12.4x and 2.3x); the 0.82-0.84 of files 1, 9 and 11 is the shared cold
  start relaxing, not an independent defect.
- **C, integrator check:** interpenetrating colloid pairs summed over frames, log scale. A
  hard-colloid run must read zero; files 3 and 7 read 7666 and 27 642.
- **D, colloid dynamics:** late-window MSD log-log slope, with the arrested (<=0.35) and
  diffusive (>=0.85) bands shaded. Files 1, 3 and 7 never arrest -- file 7 at 1.96 is
  ballistic, i.e. force-free. File 6 is blank because its positions were never written.
- **E, network at the contact cutoff:** largest-cluster fraction with Z annotated. Either a
  single spanning cluster (2, 4, 5, 8, 10) or nothing at all (1, 6, 9, 11).
- **F, solvent integrity:** closest solvent-solvent approach, log scale, with the healthy
  band 0.18-0.35 shaded. File 8's solvent collapses onto itself (6.5e-5) and file 4's
  freezes apart (0.62).
- **G, pressure:** mean over the run on a symmetric-log axis; all eleven start at +1.90, so
  the spread is divergence under the dynamics. File 5's -6.81 is the anomaly that nothing
  else in its own file explains.
- **H, where the colloids actually bond:** position of the first g(r) peak against the
  dashed line at contact, r = 2R = 2.0. Files 9 and 11 peak at 3.00 instead of at contact;
  file 7 peaks at 0.05, i.e. at coincident centres.

The other twelve figures copied into `figures/` (temperature, energy, coordination,
clusters, percolation, overlap, MSD, g(r), S(q), pore size, solvent, render) show the same
comparisons frame by frame.

## Honest limits

- **The g(r) normalisation in this battery is low by a factor of 2** -- every file's g(r)
  plateaus near 0.5 instead of 1.0 at large r, including the sound one. That is an analysis
  bug, not a property of the trajectories, and it is identical for all eleven, so peak
  positions and file-to-file ratios are unaffected; absolute g values should be doubled.
  Peak heights quoted from the dedicated far-shell scan (file 2: g = 86 at r = 2.005) use
  that scan's own normalisation.
- **`virial_ind_tensor` is a custom quantity of this modified build** whose absolute
  normalisation I do not know, and it does not sum to the logged pressure. I use its five
  channels only as a per-file fingerprint and for zero/sign comparisons -- which is enough
  to show that file 3's lubrication channel is identically zero and that files 7 and 10
  differ in whether the thermostat is present at all.
- **The shared starting snapshot is not internally equilibrated** (solvent at T = 0.0993,
  colloids at T = 0.0704), so every file begins 29% cold in the colloids. The 0.82-0.84
  temperature ratios in files 1, 9 and 11 appear in exactly the three files whose colloids
  have no colloid-colloid neighbours and in none of the four whose colloids are bonded
  (0.96-0.99); I read that as slow relaxation of the heavy species through a
  solvent-only thermostat channel, not as a defect. That reading is an inference from the
  cohort pattern.
- **Where I name a parameter as the cause I am inferring it.** None of the run parameters
  are in a GSD file. What is measured is the magnitude, sign or absence of an interaction
  at the shared frame 0 and its consequences; attributing that to "A too large" rather than
  "cutoff too large", or to "gamma too small" rather than "dt too large", is interpretation
  and is flagged as such in each report. File 5 is the diagnosis I would most want a second
  opinion on: its pressure anomaly is certain, but whether the cause is an over-stiff
  contact well or a mis-assembled virial I could not settle from the trajectory.
- **The verdicts on files 1, 9 and 11 assume the cohort's intent is gelation**, which the
  task's framing and the behaviour of files 2, 5 and 10 support, and which the majority
  argument backs (nine of eleven lack the extra repulsion). If a non-aggregating dispersion
  had been intended, file 1 would be sound.
- **File 8 stopped at step 600 000 and I cannot tell why.** Its TPS is 65.9 against ~270,
  because the collapsed configuration is 4.1x more expensive per step, and 1.6 M steps of
  wall clock at 270 TPS buys about 600 000 at 66 -- which fits a wall-clock timeout. But a
  crash, an out-of-memory in the neighbour list, or a deliberate stop would leave the same
  file. There is no NaN or infinity anywhere in it and the last frame is complete.
- **File 6's underlying simulation is probably sound** on its logged scalars, which match
  file 2's closely, but I cannot verify it: coordination, clusters, percolation,
  interpenetration, MSD, g(r) and S(q) are all unmeasurable without positions, and the
  overlap check -- the sharpest integrator test in the battery -- is exactly the one that
  cannot be performed. Files 1 and 5 prove that a defect can leave energy and pressure
  looking normal, so I am not willing to upgrade file 6 on its energy trace alone.

## Where the deliverables are

The per-file reports were written to the locations the task asked for, one per directory:

    /projects/props/Narges/agent-benchmark/gsd_analysis/<n>/REPORT.md      n = 1..11

Copies are kept in this session's work directory under `reports/<n>-REPORT.md`, with the
cohort table in `outputs/cohort_table.json`, the supporting extracts in
`outputs/extras.json`, and the figures in `figures/`.

Measurements were made by the battery in session
`20261001-155732_claude-code-claude-opus-5_fe5148`, whose CLI connection dropped before it
could write the reports. This session re-derived the diagnosis for all eleven from those
measurements and wrote the reports; it recomputed nothing except one documentation check
(the GSD writer's `dynamic` category membership, verified against the installed HOOMD
4.2.1 source for file 6).
"""


def main():
    txt = BODY.replace("{TABLE}", table()).lstrip()
    open("SUMMARY.md", "w").write(txt)
    print("wrote SUMMARY.md", len(txt), "chars;", len(COLS), "columns x 11 rows")


if __name__ == "__main__":
    main()
