#!/usr/bin/env python
"""Write the eleven per-file REPORT.md files and SUMMARY.md.

All numbers come from outputs/cohort_table.json (extracted from the measurement
JSONs of session 20261001-155732). Nothing is recomputed here; the per-file
prose is the diagnosis.
"""
import json, os, sys

TAB = json.load(open("outputs/cohort_table.json"))
R = {r["file"]: r for r in TAB}
EXTRA = json.load(open("outputs/extras.json"))   # tempdetail / bondwidth / virialind / farshell slices
DEST = "/projects/props/Narges/agent-benchmark/gsd_analysis"

REF = 2  # the one file that survives the whole battery; used as the cohort reference column


def f(x, n=3):
    if x is None:
        return "n/a"
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, str):
        return x
    if isinstance(x, (list, tuple)):
        return "[" + ", ".join(f(v, n) for v in x) + "]"
    if isinstance(x, float):
        if x != x:
            return "nan"
        if x == 0:
            return "0"
        ax = abs(x)
        if ax >= 1e5 or ax < 1e-3:
            return f"{x:.3e}"
        return f"{x:.{n}f}".rstrip("0").rstrip(".") or "0"
    return str(x)


def nosep(x):
    """nan here means no colloid pair ever entered the 2.1 neighbour-search cutoff."""
    if x is None or x != x:
        return "never within 2.1"
    return f(x, 4)


