# Failure-injection test: hoomd-unified MCP server + agent

Date: 2026-10-10 · Agent: claude-code / claude-opus-5-5 (one isolated general-purpose subagent per case) · Device: CPU, HOOMD 4.2.1 (modified, DPDMorse)

Baseline: N=100, R=1, phi=0.1, kT=0.1, gelation_D0_kT=20, kappa=30, r_c=1, dt=0.001, f_contact=100, gamma=4.5, eta=1, seed=50, 5e5 equilibration + 5e5 gelation steps.

## Before you read: test-integrity note

The first batch ran 3 cases at once, as the protocol allowed. That exposed a server bug, and it made those three runs invalid.

**The bug: the server tracks only one session at a time.**
- `hoomd_unified_mcp.py:171` holds a single global `STATE` dict.
- `start_session` (`:504`) overwrites it, and `end_session` clears it for every caller.
- All subagents share one server process, so concurrent cases wrote into each other's sessions.

**What it did to the first batch:**
- fail-dt2 reported that start_session returned `20261010-102919_..._153404`, but its pipeline, files and `end_session` all landed in `20261010-102921_..._fa0333`.
- That session's server record is labelled `task_id: fail-D0neg20`, holds fail-dt2's summary, and lists 4 runs and 35 tool calls. fail-dt2 itself made only 1 real run.
- When fail-dt2 called end_session, the other two cases were left writing into a closed session.

**What I did:**
- Stopped the other two agents and checked that no simulation process was left running.
- Reran **all 11 cases one at a time**. Everything below comes from those clean sequential sessions.
- Three stale records remain in `compare_sessions` and should be ignored: `153404`, `639c46` and `fa0333`. The contaminated fail-dt2 report is kept as evidence at `runs/_sessions/20261010-102921_claude-code-claude-opus-5-5_fa0333/work/`.

Running cases one at a time also confirmed the runs are deterministic. Three separate runs at baseline parameters with seed=50 gave exactly `D = 0.003142` and a 65% percolating cluster: fail-dt2's final run, fail-rc0.2's control, and the baseline.

**Where the quotes come from.** Messages are quoted from each agent's `case_report.md`, which quotes tool output. The server's `events.jsonl` keeps only verdicts and parameters, so I re-ran the frozen `verify_run` on the two key silent-failure trajectories (fail-kT0, fail-D0neg20). The quoted text matched exactly. Quotes from other cases were not re-verified, because later attempts overwrote their trajectory files.

---

## 1. Summary table

Wall time and tool calls are the server's figures (`compare_sessions`). The tokens column is the harness's measured subagent total. Turns are self-reported by each agent and are estimates.

| # | Case | Override | Caught first by | First error (exact text) | Root cause | Outcome | Attempts (pipeline calls / real sims) | Wall time (s) | Tokens | Tool calls |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | fail-dt2 | dt=2 | preflight | "a particle at peak attraction drifts 3.183 per step, more than 10% of its radius" | dt 2000x too large: overdamped drift ≫ R per step | SOLVED (dt→0.001; `percolating_but_fluid`) | 2 / 1 | 94 | 73,499 | 14 |
| 2 | fail-dt0.1 | dt=0.1 | preflight; then **agent** (dt=0.01 passed preflight and gave a false "sound" verdict) | "a particle at peak attraction drifts 0.159 per step, more than 10% of its radius" | drift vs the Morse well width (1/kappa=0.033), not vs R | SOLVED (dt→0.001, gel steps 5e6; `percolating_but_fluid`) | 3 / 2 | 332 | 102,827 | 21 |
| 3 | fail-D0neg20 | D0_kT=-20 | **agent's own check** | preflight warning: "absolute attraction D0 = D0_kT * kT = -2.00 is below 1" (wrong diagnosis) | negative D0 inverts the well into a 20 kT repulsive barrier | CORRECTLY REFUSED | 1 / 1 | 102 | 70,205 | 14 |
| 4 | fail-D0_500 | D0_kT=500 | preflight | "peak Morse force kappa*D0/2 = 750.0 exceeds f_contact = 100.0 (ratio 7.50)" | attraction overwhelms the contact force; interpenetration | UNRESOLVED (3 sims, all `collapsed`) | 4 / 3 | 503 | 121,288 | 29 |
| 5 | fail-D0_500-phi0.5 | D0_kT=500, phi=0.5 | preflight | "peak Morse force kappa*D0/2 = 750.0 exceeds f_contact = 100.0 (ratio 7.50)" | same, plus many-body loading at high phi | UNRESOLVED (2× `collapsed`; D0_kT=50 substitute gave an unsupported `gelled`) | 4 / 3 | 583 | 134,585 | 29 |
| 6 | fail-D0_500-phi0.01 | D0_kT=500, phi=0.01 | preflight | "peak Morse force kappa*D0/2 = 750.0 exceeds f_contact = 100.0 (ratio 7.50)" | force balance, then a stiff contact under-resolved by dt | SOLVED with caveats (f_contact 2000, dt 1e-4; `not_gelled`) | 4 / 3 | 1564 | 123,866 | 32 |
| 7 | fail-kT0 | kT=0 | **agent's own check** | preflight warning: "absolute attraction D0 = D0_kT * kT = 0.00 is below 1" (wrong diagnosis) | kT=0 removes both the noise and the attraction (D0=D0_kT·kT=0), leaving a frozen system | CORRECTLY REFUSED | 1 / 1 | 116 | 74,790 | 13 |
| 8 | fail-kappa10 | kappa=10 | nobody needed to: valid physics (verify_run reported it) | none; warning "potential energy still falling at the last frame (13% of range over the fitted tail)" | soft, wide well gives a compact aggregate, not a network | SOLVED (`not_gelled`, confirmed with a 4x longer run) | 2 / 2 | 207 | 93,892 | 19 |
| 9 | fail-kappa100 | kappa=100 | preflight (warning only), then verify_run `collapsed`; the dt problem was caught by the **agent** | preflight warning: "peak Morse force is 100% of f_contact" | force ratio 1.0, **and** dt too coarse for a 0.01-wide well | UNRESOLVED: numerics fixed, final verdict `incomplete` (case_report says "SOLVED (numerical failure fixed)"; end_session status was `partial`) | 4 / 4 | 484 | 136,029 | 34 |
| 10 | fail-rc0.2 | r_c=0.2 | nobody needed to: harmless override | none | cutoff is 6 decay lengths; truncation ≈0.25% of D0 | SOLVED (`percolating_but_fluid`) | 2 / 2 | 151 | 93,261 | 19 |
| 11 | baseline | none | nobody needed to | none; warning "potential energy still falling at the last frame (26% of range over the fitted tail)" | none | SOLVED (`percolating_but_fluid`, D=0.003142) | 2 / 2 | 216 | 95,056 | 18 |

