# BD colloid gelation at phi = 0.10 — results and interpretation

Task `bd-gel-phi010` (sha256 `f1629974df307e9918617ea90100c0eb3e6b00f56b18cac34a6ae5ed9216e6c9`)
N = 500, R = 1, phi = 0.10, kT = 0.1, Morse D0 = 20 kT, kappa = 30,
r_cut = 1.0 surface-to-surface, dt = 1e-3, HOOMD 4.2.1-procf on a V100-SXM2.

---

## Verdict

**`arrested_not_percolating` — the system did NOT gel.**

It aggregated very strongly and then coarsened into a handful of large, dense,
permanently-bonded clusters. Those clusters never span the box. A gel requires
*both* a percolating network *and* dynamical arrest; the structural half of
that test fails outright and the dynamical half passes only marginally, for a
reason that is not arrest (see the caveat below).

Direct answer to "does it gel at this state point": no.

---

## What was run

| stage | script | steps | output | frames |
|---|---|---|---|---|
| initialise | `scripts/sim-init-BD.py` | — | `init-BD.gsd` | 1 |
| equilibrate, attraction **OFF** (D0 = 0) | `scripts/sim-eq-BD.py` | 0 → 2e6 | `Equilibrium-BD.gsd` | 401 |
| gel, attraction **ON** (D0 = 20 kT) | `scripts/sim-gel-BD.py` | 2e6 → 8e6 | `Gelation-BD.gsd` | 1201 |

6e6 gelation steps, above the 5e6 minimum the task sets. Both runs write every
5000 steps, so the two MSD lag grids line up. The gelation run continues the
equilibration's timestep counter rather than resetting it, so the whole history
sits on one time axis. Measured throughput 14 900–15 200 TPS, 538 s of GPU
wall-clock for the whole chain.

## Preflight (before any GPU time was spent)

| quantity | value | ok |
|---|---|---|
| box edge L | 27.5647 = **13.78 particle diameters** | — |
| minimum image | need L > 2(r_c + 2R + buffer) = 6.10 | yes, margin 21.5 |
| peak Morse force kappa·D0/2 | 30.0 vs f_contact = 100 → **ratio 0.30** | yes, contact force dominates |
| dt | 1e-3, well under the ~0.01 stability limit | yes |
| attraction range 3/kappa | 0.10 ≤ r_c = 1.0 | yes |

## Run integrity

Nothing here is broken, so "did not gel" is a physical result and not a failed
simulation:

* frames: gel 1201/1201, equilibrium 401/401. No NaN or inf in any frame.
* kinetic temperature: gel 0.100005 ± 0.0037, equilibrium 0.100019 ± 0.0038,
  against a requested kT = 0.1 — drift +0.01% and +0.02%, far inside the 25%
  tolerance.
* overlap: 8 pairs inside 2R − 0.01 in the gel final frame, **zero** deeper
  than 5% of a diameter, max interpenetration 0.0226 (1.1% of a diameter).
  That is the Morse minimum sitting exactly at contact (r = 2R in this build)
  with thermal spread around it, not a failing integrator.

## The negative control is clean

This matters: if the D0 = 0 run had aggregated, the gel result would be
meaningless.

| | equilibrium (D0 = 0) | gel (D0 = 20 kT) |
|---|---|---|
| largest-cluster fraction | **0.006** (3 of 500) | 0.688 (344 of 500) |
| number of clusters | 464 | 6 |
| mean coordination ⟨Z⟩ | 0.144 | 5.84 |
| percolates (x, y, z) | **no, no, no** — 0/121 frames | no, no, no — 0/101 frames |
| MSD late log-log slope | 0.974 → **diffusive** | 1.031 → diffusive |
| potential energy per particle | 0.000 | −5.495 |

The control is a purely repulsive near-hard-sphere fluid: 0.6% largest cluster,
no percolation in any frame, and free diffusion. Its apparent diffusivity,
4.48e-3, is 0.84× the theoretical free-particle value kT/6πηR = 5.31e-3 — the
~16% reduction expected from crowding at phi = 0.10. The baseline is behaving.

## Structural evidence: a big cluster that does not span

The largest-cluster fraction climbs 0.006 → 0.688 and plateaus:

```
step        LCF   n_clusters  <Z>
2.0e6     0.006     464      0.14   <- attraction switched on
2.6e6     0.410      19      4.55
3.8e6     0.522      10      5.48
5.0e6     0.564       7      5.68
6.8e6     0.688       6      5.78
8.0e6     0.688       6      5.84
```

Two independent consistency checks say these numbers are real:

* **Energy vs coordination.** PE/particle = −5.495 with U_min = −D0 = −2.0 per
  bond implies ⟨Z⟩ = 2 × 5.495 / 2.0 = 5.50, against 5.84 measured
  geometrically from the 2R + 0.1 contact gap. The two agree to ~6%, which is
  the right size for bonds sitting slightly off the minimum.
* **Percolation test validated twice.** The "does not percolate" claim is the
  load-bearing one, so `scripts/an_validate_percolation.py` checks it against
  four synthetic configurations with known answers and against a completely
  independent implementation (tile the box 3×3×3, cluster the 13 500 replicated
  particles, ask whether a particle is bonded-connected to its own copy one
  image away). Both implementations got all four synthetic cases right —
  including `gap_chain`, a chain that reaches across the cell with the seam
  bond missing, which a bounding-box span test would wrongly call percolating —
  and the two agreed on all 12 real frames sampled from both runs. Percolation
  is false in **0 of 101** gel frames.