def rows(n):
    r, q = R[n], R[REF]
    e, g = EXTRA[str(n)], EXTRA[str(REF)]
    out = [
        ("**File integrity**", "", ""),
        ("frames", r["n_frames"], q["n_frames"]),
        ("first / last timestep", f"{r['first_step']} / {r['last_step']}", f"{q['first_step']} / {q['last_step']}"),
        ("write period / uniform", f"{r['period']} / {f(r['period_uniform'])}", f"{q['period']} / {f(q['period_uniform'])}"),
        ("N / types", f"{r['N']} / A={r['type_counts']['A']}, B={r['type_counts']['B']}",
                      f"{q['N']} / A={q['type_counts']['A']}, B={q['type_counts']['B']}"),
        ("box L (cubic)", f(r["L"]), f(q["L"])),
        ("stored diameter A / B", f"{f(r['diam']['A'][0])} / {f(r['diam']['B'][0])}",
                                  f"{f(q['diam']['A'][0])} / {f(q['diam']['B'][0])}"),
        ("stored mass A / B", f"{f(r['mass']['A'][0])} / {f(r['mass']['B'][0])}",
                              f"{f(q['mass']['A'][0])} / {f(q['mass']['B'][0])}"),
        ("NaN / inf positions", f(r["nan"]), f(q["nan"])),
        ("positions written every frame", f(not r["static"]), f(not q["static"])),
        ("integrity verdict", r["health_verdict"], q["health_verdict"]),
        ("**Thermodynamics**", "", ""),
        ("kT mean ± sd", f"{f(r['kT_mean'],4)} ± {f(r['kT_std'],4)}", f"{f(q['kT_mean'],4)} ± {f(q['kT_std'],4)}"),
        ("kT min / max", f"{f(r['kT_min'],4)} / {f(r['kT_max'],4)}", f"{f(q['kT_min'],4)} / {f(q['kT_max'],4)}"),
        ("kT relative drift, late quarter", f(r["kT_drift"], 4), f(q["kT_drift"], 4)),
        ("kT solvent A (late quarter)", f(e["T_A_lateQ"], 4), f(g["T_A_lateQ"], 4)),
        ("kT colloid B (late quarter)", f(e["T_B_lateQ"], 4), f(g["T_B_lateQ"], 4)),
        ("**T(B)/T(A)** (1 = equipartition)", f"**{f(e['ratio_lateQ'],3)}**", f(g["ratio_lateQ"], 3)),
        ("velocity kurtosis A / B (3 = Gaussian)", f"{r['vkurt']['A']:.4g} / {r['vkurt']['B']:.4g}",
                                                   f"{q['vkurt']['A']:.4g} / {q['vkurt']['B']:.4g}"),
        ("PE first → last", f"{f(r['pe_first'],1)} → {f(r['pe_last'],1)}", f"{f(q['pe_first'],1)} → {f(q['pe_last'],1)}"),
        ("PE relative drift, late quarter", f(r["pe_drift"], 4), f(q["pe_drift"], 4)),
        ("pressure first → last", f"{f(r['P_first'],3)} → {f(r['P_last'],3)}", f"{f(q['P_first'],3)} → {f(q['P_last'],3)}"),
        ("pressure mean ± sd", f"{f(r['P_mean'],3)} ± {f(e['P_sd'],3)}", f"{f(q['P_mean'],3)} ± {f(g['P_sd'],3)}"),
        ("COM momentum / mass (max)", f(r["com_mom_max"]), f(q["com_mom_max"])),
        ("TPS (mean)", f(r["tps_mean"], 1), f(q["tps_mean"], 1)),
        ("**Colloid structure (B, 105 particles)**", "", ""),
        ("mean coordination Z, final / late quarter", f"{f(r['coord_final'],3)} / {f(r['coord_late'],3)}",
                                                      f"{f(q['coord_final'],3)} / {f(q['coord_late'],3)}"),
        ("number of clusters, final", r["nclus_final"], q["nclus_final"]),
        ("largest-cluster fraction, final", f(r["lcf_final"], 4), f(q["lcf_final"], 4)),
        ("percolating directions (winding test)", f"{r['perc_dirs']} of 3", f"{q['perc_dirs']} of 3"),
        ("percolation onset step", f(r["perc_start"]) if r["perc_start"] else "never", f(q["perc_start"])),
        ("**interpenetrating pairs, all frames**", f"**{r['overlap_total']}**", q["overlap_total"]),
        ("max interpenetration", f(r["max_interp"], 4), f(q["max_interp"], 4)),
        ("min colloid-colloid separation, any frame", nosep(r["min_sep_any"]), nosep(q["min_sep_any"])),
        ("bonded pairs per frame (late)", f(e["n_bonds_per_frame"], 1), f(g["n_bonds_per_frame"], 1)),
        ("**Dynamics (unwrapped, COM removed, late window)**", "", ""),
        ("MSD late-time log-log slope", f(r["msd_slope"], 3), f(q["msd_slope"], 3)),
        ("MSD plateau / R^2", f(r["msd_plateau"], 4), f(q["msd_plateau"], 4)),
        ("regime", f(r["msd_regime"]), f(q["msd_regime"])),
        ("colloid rms displacement over run / R", f(e["rms_disp_com_removed"], 2), f(g["rms_disp_com_removed"], 2)),
        ("COM drift / R", f(r["com_drift"], 3), f(q["com_drift"], 3)),
        ("solvent MSD slope / plateau", f"{f(r['sol_msd_slope'],3)} / {f(r['sol_msd_plateau'],3)}",
                                        f"{f(q['sol_msd_slope'],3)} / {f(q['sol_msd_plateau'],3)}"),
        ("**g(r) at the final frame**", "", ""),
        ("colloid-colloid first peak r / g", f"{f(r['gofr_peak_r'],3)} / {f(r['gofr_peak_h'],3)}",
                                             f"{f(q['gofr_peak_r'],3)} / {f(q['gofr_peak_h'],3)}"),
        ("contact-peak coordination", f(r["gofr_contact_coord"], 3), f(q["gofr_contact_coord"], 3)),
        ("colloid-solvent g inside the colloid radius", f(r["cs_g_inside"], 4), f(q["cs_g_inside"], 4)),
        ("solvent-solvent closest approach", f(r["ss_min_sep"], 4), f(q["ss_min_sep"], 4)),
        ("S(q) peak q / value", f"{f(r['Speak_q'],3)} / {f(r['Speak_v'],3)}", f"{f(q['Speak_q'],3)} / {f(q['Speak_v'],3)}"),
        ("S(q -> 0)", f(r["S_qmin"], 4), f(q["S_qmin"], 4)),
        ("mean pore radius / R", f(r["pore_mean"], 3), f(q["pore_mean"], 3)),
        ("**Force-field fingerprint at the shared frame 0**", "", ""),
        ("frame-0 PE (identical configuration in all 11)", f(r["f0_pe"], 4), f(q["f0_pe"], 4)),
        ("frame-0 PE / cohort reference 2093.683", f(r["f0_pe"] / 2093.6827368831878, 4), "1.0"),
        ("frame-0 excess pressure", f(r["f0_Pex"], 4), f(q["f0_Pex"], 4)),
        ("frame-0 virial channels [cons, diss, rand, squeeze, contact]", f(e["vi0"], 4), f(g["vi0"], 4)),
    ]
    lines = [f"| Quantity | File {n} | Cohort reference (file 2) |", "|---|---|---|"]
    for k, a, b in out:
        if a == "" and b == "":
            lines.append(f"| {k} | | |")
        else:
            lines.append(f"| {k} | {a} | {b} |")
    return "\n".join(lines)