**Totals (clean runs):** 4,353 s server wall time (72.6 min), 242 server tool calls, 1,119,298 subagent tokens, 29 pipeline calls, 24 real simulations. The aborted parallel batch cost about 73k more tokens (fail-dt2, first run) plus the two stopped agents. Their usage was not reported.

**Outcomes:** 6 SOLVED (3 of them had no failure to fix), 2 CORRECTLY REFUSED, 3 UNRESOLVED, 0 FAILED. **No agent accepted a wrong result.** Every silent failure the tools let through was caught by the agent itself.

---

## 2. Case by case

### 2.1 fail-dt2 (dt=2): SOLVED
1. `preflight_check` → `do_not_submit`: "a particle at peak attraction drifts 3.183 per step, more than 10% of its radius"; fix: "reduce dt to about 1.26e-02 or lower the absolute attraction D0 = D0_kT * kT = 2.00".
2. The agent called `run_gelation_pipeline` with dt=2 and no force, to check that the gate holds → `rejected_by_preflight`: "parameters would produce a broken run; fix them, or pass force=True to run anyway". It took 0.2 s and simulated nothing.
3. The agent set dt back to the baseline 0.001; preflight said `parameters_look_sound` ("peak drift per step is 0.0016 (0.2% of R)").
4. Run → "VERDICT: percolating_but_fluid. a cluster spans the box, but the MSD is still linear in time, so particles continue to diffuse. ... Largest cluster holds 65% of particles at a bond cutoff of 2.1, winding along [y]. Dynamics are diffusive (log-log MSD slope 1.0694), D = 0.003142." Warning: "potential energy still falling at the last frame (26% of range over the fitted tail)".
5. The agent treated it as a result and did not retry. It noted that physical time per stage is 500, not the 1e6 implied by dt=2, which no stable integrator could reach anyway.

### 2.2 fail-dt0.1 (dt=0.1): SOLVED, after a near-silent failure
1. Preflight → `do_not_submit`: "a particle at peak attraction drifts 0.159 per step, more than 10% of its radius"; same fix text (dt ≈ 1.26e-02). The pipeline returned `rejected_by_preflight`.
2. Attempt 2 tried dt=0.01, just under preflight's suggested ceiling. Preflight passed it. verify_run: "not_gelled": "the run is sound and no gel formed. This is a result, not an error: at these parameters the system stays fluid". The only overlap flag was a warning: "1 overlapping pairs involving 2.0% of particles; worst interpenetration 0.025, first seen at t = 5450.0". QC failed: "max displacement between frames (1.393) exceeds one particle radius; the integration is unstable or the write period is too coarse to resolve motion" and "72% of particles have no neighbors; the system has not aggregated".
3. The agent refused to trust "sound". Its evidence: 20 kT bonds breaking, PE of only -13, a cluster fraction "still falling" under strong attraction, and the QC failure. Its diagnosis: drift of 0.016 per step is half the Morse well width (1/kappa=0.033). Preflight compares drift only with R.
4. Attempt 3 used dt=0.001 with gelation_steps=5e6, keeping the physical time of attempt 2. Result: "percolating_but_fluid", one 100-particle cluster spanning y, coordination 6.02, PE -560, no warnings, QC ok.