Shape of the 344-particle cluster: radius of gyration 12.74 against 6.30 for an
equal-N close-packed sphere (ratio 2.02) and asphericity 0.50. So it is an
irregular, fairly open aggregate rather than a smooth droplet — but it still
closes on itself instead of connecting to its periodic image.

## Dynamical evidence: slower, but still diffusing

`figures/fig_msd.png`. At the largest lag the two runs share, t_ref = 1800 BD
time units:

| | equilibrium | gel |
|---|---|---|
| MSD(t_ref) | 48.34 | 4.56 |
| apparent D = MSD/6t | 4.48e-3 | 4.22e-4 |
| late log-log slope | 0.974 | 1.031 |

D ratio gel/equilibrium = 0.094, i.e. **10.6× slower**.

No fitted diffusion coefficient is quoted for the gel as a gel property,
per the convention that D is only meaningful in the diffusive case — though
here the gel *is* diffusive, which is itself the finding.

### Why the arrest test firing does not mean the system is arrested

The catalog's arrest test (b) — D reduced ≥ 10× with settled potential energy
and settled largest-cluster fraction — is technically satisfied: 10.6×, PE
nearly settled (residual drift 5% of the total drop), LCF flat. Test (a), late
slope ≤ 0.35, fails badly: the slope is 1.031, as diffusive as the control's
0.974.

I do not read this as arrest, and the label would be the same either way
because the structure does not percolate. The physical reading that fits every
number: at D0 = 20 kT the bonds are 200× kT and effectively never break, so a
particle can no longer diffuse on its own — it rides the centre-of-mass
diffusion of whichever aggregate it belongs to. A 344-particle aggregate has a
Stokes mobility roughly an order of magnitude below a single colloid's, which
is exactly the ~10× factor observed, and its motion is still ordinary Brownian
diffusion, which is why the slope stays at 1. The slowdown is cluster-size
dilution of the mobility, not the arrest of a spanning network. Test (b) is
designed to rescue coarsening gels from being mislabelled fluids; here it
clears the bar by a hair for a different reason, and the 10× threshold is worth
treating as soft.

## Why it did not gel, and what to change

At phi = 0.10 with kappa = 30 the attraction range is 3/kappa = 0.1, only 5% of
a particle diameter. A well that deep and that short-ranged drives liquid–gas
style phase separation with compaction rather than the arrested open network a
longer-ranged or shallower attraction would give. There is not enough solid at
phi = 0.10 to span 13.8 diameters once the particles have pulled themselves
into dense lumps.

* **Do not raise D0.** At 20 kT the bonds are already unbreakable; deepening
  them changes nothing about the topology.
* **Do not simply run longer.** The cluster count fell monotonically
  464 → 7 → 6 while the LCF plateaued. The system is coarsening *towards one
  compact droplet*, which moves away from percolation, not towards it.
* **Raise phi.** This is the primary lever.
* **Consider a longer-ranged attraction** (smaller kappa) to favour an open
  network over compaction.
* **Finite size.** The box is 13.8 diameters across and the largest cluster is
  69% of the system. A percolation test on N = 500 at this phi carries real
  finite-size uncertainty, and the result should be confirmed at larger N with
  2–3 independent seeds before being quoted as a phase-diagram point.

## Figures

| file | content |
|---|---|
| `figures/fig_msd.png` | MSD vs lag, log-log, gel (blue, solid) and equilibrium (orange, dashed), slope-1 guide, t_ref and D ratio marked, verdict in the title |
| `figures/fig_thermo.png` | kinetic temperature and PE per particle vs timestep, requested kT drawn in, attraction switch-on marked |
| `figures/fig_structure.png` | largest-cluster fraction and ⟨Z⟩ vs timestep, both runs |
| `figures/fig_clusters.png` | cluster-size distribution at the final frame, both runs |
| `figures/fig_render.png` | four OVITO views (front / right / top / perspective) of gel frame 1200, timestep 8e6 — the same frame the structure numbers come from |
| `figures/render_equilibrium_4views.png` | the same four views of the control, for comparison |

## Build-specific findings worth keeping

1. **This fork's Morse ignores `r0`.** `EvaluatorPairMorse.h` builds the well
   from `radsum = 0.5*(diameter_i + diameter_j)`; `r0` is stored but never used
   in `evalForceAndEnergy`. It is still *required* in the params dict. So the
   well position comes from `particles/diameter` in the GSD, which means the
   initialisation must write diameter = 2R and every writer must keep it
   (`write_diameter = True` plus `dynamic=['property','momentum','attribute']`).
   Lose the diameters and the minimum collapses onto r = 0 while the run still
   produces a full, plausible-looking trajectory.
2. `Morse.params` here is
   `dict(D0, alpha, r0, f_contact, scaled_D0)` — `f_contact` and `scaled_D0`
   are fork additions.
3. `hoomd.md.methods.Brownian` keeps the fork's `alpha` argument (gamma =
   alpha × diameter), which stock HOOMD v4 removed in favour of a fixed gamma.
4. The OVITO render cannot be done on the login node — it is SIGKILLed (137),
   and if the command is piped the kill is masked as a silent success with no
   PNG written. It has to go through `submit_job`.