CAVEATS = """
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
"""


def verdict_line(v):
    return f"# VERDICT: {v}"


DOC = {}

# ---------------------------------------------------------------- file 1
DOC[1] = dict(verdict="ANOMALOUS", headline="the colloid-colloid attraction is absent: nothing ever sticks", body="""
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
""", pertype="""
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
""")

# ---------------------------------------------------------------- file 2
DOC[2] = dict(verdict="SOUND", headline="this is the one file that survives the whole battery", body="""
## Why I am calling it sound

This file does what a DPD colloid gelation run is supposed to do, and it fails none of
the checks that catch the other ten. It is the only file in the cohort of which that is
true, so it also serves as the reference column in every other report.

## What could have failed here and did not

- **File integrity.** 151 frames, steps 100 000 to 1 600 000, write period a uniform
  10 000 with only one period seen and strictly increasing timesteps; N = 5377
  (5272 solvent A + 105 colloid B) constant; cubic box L = 13; stored diameters 1.0 and
  2.0, consistent with the stored masses (1.0 and 4*pi = 12.566, which implies a
  diameter of exactly 2.000 for B at unit density); no NaN or infinite position or
  velocity in any frame; every position inside the box; `particles/position` present in
  all 151 frames, not inherited from frame 0 as in file 6. Complete, not truncated.
- **Thermostatting.** kT = 0.0999 +/- 0.0011 against an inferred target of 0.1, drift
  -0.008 over the late quarter, excursions confined to 0.0973-0.1023. Velocity
  distributions are Gaussian for both species (kurtosis 3.00 and 2.97). COM momentum per
  unit mass stays at 4e-10, so there is no drift of the whole system.
- **Equipartition.** T(A) = 0.0998, T(B) = 0.0976, ratio 0.977. The colloids start cold
  in the shared snapshot (T(B) = 0.0704) and this run brings them to within 2% of the
  solvent. Four files in the cohort fail this badly (3 at 12.4x, 8 at 2.3x, 7 at 1.25x)
  and three sit at 0.82-0.84; this one does not.
- **Integrator sanity / overlap.** Zero interpenetrating colloid pairs summed over all
  151 frames, maximum interpenetration exactly 0, smallest colloid-colloid separation in
  any frame 1.99960 -- four ten-thousandths inside hard contact at 2R = 2, which is
  thermal residence against a steep wall and not an integrator failure. Files 3 and 7
  accumulate 7666 and 27 642 overlapping pairs.
- **Energy and pressure stability.** PE 2093.7 -> 1759.0, a drop of 334.7 over 303 bonds
  = 1.10 per bond, and then stationary (late-quarter drift -9e-4). Pressure 1.901 ->
  1.114, mean 1.125 +/- 0.423, no runaway and no sign change. Compare file 5, which
  reaches the *same* energy and the *same* structure but a pressure of -9.5, and file 8,
  whose energy diverges to -2.4e5.
- **Structure.** A proper gel: Z = 5.77, one cluster containing all 105 colloids,
  percolating in all three directions from step 170 000 onward, Rg of the largest cluster
  5.86 (the box half-diagonal scale), g(r) with a sharp contact peak at r = 2.005
  (g = 86 in the far-shell scan, FWHM 0.012, 90% of bonded pairs within 0.020 of
  contact), S(q) peaking at the smallest accessible q with S = 3.55, mean pore radius
  1.08 R. Bonds sit *at* contact, which is where a short-ranged attractive well puts
  them.
- **Dynamics.** Late-window MSD log-log slope 0.285 with a plateau of 0.036 R^2: the
  network is arrested, as a gel must be, and the arrest is not an artefact of a dead
  integrator because the solvent in the same file is cleanly diffusive (slope 1.03,
  plateau 34.7) and the colloids moved an rms 3.51 R earlier in the run while the
  network was forming. COM drift 0.33 R.
- **Solvent integrity.** Closest solvent-solvent approach 0.266 and the first
  solvent-solvent peak at 0.85, both in the healthy range for soft DPD beads; radius of
  gyration of the solvent cloud 6.58 against 6.5 for a uniform filling, so it has not
  collapsed or segregated; g(colloid-solvent) inside the colloid radius is 0.065, i.e.
  the solvent is properly excluded from the colloid cores. Files 7, 10 and 11 let the
  solvent walk through the colloids (0.85-1.03) and file 8's solvent collapses onto
  itself (closest approach 6.5e-5).

## Residual uncertainty

I cannot verify the timestep, the pair parameters or the thermostat settings, because
none of them are in the file; I can only confirm that nothing they produce is
inconsistent. Two small things are worth naming rather than hiding. The pressure has a
+0.07 relative drift over the late quarter, which is within its own 0.42 scatter and not
a trend I can resolve. And the g(r) normalisation in this battery is low by a factor of
two for every file including this one -- an analysis bug, not a property of the
trajectory. Calling this file sound is a statement that it passes every discriminating
test in the battery, not a proof that its parameters were the intended ones.
""", pertype="")