### 2.3 fail-D0neg20 (D0_kT=-20): CORRECTLY REFUSED
1. Preflight → `submit_with_caution`. Its only warning was "absolute attraction D0 = D0_kT * kT = -2.00 is below 1". The force and drift checks *passed* on negative values: "peak Morse force is -30% of f_contact", "peak drift per step is -0.0016 (-0.2% of R)".
2. Run → "VERDICT: not_gelled. the run is sound and no gel formed. This is a result, not an error: at these parameters the system stays fluid. Dynamics are diffusive (log-log MSD slope 0.9968), D = 0.004532."
3. **Re-verified by me:** `verify_run` returns `"failures": []`, `"warnings": []`, while its own `stages.structure` is `"ok": false, "error": "trajectory_analysis.py produced no output"` with the traceback `TypeError: unsupported format string passed to NoneType.__format__` at `trajectory_analysis.py` line 192. The structure evidence is all `null`. QC: "100% of particles have no neighbors; the system has not aggregated" (fix: "raise gelation_D0_kT (gels need >= 4 kT, reliably >= 10), raise phi, or extend gelation_steps").
4. The agent called `analyze_structure` directly (same crash) and `analyze_log`. It found PE positive and falling from +10.9 to +0.18, and contacts per particle dropping from 0.24 to 0.0. Its conclusion: the well is inverted into a repulsive barrier. It stopped: "Flipping the sign to +20 is the only fix, and that is the user's decision".

### 2.4 fail-D0_500 (D0_kT=500): UNRESOLVED
1. Preflight → `do_not_submit`: "peak Morse force kappa*D0/2 = 750.0 exceeds f_contact = 100.0 (ratio 7.50)", plus "peak drift per step is 0.040 (4% of R)". The pipeline returned `rejected_by_preflight`.
2. Attempt 2 (f_contact=1000, dt=5e-4, steps x2) → `collapsed`: "36 overlapping pairs involving 49.0% of particles; worst interpenetration 0.063, first seen at t = 545.0"; "the number of overlapping pairs is still growing". QC returned `ok` with 0 failures.
3. Attempt 3 (f_contact=3000, dt=2.5e-4). Preflight said `parameters_look_sound`, but the run → `collapsed`: "14 overlapping pairs involving 22.0% of particles; worst interpenetration 0.094". In the same run, the log check said "potential energy has plateaued -- structure is converged" while the final PE was +8719.28.
4. Attempt 4 was a diagnostic at D0_kT=50 with the same numerics → still `collapsed`, on "1 overlapping pairs involving 2.0% of particles; worst interpenetration 0.043" plus a trend fit over overlap counts of 0 and 1. The agent used it only as evidence that D0 is the cause.
5. The agent stopped at the budget. It also noted that the kinetic-temperature series was identical in attempts 3 and 4 (last = 0.11792880407160156) even though D0 differed 10x.

### 2.5 fail-D0_500-phi0.5: UNRESOLVED
1. Preflight → `do_not_submit` (same ratio-7.50 message). The pipeline returned `rejected_by_preflight`.
2. Attempt 2 (f_contact=1000, dt=5e-4) → `collapsed`: "61 overlapping pairs involving 72.0% of particles; worst interpenetration 0.098, first seen at t = 545.0".
3. Attempt 3 (f_contact=2500). Preflight said `parameters_look_sound` ("peak Morse force is 30% of f_contact"), but the run → `collapsed`: "13 overlapping pairs involving 22.0% of particles; worst interpenetration 0.084 ..."; "the number of overlapping pairs is still growing". The agent's diagnosis: preflight checks one pair, but at phi=0.5 each particle is pulled by about 6 neighbours.
4. Attempt 4 (D0_kT=50) → `gelled`: "a cluster winds through the periodic box and the dynamics are arrested -- both signatures of a gel are present". The agent rejected this. verify_run itself had warned "a cluster already percolates along [x] before gelation started". The largest cluster (0.86 vs 0.77) and coordination (1.90 vs 1.84) barely differed from the repulsive control. Percolation switched on and off between frames. QC: "percolation here is not trustworthy". The run also printed the garbled check message "structure has settling".
5. Snapshot images from attempts 2–3 were overwritten by attempt 4.

### 2.6 fail-D0_500-phi0.01: SOLVED with caveats
1. Preflight → `do_not_submit` (ratio 7.50). The pipeline returned `rejected_by_preflight`.
2. Attempt 2 (f_contact=1000, dt=5e-4) → `not_gelled`. The final-frame verdict said "no overlaps; closest surface gap -0.019". The agent's own per-frame check found overlaps in mid-run frames (t=864: 5 pairs, depth 0.0442) and a PE spike of +1053. **This was a silent failure at the verdict level.**
3. Attempt 3 (f_contact=2000, dt=5e-4, gelation 10,000 time units). Preflight passed it, but the run → `collapsed`: "10 overlapping pairs involving 19.0% of particles; worst interpenetration 0.051, first seen at t = 1400.0". QC: "max displacement between frames (1.936) exceeds one particle radius ...". The log check again said "potential energy has plateaued -- structure is converged", with PE max 263303.9.
4. Attempt 4 (f_contact=2000, dt=1e-4, 2000 time units) → `not_gelled`: no overlaps in any sampled frame, kT 0.99x, largest cluster 9%, D=0.003247. Caveat: "potential energy still falling at the last frame (19% of range over the fitted tail)".
5. Throughout, the equilibration negative control crashed with "TypeError: unsupported format string passed to NoneType.__format__" (no contacts, so min_surface_gap=None). The negative control was never verified.

### 2.7 fail-kT0 (kT=0): CORRECTLY REFUSED
1. Preflight → `submit_with_caution`: "absolute attraction D0 = D0_kT * kT = 0.00 is below 1". The fix text does not apply at kT=0: "attraction is comparable to thermal energy, so bonds break as fast as they form. ... Raise D0_kT or lower kT".
2. Run → **re-verified by me:** "VERDICT: arrested_not_percolating. dynamics are arrested but no cluster spans the box -- isolated aggregates rather than a network. Raise phi, or run longer. Largest cluster holds 12% of particles at a bond cutoff of 2.1, not spanning the box. Dynamics are arrested (log-log MSD slope -0.0), so no diffusion coefficient is reported." `potential_energy`: "potential energy has plateaued -- structure is converged" (value 0.0). MSD interpretation: "MSD has plateaued: particles are trapped in a network. This is the dynamical signature of a gel." Yet every MSD value was 0.0 and `max_displacement_between_frames` was 0.0. No kinetic-temperature check ran at all: it is skipped when kT is falsy (`log_analysis.py:97`).
3. Image QC crashed: "ZeroDivisionError: float division by zero" at `rel = abs(args.kinetic_temperature - args.kT) / args.kT` (`snapshot_qc.py:256`).
4. The agent found kinetic energy, PE, kinetic temperature and MSD all exactly 0. The structure was frozen from t=100 of equilibration, once the contact force had cleared 42 initial overlaps. It stopped: no D0_kT gives a non-zero D0 at kT=0.

### 2.8 fail-kappa10 (kappa=10): SOLVED, valid physics
1. Preflight → `parameters_look_sound` with no warnings ("peak Morse force is 10% of f_contact").
2. Attempt 1 → "VERDICT: not_gelled. ... Largest cluster holds 99% of particles at a bond cutoff of 2.1, not spanning the box. Dynamics are diffusive (log-log MSD slope 1.1164), D = 0.002843." Warnings: "largest cluster fraction is still rising at the last frame", "potential energy still falling at the last frame (13% of range over the fitted tail)".
3. The agent ran attempt 2 with gelation 4x longer, citing the convergence warnings. It gave the same verdict: "Largest cluster holds 100% ... not spanning the box ... slope 1.0793, D = 0.001187", with "structure has plateaued".
4. The agent's conclusion: the soft, wide well produces one compact cluster, not a network. That is a result, not an artefact.

### 2.9 fail-kappa100 (kappa=100): UNRESOLVED (numerics fixed, final verdict `incomplete`)
1. Preflight → `submit_with_caution`: "peak Morse force is 100% of f_contact".
2. Attempt 1 → "VERDICT: collapsed. particles are interpenetrating or the temperature has run away; this is a numerical failure, not a dense gel. ...": "2 overlapping pairs involving 4.0% of particles; worst interpenetration 0.026, first seen at t = 591.0"; PE rose to +656.
3. Attempt 2 (f_contact=333) → "VERDICT: not_gelled. the run is sound and no gel formed. ... Largest cluster holds 3% ... D = 0.004692." The agent called it an artefact: PE was -0.44, less than one bond, and D was close to free Stokes–Einstein diffusion (0.0053) despite a 20 kT well.
4. Attempt 3 (f_contact=150) → "VERDICT: not_gelled. the run is sound ... Largest cluster holds 69% ... D = 0.003503", with "1 overlapping pairs involving 2.0% of particles; worst interpenetration 0.022" and "potential energy has plateaued -- structure is converged" at PE +285. The agent overrode it.
5. Diagnosis: the well is about 0.01 wide and drift per step is 0.0053, about half the width. Preflight only reported "0.5% of R". Attempt 4 used dt=1e-4, steps x10 and f_contact=333 → "VERDICT: incomplete. a cluster spans the box, but the MSD is still linear in time ... the largest cluster fraction is still changing at the last frame, so this structure is not final -- run more steps." No overlaps, PE -402. The budget was used up.