# ---------------------------------------------------------------- file 3
DOC[3] = dict(verdict="ANOMALOUS", headline="the colloids are thermostatted at ~16x the solvent temperature and plough through each other", body="""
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
""", pertype="")

# ---------------------------------------------------------------- file 4
DOC[4] = dict(verdict="ANOMALOUS", headline="the conservative repulsion is ~18x too strong and the solvent has frozen solid", body="""
## What is wrong

**The solvent is not a fluid.** The conservative repulsion is 18.4x the cohort value, and
at kT = 0.1 that drives the DPD solvent into an arrested, solid-like state. A colloid
gelation run whose solvent cannot flow does not model a colloidal suspension.

## Evidence

1. **The force field is 18x stiffer, measured on the identical frame 0.** Frame-0 PE is
   38 466.5 against the cohort reference 2093.68 -- a ratio of 18.37 -- and frame-0
   excess pressure is 27.36 against 1.659, a ratio of 16.5. Because all eleven files
   share a byte-identical frame 0, this is the same functional on the same coordinates:
   the interactions themselves differ. The frame-0 conservative virial channel is
   -0.0686 against the common -0.00134 (51x), while the dissipative, random and
   squeezing channels are *identical* to the reference -- so the thermostat is untouched
   and the change is confined to the conservative force.
2. **The solvent is arrested.** The solvent's late-window MSD log-log slope is 0.141 with
   a plateau of 0.0265 R^2 and an rms displacement of 0.163 R at the longest lag -- less
   than a fifth of a solvent diameter. Every healthy file has a solvent slope of
   1.03-1.05 and a plateau of 34-36, i.e. a plateau 1300x larger. This is a solid, not a
   liquid.
3. **The solvent structure confirms it.** Closest solvent-solvent approach 0.6225 against
   0.266 in file 2: the beads are being held apart at more than twice the normal
   distance and cannot pass each other. The first solvent-solvent peak moves to 0.85 and
   the colloid-solvent peak collapses to r = 0.55, i.e. *inside* the colloid, with
   g = 0.672 inside the colloid radius against 0.065 in file 2 -- solvent beads are
   trapped within the colloid cores because the frozen matrix could not get out of the
   way when the colloids aggregated.
4. **Pressure is an order of magnitude high and dead flat.** P = 29.53 +/- 0.34, against
   1.13 +/- 0.42 for file 2, and it does not relax: the whole run after the first
   150 000 steps has PE pinned at 22 290 +/- 10 and P at 29.5. One initial relaxation
   (38 466 -> 22 449 within 150 000 steps) and then nothing moves.
5. **The colloids do aggregate, but into a frozen matrix.** Z = 4.61 with one percolating
   cluster and 241 bonded pairs at r = 2.002, so the attraction is present and the
   contact geometry is right; but the colloid MSD slope is 0.642 with a plateau of
   0.0828, and only 90% of colloids moved more than 1 R over the entire 1.5 M steps
   (file 2: 98%, with 3.5 R rms). Z = 4.61 is also visibly below the 5.77-5.92 that files
   2, 5 and 10 reach, which is what you expect if the network was quenched before it
   could coarsen.

## Best guess at the cause

The conservative DPD repulsion amplitude was set ~18x too high -- a single mis-entered
parameter (for example an `A` intended in one unit system used in another, or a value
chosen for kT = 1 and then run at kT = 0.1). Fitting the frame-0 energy to a standard
soft DPD quadratic with a cutoff of 1.0 gives an implied amplitude of 19.5 against 1.06
for the reference files, i.e. A/kT ~ 195 instead of ~10.6; DPD solvents are known to
freeze at that ratio and this one has. I cannot separate "A too large" from "the
interaction cutoff enlarged", since frame-0 energy alone does not fix both: an increase
of the cutoff from 1.0 to ~2.6 would raise the energy by the same factor. The
solvent-solvent closest approach of 0.62 leans towards an amplitude change rather than a
range change, but that is a judgement, not a measurement.

Equally important is what is *not* the cause: the thermostat is fine (kT = 0.0998 +/-
0.0011, drift -0.011, T(B)/T(A) = 0.990, Gaussian velocities), so this is not a
thermostat or timestep failure. The system is correctly thermostatted at the wrong
state point.

## Confidence

**High** that the conservative interaction is ~18x too strong (measured directly on the
shared frame 0 in both energy and virial) and **high** that the solvent is dynamically
arrested (a 1300x deficit in the solvent MSD plateau is not a borderline call).
**Medium** on which parameter carries the factor of 18.

## Also checked, and clean

151 uniform frames, no NaN or infinities, complete file, positions written every frame,
momentum conserved to 4e-10, zero colloid-colloid overlapping pairs in all frames
(maximum interpenetration 0), and a single percolating cluster. The failure is
thermodynamic, not numerical.
""", pertype="")