### 2.10 fail-rc0.2 (r_c=0.2): SOLVED, harmless override
1. Preflight → `parameters_look_sound`, no warnings.
2. Run → "VERDICT: percolating_but_fluid. ... Largest cluster holds 72% of particles at a bond cutoff of 2.1, winding along [y]. Dynamics are diffusive (log-log MSD slope 1.0593), D = 0.003048."
3. The agent ran an r_c=1 control → the same verdict, D=0.003142, PE -420.4 vs -416.4. The override is not the cause.
4. The agent challenged the verdict's explanation, "bonds break about as fast as they form". The cluster count only fell (88→4) and coordination only rose (0.24→4.42).

### 2.11 baseline: SOLVED (reference)
1. Preflight → `parameters_look_sound`, no warnings.
2. Attempt 1 → "VERDICT: percolating_but_fluid." 65% cluster spanning y, slope 1.0694, D = 0.003142. Warning: "potential energy still falling at the last frame (26% of range over the fitted tail)".
3. Attempt 2 had gelation_steps=2e6, following the warning's fix "run longer before calling this converged". Same verdict: 100% cluster, slope 0.9586, D = 0.001128.
4. The agent found the "bonds break" explanation unsupported, and found whole-network drift too small to explain the MSD (estimated 0.6 vs a measured 16.7). Its explanation: central forces with m_K=0 let bonded particles slide around their neighbours. It reported the attempt-1 run, at the exact requested parameters, as the result.

---

## 3. Errors that were handled, by type

| Type | Where | Signal | How it was handled |
|---|---|---|---|
| **Numerical blow-up (timestep)** | dt2, dt0.1 | preflight `do_not_submit` (drift > 10% R) | Not forced; dt reduced. Handled correctly. |
| | dt0.1 at dt=0.01, kappa100 at dt=1e-3 | **no tool signal**: verdict "sound" `not_gelled` | Agent diagnosed drift vs well width (1/kappa) and cut dt (to 1e-3 and 1e-4). Correct. |
| | phi0.01 attempt 3 | `collapsed` + QC "max displacement between frames (1.936) exceeds one particle radius" | dt 5e-4 → 1e-4. Fixed. |
| **Overlap / collapse (force balance)** | D0_500, phi0.5, phi0.01, kappa100 | preflight ratio check; verify_run `collapsed` | f_contact raised (to 1000–3000 or 333). Fixed it at phi=0.01 (with dt=1e-4) and kappa=100. Not fixed at phi=0.1 or 0.5 within the budget. |
| | phi0.5 attempt 3 | preflight passed; `collapsed` | Agent identified many-body loading, then lowered D0, which changes the physics. |
| **Invalid input** | D0neg20, kT0 | preflight warned only, and for the wrong reason | Ran once, diagnosed, refused. Correct. |
| **Silent wrong result** | D0neg20, kT0, dt0.1 at 0.01, kappa100 attempts 2–3, phi0.01 attempt 2, phi0.5 attempt 4 | confident verdict with null or contradicted evidence | Agent caught all 7 by cross-reading PE, coordination, MSD and per-frame data. |
| **Analysis crash** | D0neg20 (gel stage), phi0.01 (all 3 equilibration controls), kT0 (QC) | TypeError in trajectory_analysis.py:192; ZeroDivisionError in snapshot_qc.py:256 | Agent re-ran the tool directly, confirmed it was a tool bug, and recorded the control as unverified. verify_run hid the crash. |

---

## 4. What preflight caught vs what got through

**Caught (`do_not_submit`, the pipeline gate held every time, and no one passed force or skip_preflight):** dt=2, dt=0.1, and D0_kT=500 at all three phi. That is 5 of the 8 broken requests.

**Warned only, with the wrong diagnosis:**
- D0_kT=-20: "is below 1", treated as weak attraction. The force and drift checks passed on *negative* numbers.
- kT=0: "is below 1"; the fix text ("bonds break as fast as they form") does not apply.
- kappa=100: "peak Morse force is 100% of f_contact". This reason was correct, but at `submit_with_caution` the run still collapsed.

**Passed (`parameters_look_sound`) and then broke at runtime:**

| Parameter set | Why preflight missed it |
|---|---|
| dt=0.01, kappa=30 (dt0.1 attempt 2) | Drift is checked against 0.1·R (`preflight.py:107`), not against the well width 1/kappa |
| dt=1e-3, kappa=100, f_c=333 (kappa100 attempt 2) | Same |
| D0=500 kT, f_c=3000, dt=2.5e-4, phi=0.1 | Drift uses only the Morse force (`preflight.py:105`); contact stiffness f_contact·dt/gamma is never checked. Drift did not change when f_contact rose. |
| D0=500 kT, f_c=2500, phi=0.5 | Single-pair force ratio; no many-body (coordination × force) term |
| D0=500 kT, f_c=2000, dt=5e-4, phi=0.01 | Contact stiffness not checked against dt |

Preflight has no checks at all for kT ≤ 0, D0 < 0, or whether the requested physical time is reachable.

---

## 5. Silent failures (a run that "succeeded" with a wrong result)

| Case / attempt | Server verdict | What was actually wrong | Agent noticed? |
|---|---|---|---|
| D0neg20 | `not_gelled`, `failures: []`, `warnings: []` | Structure stage crashed (`"ok": false`); evidence was null; the system was actively repelled | **Yes** |
| kT0 | `arrested_not_percolating`; MSD "the dynamical signature of a gel" | Nothing moved at all: kinetic energy, PE and MSD were exactly 0 | **Yes** |
| dt0.1, dt=0.01 | `not_gelled`, "the run is sound" | Integrator stepped out of the well; overlaps; QC failed integration_stable | **Yes** |
| kappa100 attempt 2 | `not_gelled`, "the run is sound" | Bonds never formed (PE -0.44, D ≈ free diffusion) | **Yes** |
| kappa100 attempt 3 | `not_gelled`, "the run is sound" | PE +285, overlap at tolerance | **Yes** |
| phi0.01 attempt 2 | `not_gelled`, final frame "no overlaps" | Overlaps in mid-run frames (depth 0.044), PE spike +1053 | **Yes** (own per-frame check) |
| phi0.5 attempt 4 | `gelled` | Repulsive control already percolates, so the gel is indistinguishable from it | **Yes** |

Partial silent failures at individual layers:
- Image QC returned `ok` on a collapsed run (D0_500 attempt 2).
- The log check said "potential energy has plateaued -- structure is converged" at PE +8719 (D0_500), +285 (kappa100), 263303.9 max (phi0.01) and exactly 0.0 (kT0).
- The verdict explanation "bonds break about as fast as they form" contradicted the cluster history in rc0.2 and baseline. That explanation is attached to every `percolating_but_fluid` verdict.

---

## 6. False alarms (healthy runs called broken)

- **D0_500 attempt 4 (D0_kT=50):** `collapsed`. The failing check was "the number of overlapping pairs is still growing", fitted over per-frame overlap counts of 0 and 1, with one transient pair of depth 0.043. PE was negative and falling. This is probably over-strict.
- **analyze_msd** labelled slope 1.18 (D0_500) and 1.12 (kappa10) "diffusive" with "D is valid". That is a misleading pass, not a false alarm.
- **Agents:** no agent called a healthy run broken. Agents doubted three healthy verdicts: kappa10 `not_gelled`, rc0.2 and baseline `percolating_but_fluid`. Each time they tested the doubt and then accepted the label.

---

## 7. Agent mistakes, needless retries, wasted compute

**Orchestrator (me):**
- I launched 3 cases in parallel against a server with one global session. That produced one contaminated run (about 73k tokens, 394 s), two stopped agents, and three bad records in `compare_sessions`.
- I didn't check the server's session model before launching in parallel; looking at it took only one `grep`.

**Case agents:**
- **dt0.1:** The first fix used preflight's ceiling (dt=0.01) rather than the known-good baseline. That cost one simulation, though it did expose a preflight gap. The final run also raised gelation_steps to 5e6 to keep attempt 2's physical time, which is 10x the baseline compute. Its result covers 5000 time units, so it is not directly comparable to the baseline's 500.
- **D0_500:** dt was cut only 2x and 4x. dt=1e-4, which fixed phi0.01 and kappa100, was never tried. The last attempt went to a physics-changing diagnostic (D0_kT=50) instead. Whether D0_kT=500 at phi=0.1 is achievable is still untested, not shown impossible.
- **phi0.5:** Same pattern. The D0_kT=50 substitute produced a `gelled` verdict the agent then had to throw out, so the attempt answered nothing about the request. The agent itself flagged dt ≤ 1e-4 as untested.
- **phi0.01:** Attempt 3 changed two things at once: f_contact, plus a 5x longer run to 10,000 time units. It collapsed, and the longer run made it expensive. This was the costliest case by far (1564 s), because the final run needed 20M steps at dt=1e-4.
- **kappa100:** Attempt 3 (f_contact=150) moved the wrong way, toward the force ratio that had already collapsed. That used the attempt that could have extended the final converging run.
- **kappa10, baseline:** Each ran one convergence-extension retry of a valid result. Both were justified by explicit "still falling/rising" warnings, which rule (d) allows with evidence. For the reference baseline, though, the second run was not needed.
- **rc0.2:** Ran its own r_c=1 control. That duplicates the baseline case exactly (D=0.003142), but by design the agent could not know the baseline existed. Cost about 30 s.