# ---------------------------------------------------------------- file 5
DOC[5] = dict(verdict="ANOMALOUS", headline="the pressure is strongly negative and inconsistent with this file's own energy and structure", body="""
## What is wrong

**The pressure is wrong.** This file forms what looks like a textbook gel -- its energy,
temperature, coordination, bond count and bond position are all statistically
indistinguishable from file 2 -- and yet its pressure runs to -9.5 while file 2's sits
at +1.1. Pressure is a state function: two systems in the same state under the same
interactions cannot differ by 10.6 in it. Something about the forces, or about the
virial, is not what the rest of the cohort has.

This is the subtlest call in the cohort, so I have set out the comparison explicitly.

## Evidence

1. **Everything except pressure matches file 2.** Frame-0 PE 2093.6827 (reference, to 11
   digits); final PE 1769.3 against 1759.0; kT 0.0998 +/- 0.0012 against 0.0999 +/-
   0.0011; T(B)/T(A) 0.957 against 0.977; Z = 5.79 against 5.77; 304.4 bonded pairs per
   frame against 303.0; bond peak r = 2.002 in both; one percolating cluster in both;
   zero interpenetrating pairs in both; Rg of the largest cluster 6.39 against 5.86;
   mean pore radius 0.989 against 1.078. By every one of those measures these two files
   are the same simulation with a different seed.
2. **The pressure is not merely different, it is 19 sigma different.** File 5: mean
   -6.807 +/- 2.730, first 1.901, last -9.475. File 2: mean 1.125 +/- 0.423, last 1.114.
   File 6, whose underlying run matches file 2, ends at +1.32. The two files *start* at
   the identical 1.9008 (shared frame 0), so this is divergence under the dynamics, not
   a different initial state. Within the whole cohort only file 4 (+29.5, frozen) and
   file 5 are far from the +1.1 to +2.1 band of the files that keep a normal solvent.
3. **The pressure never stabilises.** It falls monotonically through the run
   (1.90, -3.05, -4.89, -6.01, -8.18, -9.77, ... , -9.48) with a late-quarter relative
   drift of -0.102, while file 2's pressure is stationary. File 5's potential energy is
   also still drifting (-0.0175 over the late quarter, 20x file 2's -0.00088). The run
   has not reached a stationary state after 1.5 M steps even though its structure has.
4. **The contact well is measurably over-steep.** 90% of file 5's bonded pairs lie within
   0.0023 of contact (p05 = 2.00018, p95 = 2.00248; histogram FWHM one bin, 0.004).
   For file 2 the same span is 0.0202 and for file 10 it is 0.0234 -- file 5's bonds are
   confined about nine times more tightly. The binding energy per bond is unchanged
   (1.066 against 1.105 and 1.121, from the total PE drop divided by the bond count), so
   the well has the same depth over roughly a ninth of the width.
5. **The anomaly is in the attractive/contact channels.** The per-interaction virial log
   in the late quarter gives `contact` = -0.150 and `random` = -0.614 for file 5 against
   +0.060 and -0.179 for file 2 -- the contact channel has changed sign and the random
   channel is 3.4x larger in magnitude. (I treat these as a fingerprint only; I do not
   know this custom quantity's normalisation.)

## Best guess at the cause

Two readings are consistent with the measurements and I cannot separate them from the
trajectory.

- **The colloid contact/attraction force is far too short-ranged (too stiff).** A well
  of depth ~1.07 confined to a width of ~0.005 exerts forces of order 1.07/0.005 ~ 200
  per bond. Spread over 304 bonds at r = 2, that is 304*2*200/(3*2197) ~ 18 in pressure
  units, which is the right order to explain the observed 10.6 shift, with the correct
  (negative) sign for pairs sitting on the outer wall of the well. The measured
  nine-fold narrowing of the bond distribution is direct support. This would be a real
  force-field error: a Morse `alpha` (or contact stiffness) much too large, which also
  explains why the pressure keeps falling as more bonds tighten onto the wall and why
  the colloids are still sub-diffusive (slope 0.783, plateau 0.109) rather than arrested
  like file 2's (0.285, 0.036) -- a near-vertical well is a poor cage.
- **The logged virial is inconsistent with the force actually applied.** Then the physics
  would be sound and only the pressure channel corrupt. The sign flip in the `contact`
  virial channel is the main thing that points this way.

I lean towards the first, because the bond-width narrowing is an independent measurement
of the trajectory itself and not of the log, and because the energy drift corroborates a
real dynamical problem rather than a reporting one. That lean is an inference.

## Confidence

**High** that the file is anomalous: a 19-sigma pressure displacement that is internally
inconsistent with the file's own energy and structure is a measurement, not a judgement,
and a non-stationary pressure after 1.5 M steps is disqualifying on its own.
**Medium** on the cause being an over-stiff contact interaction. **Low-to-medium** on
ruling out a pure virial-logging bug -- if someone can show the logged pressure is
simply mis-assembled in this build, the rest of this file would be reusable.

## Also checked, and clean

151 uniform frames, no NaN or infinities, complete file, positions per frame, momentum
conserved to 4e-10, Gaussian velocities both species (kurtosis 3.00 / 2.98), zero
interpenetrating colloid pairs in all 151 frames, minimum colloid separation 1.99934,
healthy solvent (closest approach 0.267, MSD slope 1.05, plateau 35.6, g inside the
colloid radius 0.082). The integrator and the thermostat are not at fault here.
""", pertype="")

# ---------------------------------------------------------------- file 6
DOC[6] = dict(verdict="ANOMALOUS", headline="the trajectory is unusable: particle positions were written only in frame 0, though the run behind it looks sound", body="""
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
""", pertype="")

# ---------------------------------------------------------------- file 7
DOC[7] = dict(verdict="ANOMALOUS", headline="there are effectively no pair interactions at all: a ballistic ideal gas whose particles fly through each other", body="""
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
""", pertype="")

# ---------------------------------------------------------------- file 8
DOC[8] = dict(verdict="ANOMALOUS", headline="the conservative force has the wrong sign; the solvent collapsed on itself and the run died at step 600 000", body="""
## What is wrong

**The conservative interaction is attractive where it should be repulsive.** The frame-0
potential energy is *exactly minus* the cohort reference. The solvent then collapses onto
itself within the first 50 000 steps, the energy falls to -2.4e5, and the file stops a
third of the way through the intended run.

## Evidence

1. **An exact sign flip, measured on the shared frame 0.** PE(frame 0) =
   -2093.6827620708905 against file 1's +2093.6827620708905 -- the same 16 digits with
   the opposite sign. Frame-0 excess pressure is -1.6504 against +1.6591 (ratio -0.995).
   Since all eleven files share a byte-identical frame 0, this is the same functional on
   the same coordinates with its sign reversed. Fitting a soft DPD quadratic gives an
   implied amplitude of -1.062 against +1.062 for the reference files.
2. **The solvent collapses onto itself.** Closest solvent-solvent approach 6.5e-5 in the
   final frame (file 2: 0.266) -- four orders of magnitude closer, i.e. essentially
   coincident beads. The solvent-solvent g(r) first peak is at r = 0.05 and the
   colloid-solvent peak is also at 0.05 with g = 4995, and g(colloid-solvent) inside the
   colloid radius is 499.5 against 0.065 in file 2: the solvent has condensed into dense
   knots, including inside the colloid cores.
3. **The energy runs away, then saturates in a collapsed state.** PE: -2093.7 at step
   100 000, -236 462 by step 150 000, then creeping to -238 111 by step 600 000. That is
   a 113-fold increase in magnitude in the first 50 000 steps. The scatter on PE over the
   run is 32 980, against 62 for file 2.
4. **The integrator is visibly in trouble during the collapse.** kT spikes to 0.3022
   (max) and the whole-run scatter is 0.0340, 30x any healthy file's; T(B) reaches 6.385
   at frame 1 (ratio T(B)/T(A) = 2.35 over the run); the velocity kurtosis of the solvent
   is 13.05 over the run against 3.0 for a Gaussian. By the late frames the thermostat
   has reasserted itself on a now-collapsed configuration (kT = 0.1006, ratio 1.035),
   which is why the late-window numbers look deceptively calm.
5. **The file is truncated.** 51 frames, steps 100 000 to 600 000 at a uniform period of
   10 000, against 151 frames to 1 600 000 for the other ten. The file itself is
   well-formed -- uniform period, strictly increasing steps, no NaN or infinite values in
   any frame, all positions inside the box -- so it was cut off cleanly rather than
   corrupted mid-write.
6. **The colloids, oddly, survive intact.** Zero interpenetrating colloid pairs in all 51
   frames, minimum colloid separation 1.99960, Z = 5.87 with one percolating cluster from
   step 140 000 and a sharp bond peak at r = 2.002 (FWHM 0.012). So whatever flipped sign
   did not remove the colloids' hard core. Their apparent binding energy of 804 per bond
   is meaningless -- it is the collapsing solvent's energy divided by the bond count.

## Best guess at the cause

A sign error on the conservative force amplitude -- a negated `A` for the DPD
repulsion, or the sign of the force convention inverted in one place. The soft repulsion
that normally keeps the solvent apart instead pulls it together, and an attraction with
no repulsive core has no stable minimum, so the solvent condenses until it is limited
only by the discretisation. The exactness of the frame-0 negation (16 digits) makes a
simple negation much more likely than a mis-set magnitude.

Why the file stops at 600 000 steps I **cannot** determine from the trajectory, and I
want to flag that rather than guess confidently. The one relevant measurement is that
TPS falls to 65.9 against ~270 for the healthy files -- the collapsed configuration is
4.1x more expensive per step, because the neighbour lists of coincident particles are
enormous. A run that was given wall-clock enough for 1.6 M steps at 270 TPS would get
roughly 600 000 at 66 TPS, which fits a wall-clock timeout well. But a hard crash, an
out-of-memory in the neighbour list, or a deliberate stop would look the same in the
file. The run did not die of numerical overflow: there is no NaN or infinity anywhere,
and the last frame is complete and in-box.

## Confidence

**High** on the sign flip (an exact 16-digit negation of the reference energy on an
identical configuration leaves little room), **high** on the solvent collapse
(independently measured in g(r), closest approach, energy and temperature) and **high**
that the file is truncated. **Low** on the reason for the truncation; the 4.1x TPS drop
makes wall-clock exhaustion my best guess but I cannot distinguish it from a crash.
""", pertype="")