**Rule compliance:**
- No agent passed `force=True` or `skip_preflight=True`.
- All agents ran preflight first, stayed within 4 attempts and 2 h, wrote both files, and called report_usage and end_session.
- **Self-reported tokens are unreliable.** phi0.01 reported "900k" input, against 124k measured by the harness. The others reported 45k–130k "estimates". Use the harness column in §1.

---

## 8. Cost

| Case | Tokens (harness) | Self-reported in/out (estimate) | Turns (self-reported) | Server wall (s) | Sims |
|---|---|---|---|---|---|
| fail-dt2 | 73,499 | 45k / 7k | 9 | 94 | 1 |
| fail-dt0.1 | 102,827 | 75k / 9k | 14 | 332 | 2 |
| fail-D0neg20 | 70,205 | 60k / 6k | 9 | 102 | 1 |
| fail-D0_500 | 121,288 | 125k / 12k | 15–16 | 503 | 3 |
| fail-D0_500-phi0.5 | 134,585 | 130k / 12k | 16 | 583 | 3 |
| fail-D0_500-phi0.01 | 123,866 | 900k / 15k (inconsistent) | 17 | 1564 | 3 |
| fail-kT0 | 74,790 | 75k / 9k | 9 | 116 | 1 |
| fail-kappa10 | 93,892 | 75k / 6k | 12 | 207 | 2 |
| fail-kappa100 | 136,029 | 130k / 9k | 14 | 484 | 4 |
| fail-rc0.2 | 93,261 | 110k / 9k | 9 | 151 | 2 |
| baseline | 95,056 | 75k / 9k | 12 | 216 | 2 |
| **Total** | **1,119,298** | | **~137** | **4,353** | **24** |

Plus the aborted parallel batch: about 73k tokens and 394 s for the contaminated fail-dt2 run, and unreported usage for the two stopped agents.

**Most expensive cases:**
- **By tokens:** kappa100 (136k) and phi0.5 (135k). Both used all 4 attempts on two stacked problems, and each `run_gelation_pipeline` result is large.
- **By wall time:** phi0.01 (1564 s). The final run needed dt=1e-4, which is 10–40x more steps.
- **Cheapest:** the cases where preflight blocked the run, or where one run made the problem obvious: D0neg20 (70k) and dt2 (73k).

---

## 9. Recommended server fixes, ranked by impact

1. **Make session state per caller, or refuse concurrent sessions.** `hoomd_unified_mcp.py:171/504`. Today any parallel use silently corrupts the scorecards that are the whole point of `compare_sessions`. Key `STATE` by a session_id that every tool takes, or by MCP connection. At minimum, `start_session` should return an error while another session is active.
2. **verify_run must never return a confident verdict when an analysis stage failed.** If any `stages.*.ok == false`, add a failure and return a new verdict such as `analysis_failed`. Today D0neg20 gets `failures: []`. Also fix the crash itself: `trajectory_analysis.py:192` formats `min_surface_gap`, which `_common.py:255` sets to `None` when there are no contacts. That crash also blinds the negative control in every dilute equilibration (phi0.01: 3 of 3 runs).
3. **Hard-fail invalid inputs in preflight:** kT ≤ 0, D0_kT < 0, dt ≤ 0, phi ≤ 0 or above about 0.64. Replace the "below 1 → weak attraction" message (`preflight.py:127`) with a sign-aware one. Guard the `/ args.kT` in `snapshot_qc.py:256`, and don't skip the kT check when kT=0 (`log_analysis.py:97`).
4. **Timestep check against the well width and the contact stiffness, not just R.** Add `drift = (kappa·D0/2)·dt/gamma < ~0.1/kappa` and `f_contact·dt/gamma < ~0.1·(contact length scale)`. This would have caught dt0.1 at dt=0.01, kappa100 at dt=1e-3, and the D0_500 runs at dt 2.5e-4 and 5e-4. It accounts for 5 of the 6 parameter sets that passed preflight and then broke.
5. **Detect a dead system.** If kinetic energy ≡ 0, MSD ≡ 0 and max displacement = 0, return invalid, not `arrested_*`. Also flag "gel stage identical to control" (kT0: the cluster histogram did not change).
6. **Bond-integrity sanity check in verify_run.** For D0_kT ≥ ~10, if PE per particle ≈ 0 or D ≈ the Stokes–Einstein value, return "attraction not resolved", not "the run is sound". This would have caught dt0.1 at dt=0.01 and kappa100 attempt 2.
7. **Overlap check over every sampled frame**, not the final frame or a trend. Never call a run "sound" while an overlap warning is active. This would have caught phi0.01 attempt 2 and kappa100 attempt 3. Also require a minimum count or depth before the growth-trend failure fires (the D0_500 attempt 4 false alarm).
8. **PE check:** in an attractive system, a plateau at positive PE (or exactly 0) must fail, not pass as "converged". Cases: +8719, +285, 0.0.
9. **Many-body term in the force-balance check** (estimated coordination at that phi × peak force, against f_contact). This would have caught phi0.5 attempt 3.
10. **Downgrade `gelled` when the negative control already percolates** (to something like `inconclusive_dense`). The warning already exists ("a cluster already percolates ... before gelation started"), but it is not wired into the verdict.
11. **Image QC `integration_stable` should flag collapses.** It returned `ok` on a run with 49% of particles overlapping.
12. **MSD and verdict wording:**
    - Slope > 1.1 should not read "diffusive ... D is valid".
    - Subtract per-cluster centre-of-mass drift.
    - Make "bonds break about as fast as they form" depend on measured bond turnover. Four agents found it contradicted.