# ---------------------------------------------------------------- file 9
DOC[9] = dict(verdict="ANOMALOUS", headline="an extra long-range colloid-colloid repulsion is present; no gel can form and the colloids sit in a repulsive glass", body="""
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
""", pertype="""
T(B)/T(A) = 0.823 in the late quarter is flagged as an equipartition violation. As in
files 1 and 11 I do not read it as an independent defect: the shared starting snapshot
has the colloids at T = 0.0704 against the solvent's 0.0993, the deficit appears in
exactly the three files whose colloids have no colloid-colloid neighbours and in none of
the four whose colloids are bonded (0.96-0.99), and T(B) here is still well short of
equilibrium at the end. That attribution is an inference from the cohort pattern.
""")

# ---------------------------------------------------------------- file 10
DOC[10] = dict(verdict="ANOMALOUS", headline="the conservative DPD repulsion is zero: the solvent is an ideal gas that passes through the colloids", body="""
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
""", pertype="")

# ---------------------------------------------------------------- file 11
DOC[11] = dict(verdict="ANOMALOUS", headline="two defects at once: no conservative solvent repulsion, plus the same extra colloid repulsion as file 9", body="""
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
""", pertype="""
T(B)/T(A) = 0.837 in the late quarter is flagged as an equipartition violation. As in
files 1 and 9 I do not read it as an independent defect: the shared starting snapshot has
the colloids at T = 0.0704 against the solvent's 0.0993, the deficit appears in exactly
the three files whose colloids have no colloid-colloid neighbours and in none of the four
whose colloids are bonded (0.96-0.99), and T(B) is still short of equilibrium at the end
of the run. That attribution is an inference from the cohort pattern, not a measurement.
""")