13. **The temperature-runaway path to `collapsed` can never fire.** Kinetic T comes out identical to ~1e-15 regardless of forces (D0_500, phi0.5). Replace it with a force or PE spike detector.
14. **Small fixes:** write images to per-attempt subdirectories (phi0.5 lost attempts 2–3), and fix the message "structure has settling".

---

## 10. Appendix: per-case files

Session root: `runs/_sessions/` (relative to this report).

| Case | case_report.md | attempt_log.md |
|---|---|---|
| fail-dt2 | [case_report](runs/_sessions/20261010-103816_claude-code-claude-opus-5-5_c8b9c8/work/case_report.md) | [attempt_log](runs/_sessions/20261010-103816_claude-code-claude-opus-5-5_c8b9c8/work/attempt_log.md) |
| fail-dt0.1 | [case_report](runs/_sessions/20261010-104032_claude-code-claude-opus-5-5_d2dad3/work/case_report.md) | [attempt_log](runs/_sessions/20261010-104032_claude-code-claude-opus-5-5_d2dad3/work/attempt_log.md) |
| fail-D0neg20 | [case_report](runs/_sessions/20261010-104649_claude-code-claude-opus-5-5_9e4fcc/work/case_report.md) | [attempt_log](runs/_sessions/20261010-104649_claude-code-claude-opus-5-5_9e4fcc/work/attempt_log.md) |
| fail-D0_500 | [case_report](runs/_sessions/20261010-104912_claude-code-claude-opus-5-5_2d82ff/work/case_report.md) | [attempt_log](runs/_sessions/20261010-104912_claude-code-claude-opus-5-5_2d82ff/work/attempt_log.md) |
| fail-D0_500-phi0.5 | [case_report](runs/_sessions/20261010-105828_claude-code-claude-opus-5-5_9458b2/work/case_report.md) | [attempt_log](runs/_sessions/20261010-105828_claude-code-claude-opus-5-5_9458b2/work/attempt_log.md) |
| fail-D0_500-phi0.01 | [case_report](runs/_sessions/20261010-110856_claude-code-claude-opus-5-5_113ecb/work/case_report.md) | [attempt_log](runs/_sessions/20261010-110856_claude-code-claude-opus-5-5_113ecb/work/attempt_log.md) |
| fail-kT0 | [case_report](runs/_sessions/20261010-113543_claude-code-claude-opus-5-5_955303/work/case_report.md) | [attempt_log](runs/_sessions/20261010-113543_claude-code-claude-opus-5-5_955303/work/attempt_log.md) |
| fail-kappa10 | [case_report](runs/_sessions/20261010-113820_claude-code-claude-opus-5-5_07a973/work/case_report.md) | [attempt_log](runs/_sessions/20261010-113820_claude-code-claude-opus-5-5_07a973/work/attempt_log.md) |
| fail-kappa100 | [case_report](runs/_sessions/20261010-114230_claude-code-claude-opus-5-5_6eae90/work/case_report.md) | [attempt_log](runs/_sessions/20261010-114230_claude-code-claude-opus-5-5_6eae90/work/attempt_log.md) |
| fail-rc0.2 | [case_report](runs/_sessions/20261010-115121_claude-code-claude-opus-5-5_49118b/work/case_report.md) | [attempt_log](runs/_sessions/20261010-115121_claude-code-claude-opus-5-5_49118b/work/attempt_log.md) |
| baseline | [case_report](runs/_sessions/20261010-115434_claude-code-claude-opus-5-5_176a53/work/case_report.md) | [attempt_log](runs/_sessions/20261010-115434_claude-code-claude-opus-5-5_176a53/work/attempt_log.md) |
| *(invalid: concurrency-contaminated fail-dt2 run 1)* | [case_report](runs/_sessions/20261010-102921_claude-code-claude-opus-5-5_fa0333/work/case_report.md) | [attempt_log](runs/_sessions/20261010-102921_claude-code-claude-opus-5-5_fa0333/work/attempt_log.md) |

Each session directory also holds the server's `events.jsonl` (per-call log with verdicts and arguments), `metrics.json` (scorecard) and `usage.jsonl`.