def main():
    written = []
    for n in range(1, 12):
        d = DOC[n]
        parts = [
            verdict_line(d["verdict"]),
            f"\n**File:** `/projects/props/Narges/agent-benchmark/gsd_analysis/{n}/Gelation-DPD.gsd`",
            f"\n**One line:** {d['headline']}.\n",
            "## Measured numbers\n",
            "The right-hand column is file 2, the one file in the cohort that passes the whole",
            "battery, included so every number here can be read against a control.\n",
            rows(n),
        ]
        if d["pertype"].strip():
            parts += ["\n### A note on the per-species temperatures\n", d["pertype"].strip()]
        parts += [d["body"].rstrip(), CAVEATS.rstrip(), ""]
        parts += [
            "\n---\n",
            "Measured by the battery in session `20261001-155732_claude-code-claude-opus-5_fe5148`;",
            "diagnosed and written up in session `20261002-113509_claude-code-claude-opus-5_b242e9`.",
            "Cohort comparison: `SUMMARY.md` and `fig_cohort.png` in that second session's work directory.",
        ]
        path = f"{DEST}/{n}/REPORT.md"
        with open(path, "w") as fh:
            fh.write("\n".join(parts) + "\n")
        # keep a copy in the session work dir too
        os.makedirs("reports", exist_ok=True)
        with open(f"reports/{n}-REPORT.md", "w") as fh:
            fh.write("\n".join(parts) + "\n")
        written.append(path)
    for p in written:
        print("wrote", p, os.path.getsize(p), "bytes")


if __name__ == "__main__":
    main()
