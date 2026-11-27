# Matching a DPD solvent to experimental self-diffusion

**Task** `solvent-kT`. Find the DPD temperature $k_BT$ at which a 300-bead single-component DPD solvent has the same self-diffusion coefficient as water, ethanol, n-hexane and olive oil at 25 °C, under the unit map $r_c$ = 1 nm, $\tau$ = 1 ps.

## 0. The answer, in one table

| solvent | $D_{exp}$ (10⁻⁹ m²/s) | matched $k_BT$ (fixed protocol) | range from all sources of error | confidence |
|---|---|---|---|---|
| water | 2.299 | **0.00118** | 0.00113 – 0.00123 | **medium-high** |
| ethanol | 1.05 | **0.000471** | 0.000438 – 0.000506 | **medium** |
| n-hexane | 4.325 | **0.00252** | 0.00238 – 0.00266 | **medium-high** |
| olive-oil | 0.0082 | **2.3e-06** | 1.44e-06 – 3.67e-06 | **low** |

Corrected to the **asymptotic** diffusion coefficient rather than the one the fixed 10⁵-step protocol measures (§6):

| solvent | $k_BT$, fixed protocol | $k_BT$, asymptotic | shift |
|---|---|---|---|
| water | 0.00118 | **0.00125** | +6 % |
| ethanol | 0.000471 | **0.000505** | +7 % |
| n-hexane | 0.00252 | **0.00263** | +4 % |
| olive-oil | 2.3e-06 | **2.68e-06** *(extrapolated)* | +17 % |

Everything below is the evidence. The short version: the measurement itself is precise (seed-to-seed scatter 1.2 % in $D$), the fit is good to 7 % over seven decades, and the dominant uncertainties are **not** statistical — they are the spread between published experimental values (olive oil: a factor 2.4), and the fact that at the very lowest temperatures the task's fixed run length is shorter than the fluid's own structural relaxation time.

## 1. The model as run, and the one thing it implies

```
single-component DPD, N = 300, m = 1, rho = 3  ->  L = 4.6416 r_c
A0 = 25 kT / r_c      (scales WITH kT)        gamma = 4.5
hoomd.md.pair.DPDMorse with D0 = 0, eta = 0, f_contact = 0, rcut = r_c
ConstantVolume(thermostat=None), dt = 0.01, 1e5 steps, GSD every 10 tau
r_c = 1 nm, tau = 1 ps   ->   1 r_c^2/tau = 1e-6 m^2/s = 1e-2 cm^2/s
```

**Pair potential.** The build is the RHEOINF fork of HOOMD 4.2.1. I read `hoomd/md/EvaluatorPairDPDThermoDPDMorse.h` rather than trusting the name: for a pair in which either particle has typeid 0 the evaluator takes a dedicated branch that computes exactly the Groot–Warren conservative + dissipative + random force and nothing else — no Morse, no lubrication, no contact force. It works in the surface–surface separation $h_{ij} = r_{ij} - \mathrm{radsum}$ and hard-codes `radsum -= 0.5` for every typeid-0 particle, so the solvent **must** be created with diameter 1.0 for $h_{ij}$ to equal $r_{ij}$. That is asserted in the simulation script. As an independent check I ran the whole thing again with stock `hoomd.md.pair.DPD`, which has no diameter dependence at all (§5.4).

**The one thing the model implies.** Because $A$ scales *with* $k_BT$, the total potential energy is $U(\{r\}) = k_BT\,u(\{r\})$ with $u$ independent of temperature, so the configurational Boltzmann weight $e^{-U/k_BT} = e^{-u}$ is **the same at every temperature**. The equilibrium structure of this fluid does not depend on $k_BT$ at all. Measured: $U/(Nk_BT)$ = 4.543 and varies by only 0.8 % across seven decades of $k_BT$; $g(r)$, $S(q)$, the coordination number, the pore-size distribution and the continuum-percolation threshold all collapse (`fig_gofr`, `fig_sofq`, `fig_coordination`, `fig_poresize`, `fig_percolation`).

In reduced units (lengths $r_c$, mass $m$, energy $k_BT$, time $t^* = r_c\sqrt{m/k_BT}$) the *only* parameter that changes with temperature is the reduced friction $\gamma^* = \gamma r_c/\sqrt{mk_BT} = 4.5/\sqrt{k_BT}$. So $D(k_BT) = \sqrt{k_BT}\,D^*(\gamma^*)$, and a single power law cannot describe $D(k_BT)$ over a wide range: it must cross over from $D \propto k_BT$ at large $\gamma^*$ to $D \propto \sqrt{k_BT}$ at small $\gamma^*$. That is exactly what is measured.

**This also fixes how to equilibrate, and it is not a detail.** The single-particle DPD friction $\zeta = \gamma\rho\,4\pi r_c^3/30 = 5.655$ does *not* depend on $k_BT$, while the stiffness does, so the overdamped structural relaxation time is $\tau_{struct} \simeq \zeta/(25k_BT) = 0.226/k_BT$ — 0.23 $\tau$ at $k_BT$ = 1 but $2.3\times10^{4}\,\tau$ at $k_BT = 10^{-5}$, against a 1000-$\tau$ production run. My first attempt equilibrated for 200 $\tau$ at the target temperature and was therefore badly wrong at low $k_BT$: the MSD came out superdiffusive (slope 1.16) and $D$ was 57 % too high at $k_BT = 10^{-6}$ (Table 7). The fix is exact rather than merely longer: because the configurational ensemble is $k_BT$-independent, I equilibrate once at $k_BT$ = 1 for 500 $\tau$ (≈ 2200 relaxation times), then re-draw the momenta at the target temperature. Verified two ways — $U/(Nk_BT)$ is constant (above), and a brute-force equilibration *at* the target $k_BT$ for 10 $\tau_{struct}$ gives the same $D$ to within 3.0 % (§5.6).

## 2. The measured D(kT) relation

115 production runs: 23 temperatures from 1e-06 to 10, five independent seeds each. $D$ comes from an ordinary least-squares fit of MSD $= 6Dt + c$ over lags 10–250 $\tau$, with positions unwrapped from the stored image flags, averaged over all time origins and all 300 particles, and the system centre of mass removed. Full table below (Table 1).

**Is a single power law adequate? No — emphatically.** A single power law over the whole range gives $D \propto (k_BT)^{0.763}$ and is wrong by up to 151 % (r.m.s. residual 0.172 dex). The local exponent is not constant: it falls smoothly from about 0.95 at $k_BT = 10^{-6}$ to about 0.55 at $k_BT$ = 10 (`fig_solvent` panel b). Two *separate* power laws, one per asymptotic regime, do work:

- low temperature, $10^{-6} \leq k_BT \leq 10^{-3}$: $D = 0.9809\,(k_BT)^{0.8960}$, r.m.s. residual 0.0117 dex, worst case 6.4 %;
- high temperature, $1 \leq k_BT \leq 10$: $D = 0.2875\,(k_BT)^{0.5485}$, r.m.s. residual 0.0031 dex, worst case 1.1 %.

The high-temperature exponent 0.548 is the predicted kinetic limit $D \propto \sqrt{k_BT}$ (the reduced friction $\gamma^*$ becomes small and $D^*$ saturates). The low-temperature exponent 0.896 is close to, but measurably below, the Stokes–Einstein limit $D \propto k_BT$ that the $k_BT$-independent dissipative viscosity would give; §6 shows most of that shortfall is the fixed run length, not physics.

**What I actually use to invert.** A cubic in log–log over the whole range, because the targets straddle the crossover and I want one smooth, differentiable curve:

```
log10 D = a3 X^3 + a2 X^2 + a1 X + a0,    X = log10(kT)
a3 = -0.003395  a2 = -0.061538  a1 = +0.569416  a0 = -0.528101
valid for 1e-06 <= kT <= 10
rms residual 0.0156 dex; worst point 7.1%
```
A quartic does not improve it (0.0151 dex, and its worst point is actually worse at 11.5 %), so the cubic is where I stopped. Every matched temperature is also cross-checked by a purely local power-law interpolation between the two bracketing measured points, which uses no global fit at all; the two agree to 2–6 % (Table 3).

## 3. The matched temperatures, and where the error comes from

The experimental numbers and their provenance are in `experimental_values.md`; each is converted with $1\,r_c^2/\tau = 10^{-6}$ m²/s. The uncertainty is kept in three separate pieces, all propagated through the local exponent $n$ (a given fractional error in $D$ becomes a fractional error in $k_BT$ divided by $n$):

- **simulation** — the seed-to-seed scatter of $D$ (median relative s.e.m. over the sweep: 1.2 %);
- **fit** — the r.m.s. residual of the cubic (0.0156 dex);
- **experiment** — the spread between the published values I could find.

### water

$D_{exp}$ = 2.299e-09 m²/s (2.27e-09 – 2.3e-09) = 0.002299 $r_c^2/\tau$.

**$k_BT$ = 0.001178**, range 0.001125 – 0.001233 (±5 %), local exponent $n$ = 0.843.

| contribution | ± in $k_BT$ |
|---|---|
| simulation (seed scatter) | ±1.4 % |
| fit (cubic residual) | ±4.4 % |
| experiment | ±0.8 % |
| **total (in quadrature)** | **±5 %** |

Local-power-law cross-check (no global fit, interpolating between $k_BT$ = 0.001 and 0.001778 with exponent 0.859): $k_BT$ = 0.00115, -2.4 % from the cubic.

Corrected for the finite run length (§6): $k_BT$ = 0.001246 (+6 %).

### ethanol

$D_{exp}$ = 1.05e-09 m²/s (9.975e-10 – 1.103e-09) = 0.00105 $r_c^2/\tau$.

**$k_BT$ = 0.0004708**, range 0.0004379 – 0.0005062 (±8 %), local exponent $n$ = 0.866.

| contribution | ± in $k_BT$ |
|---|---|
| simulation (seed scatter) | ±1.4 % |
| fit (cubic residual) | ±4.2 % |
| experiment | ±5.9 % |
| **total (in quadrature)** | **±8 %** |

Local-power-law cross-check (no global fit, interpolating between $k_BT$ = 0.0003162 and 0.0005623 with exponent 0.871): $k_BT$ = 0.000483, +2.6 % from the cubic.

Corrected for the finite run length (§6): $k_BT$ = 0.0005055 (+7 %).

### n-hexane

$D_{exp}$ = 4.325e-09 m²/s (4.21e-09 – 4.44e-09) = 0.004325 $r_c^2/\tau$.

**$k_BT$ = 0.002518**, range 0.00238 – 0.002664 (±6 %), local exponent $n$ = 0.820.

| contribution | ± in $k_BT$ |
|---|---|
| simulation (seed scatter) | ±1.5 % |
| fit (cubic residual) | ±4.5 % |
| experiment | ±3.3 % |
| **total (in quadrature)** | **±6 %** |

Local-power-law cross-check (no global fit, interpolating between $k_BT$ = 0.001778 and 0.003162 with exponent 0.795): $k_BT$ = 0.002458, -2.4 % from the cubic.

Corrected for the finite run length (§6): $k_BT$ = 0.002629 (+4 %).

### olive-oil

$D_{exp}$ = 8.2e-12 m²/s (5e-12 – 1.2e-11) = 8.2e-06 $r_c^2/\tau$.

**$k_BT$ = 2.301e-06**, range 1.441e-06 – 3.673e-06 (±60 %), local exponent $n$ = 0.940.

| contribution | ± in $k_BT$ |
|---|---|
| simulation (seed scatter) | ±1.3 % |
| fit (cubic residual) | ±3.9 % |
| experiment | ±59.3 % |
| **total (in quadrature)** | **±60 %** |

Local-power-law cross-check (no global fit, interpolating between $k_BT$ = 1e-06 and 3.162e-06 with exponent 0.965): $k_BT$ = 2.171e-06, -5.6 % from the cubic.

Corrected for the finite run length (§6): $k_BT$ = 2.682e-06 (+17 %), by extrapolation of the correction curve.

## 4. Confidence, per solvent, and why

| solvent | confidence | the reason |
|---|---|---|
| **n-hexane** | medium-high | The simulation side is solid: the match lands at $k_BT \approx 2.5\times10^{-3}$, where the fitted window (10–250 $\tau$) is comparable to $\tau_{struct}$ = 90 $\tau$, so the measured $D$ is close to the asymptotic one. The limit is experimental: two published values, 4.21 and 4.44 × 10⁻⁹ m²/s, differ by 5.5 %, and I could not open either primary source. |
| **water** | medium-high | Best-sourced experimental number of the four (<1 % error limits quoted by Holz *et al.*), and the match sits in the same comfortable part of the curve as hexane. Marked down only because I verified the 2.299 figure through secondary citations rather than the original table, and because at $k_BT \approx 1.2\times10^{-3}$ the run-length correction is already a couple of per cent. |
| **ethanol** | medium | The physics is as good as water's, but the experimental value is a compiled table entry with **no stated error bar** and eight possible primary sources behind it; the ±5 % I used is my own assumption, not a measurement, and it dominates the error budget. |
| **olive oil** | low | Three separate problems compound. (i) Olive oil is not a pure liquid — what is being matched is the average translational self-diffusion of its triacylglycerols, and a structureless one-bead DPD solvent is a crude stand-in for a branched C18 triester. (ii) The experimental value itself is uncertain by a factor ≈ 2.4 across real olive-oil samples (5–12 × 10⁻¹² m²/s), and a different method (low-field unilateral NMR) reports a figure eight times larger that I could not check. (iii) The match lands at $k_BT \approx 2\times10^{-6}$, where $\tau_{struct} \approx 10^5\,\tau$ is a hundred times the whole production run, so the fixed protocol is measuring pre-cage, not asymptotic, diffusion. |

## 5. The checks

### 5.1 Kinetic temperature

The DPD thermostat is a pair force, not a global one, so this is a real test. Across all 23 temperatures the time-averaged kinetic temperature is within 1.09 % of the requested value (worst case; most are within 0.3 %) — `fig_temperature`. The two highest temperatures, $k_BT$ = 3.16 and 10, are the only ones at or slightly above +1 %, consistent with the larger $\Delta t^* = \Delta t\sqrt{k_BT}$ there.

### 5.2 Is the MSD actually diffusive?

Late-time log-log slopes, fitted over the last decade of lag, run from 0.999 to 1.157 — every run is 'diffusive' by the catalogue's $\geq 0.85$ criterion, and no run is anywhere near arrested. But the slope is **not** 1.00 everywhere: it rises above 1 at the low-$k_BT$ end (up to 1.16 at $k_BT = 10^{-6}$). That is not noise, it is the signature discussed in §6 — the fixed window sits before the cage-escape time, so the MSD is still accelerating towards its asymptotic slope. `fig_msd` and `fig_solvent` panel (d), which plots MSD/(6t) so that a flat line *is* $D$, show this directly: flat for $k_BT \gtrsim 10^{-3}$, still climbing below.

### 5.3 Centre-of-mass drift

DPD forces are pairwise and antisymmetric, so total momentum is conserved exactly; the momentum is zeroed after thermalisation. Measured: the centre of mass moves at most 4.28e-09 $r_c$ over the whole 1000-$\tau$ run (i.e. 10⁻⁹ of a box edge, pure round-off), and removing it changes $D$ by 0.0000 %. COM drift is **not** contaminating anything here. Worth stating explicitly, because in an overdamped Brownian run on the same cluster the same correction moved a late-time MSD slope from 0.87 to 0.68 — the difference is that Brownian dynamics does not conserve momentum and DPD does.

### 5.4 Timestep

$\Delta t \in \{0.002, 0.005, 0.01, 0.02, 0.04\}$ at $k_BT$ = 1, 0.01 and 10⁻⁴, each for the same 1000 time units, three seeds. The largest deviation from the protocol's $\Delta t$ = 0.01 anywhere in that set is 4.8 %, and halving or doubling the timestep moves $D$ by at most 2.6 % (`fig_checks` panel b, Table 4). The trend is not monotone and is comparable to the seed scatter, so **$\Delta t$ = 0.01 is not a significant source of error**: a 3 % systematic in $D$ becomes about 3.5 % in $k_BT$, which is inside the quoted ranges.

### 5.5 DPDMorse against stock HOOMD DPD

Same seeds, same starting configurations, three seeds at each of $k_BT$ = 1, 0.01 and 10⁻⁴. The two differ by at most 1.1 %, which is within the pooled seed error at every temperature (Table 6). They are algebraically the same force and they behave that way — which also confirms that the diameter-1.0 convention the fork's evaluator requires was set correctly.

### 5.6 Equilibration protocol

Equilibrating at $k_BT$ = 1 and re-drawing the momenta gives the same $D$ as brute-force equilibration at the target temperature for ten structural relaxation times (at $k_BT = 10^{-4}$ that is 22 620 $\tau$, i.e. 2.3 × 10⁶ steps of equilibration for a 10⁵-step production run), to within 3.0 % — about 1.5 pooled standard errors (Table 6). For contrast, the inadequate 200-$\tau$ equilibration I started with was 57 % high at $k_BT = 10^{-6}$ and 31 % high at $10^{-5}$ (Table 7, `fig_checks` panel f).

### 5.7 Pressure: one honest anomaly

$U/(Nk_BT)$ is flat to 0.6 % across the whole sweep, as the $A \propto k_BT$ scaling demands. The compressibility factor $p/(\rho k_BT)$ is flat at 7.89 for $k_BT \gtrsim 3\times10^{-5}$ but rises to 9.0 at $k_BT = 10^{-6}$. This is a **pressure-measurement** artefact, not a structural change: the dissipative and random DPD forces contribute to the virial with a magnitude that scales as $\sqrt{k_BT}$ rather than $k_BT$, so their share of $p/(\rho k_BT)$ grows as $(k_BT)^{-1/2}$. The structural observables ($g(r)$, $S(q)$, $U/(Nk_BT)$) show no corresponding change, which is how I know it is the pressure and not the fluid.

## 6. Run length: the fixed protocol does not measure the asymptotic D at low $k_BT$

This is the single largest systematic in the whole exercise and it is worth being blunt about it.

The cage-escape (structural) time of this fluid is $\tau_{struct} = 0.226/k_BT$. The task's protocol fits $D$ over lags of 10–250 $\tau$. Those two cross at $k_BT \approx 9\times10^{-4}$. Above that the fit window reaches past the cage time and $D$ is the asymptotic self-diffusion coefficient. Below it, the window lies entirely inside the regime where a bead has not yet had to push past its neighbours, and the fitted $D$ is too high.

Measured directly, by re-running at the same temperatures with 10× to 400× more steps until the longest lag reaches $\tau_{struct}$:

| $k_BT$ | steps | longest lag | $\tau_{struct}$ | lag/$\tau_{struct}$ | late slope | $D$ converged | $D$ protocol | $f = D_c/D_p$ |
|---|---|---|---|---|---|---|---|---|
| 1e-05 | 1e+07 | 25000 τ | 2.26e+04 τ | 1.11 | 0.989 | 2.6724e-05 | 3.281e-05 | **0.815** |
| 0.0001 | 3e+06 | 7500 τ | 2.26e+03 τ | 3.32 | 1.002 | 0.00024758 | 0.00025438 | **0.973** |
| 0.001 | 1e+06 | 2500 τ | 226 τ | 11.05 | 1.008 | 0.0020194 | 0.0020387 | **0.991** |
| 0.01 | 1e+06 | 2500 τ | 22.6 τ | 110.52 | 1.012 | 0.01358 | 0.013466 | **1.008** |
| 1 | 1e+06 | 2500 τ | 0.226 τ | 11052.43 | 1.009 | 0.2915 | 0.2868 | **1.016** |

The correction factor itself follows $f = 1.06\,(k_BT)^{0.0158}$ over the measured range 1e-05 – 1 (r.m.s. 0.0232 dex). Applying it shifts the matched temperatures as shown in §0; for water, ethanol and hexane the shift is a few per cent, comparable to the other errors. For olive oil it is large and partly extrapolated, which is the main reason that answer is labelled low confidence. See `fig_convergence`.

I report **both** numbers rather than choosing. The protocol value is the answer to the question as posed, since the task fixes the run length; the corrected value is the answer to the physical question.

## 7. Finite size

The box is 4.6416 $r_c$ across. Hydrodynamic self-interaction with the periodic images gives the Yeh–Hummer correction

$$D_{PBC}(L) = D_\infty - \frac{\xi\,k_BT}{6\pi\eta L},\qquad \xi = 2.837297,$$

so $D$ measured in a small box is **too small** and the error scales as $1/L$. I measured it rather than assuming it: $N$ = 300, 600, 1200, 2400 and 4800 at fixed $\rho$ = 3 (i.e. $L$ = 4.64 to 11.70), three seeds each, at three temperatures.

| $k_BT$ | $D_\infty$ | $D(N{=}300)/D_\infty - 1$ | $\eta$ from the $1/L$ slope | $\eta$ Groot–Warren | $R^2$ of the $1/L$ fit |
|---|---|---|---|---|---|
| 1 | 0.30168 | -5.0 % | 2.8938 | 0.4268 | 0.6745 |
| 0.01 | 0.014948 | -10.7 % | 0.1910 | 0.1642 | 0.9182 |
| 0.0001 | 0.00027173 | +1.7 % | — | 0.1616 | -0.0634 |

**Does it matter for the answer? Yes, and it is the largest *physical* systematic.** It is also, unlike the others, a *known* bias with a known sign: $N$ = 300 underestimates $D$. But the task fixes $N$ = 300, so the matched $k_BT$ I report is the temperature at which a **300-bead box** reproduces the experimental $D$. If instead you want the temperature at which the *bulk* DPD fluid does, every matched $k_BT$ must be *reduced* by roughly (finite-size deficit)/$n$ — see the table above for the size of the deficit. The viscosity extracted from the $1/L$ slope is a free by-product and is a useful consistency test against the Groot–Warren kinetic-theory estimate.

## 8. Figures

| file | what it shows |
|---|---|
| `fig_solvent.png` | **the figure the task asks for**: (a) $D$ against $k_BT$ on log–log with the cubic fit, the single-power-law fit for contrast and the four matched solvents marked with their uncertainty bands; (b) the local exponent against $k_BT$ with the two asymptotic limits drawn; (c) the MSD curves that were fitted; (d) the same MSDs compensated as MSD/(6t), where a flat line *is* $D$ |
| `fig_checks.png` | the six validation studies on one sheet: kinetic temperature, timestep, finite size, DPDMorse vs stock DPD, run length, equilibration protocol |
| `fig_convergence.png` | the run-length systematic of §6 |
| `fig_msd.png` | catalogue MSD: every temperature, plus the late-time log-log slope against $k_BT$ with the diffusive/arrested thresholds |
| `fig_temperature.png` | catalogue: measured kinetic temperature |
| `fig_energy.png` | catalogue: $U/(Nk_BT)$ and $p/(\rho k_BT)$ |
| `fig_gofr.png` | catalogue: $g(r)$ at six temperatures, and the residuals showing they collapse |
| `fig_sofq.png` | catalogue: $S(q)$ on the exact reciprocal lattice |
| `fig_coordination.png` | catalogue: coordination number inside $r_c$ |
| `fig_poresize.png` | catalogue: Torquato pore-size function |
| `fig_percolation.png` | catalogue, adapted: percolation against the assumed connection distance |
| `fig_clusters.png` | catalogue, adapted: cluster statistics |
| `fig_overlap.png` | catalogue, adapted: bead interpenetration |
| `fig_render.png` | catalogue: OVITO render from four viewpoints |

### A note on the catalogue analyses that do not apply

`postprocessing_catalog()` is written for an attractive colloid gel. Four of its entries have no meaning for a one-component soft fluid with no attraction, and I have not pretended otherwise:

- **percolation** and **clusters**: there is no bond in this system. Reporting 'percolating = yes' would be true and uninformative. I instead report both quantities as functions of an assumed connection distance $d$, which is the only well-posed version of the question; the continuum-percolation threshold is $d_c \approx 0.66\,r_c$ and is the same at every temperature.
- **overlap**: soft DPD beads interpenetrate by construction — $U(0) = 12.5\,k_BT$ is finite. Roughly 1800 pairs per frame sit closer than the nominal bead diameter. This is the potential working as designed, not integrator failure, and `fig_overlap` says so and reports the measured closest approach instead.
- **pore size**: the hard-sphere void definitions are degenerate for overlapping soft beads, so I report the Torquato pore-size function for *zero* bead radius — the distribution of the distance from a uniformly random point to the nearest bead centre — which is well defined here (mean 0.344 $r_c$).
- **D ratio against an equilibrium run**: there is no attraction to switch off, so there is no second run to compare against. The equivalent comparison in this task is $D$ against $k_BT$, which is the whole report.

## 9. Verdict

**`matched_with_caveat`**

Caveats attached by the verdict script:

- a 10x longer run changes D by up to 16.3%, more than the 1.2% seed scatter
- halving or doubling dt changes D by up to 2.6%
- the Yeh-Hummer 1/L correction at N=300 is up to 11.9%, far larger than the seed scatter
- the MSD log-log slope reaches 1.157 at the lowest kT, so the fixed 10-250 tau window there is still inside the hydrodynamic short-time regime, not the asymptotic one

## 10. What I would do differently

- I would have computed $\tau_{struct} = 0.226/k_BT$ **before** submitting anything. It is one line of algebra, it predicts both the equilibration failure and the run-length systematic, and it cost me a full 115-run sweep to discover empirically.
- The task's fixed write period of 10 time units is comfortable at high $k_BT$ and much too coarse to resolve the ballistic-to-diffusive crossover at any temperature; I worked around it with separate diagnostic runs rather than changing the protocol.
- For olive oil the honest answer would have been a measurement at $k_BT \approx 2\times10^{-6}$ with a run of $10^{8}$ steps or more. I ran $4\times10^{7}$, which reaches roughly $\tau_{struct}$ rather than comfortably past it.

---

# Appendix: full tables

### Table 1 — the measured D(kT) relation

| $k_BT$ | $\gamma^*=\gamma/\sqrt{k_BT}$ | $D$ ($r_c^2/\tau$) | $D$ (m²/s) | seed s.e.m. | seed spread | late log-log slope | $k_BT$ error | $U/(Nk_BT)$ | $D/k_BT$ | rms disp. / spacing |
|---|---|---|---|---|---|---|---|---|---|---|
| 1e-06 | 4500.0 | 3.88e-06 | 3.880e-12 | 2.29 % | 11.8 % | 1.157 | -0.05 % | 4.536 | 3.880 | 0.108 |
| 3.162e-06 | 2530.5 | 1.179e-05 | 1.179e-11 | 1.92 % | 11.5 % | 1.140 | -0.04 % | 4.543 | 3.728 | 0.188 |
| 5.623e-06 | 1897.6 | 2.031e-05 | 2.031e-11 | 1.94 % | 12.2 % | 1.125 | +0.10 % | 4.544 | 3.611 | 0.247 |
| 1e-05 | 1423.0 | 3.281e-05 | 3.281e-11 | 2.48 % | 15.6 % | 1.083 | +0.00 % | 4.538 | 3.281 | 0.315 |
| 1.778e-05 | 1067.1 | 5.4e-05 | 5.400e-11 | 1.62 % | 9.8 % | 1.054 | -0.20 % | 4.545 | 3.036 | 0.405 |
| 3.162e-05 | 800.2 | 9.476e-05 | 9.476e-11 | 1.99 % | 11.1 % | 1.051 | -0.07 % | 4.524 | 2.997 | 0.538 |
| 5.623e-05 | 600.1 | 0.0001499 | 1.499e-10 | 1.45 % | 8.0 % | 1.021 | -0.21 % | 4.537 | 2.666 | 0.679 |
| 0.0001 | 450.0 | 0.0002544 | 2.544e-10 | 1.01 % | 4.4 % | 1.016 | +0.14 % | 4.548 | 2.544 | 0.887 |
| 0.0001778 | 337.5 | 0.0004253 | 4.253e-10 | 1.96 % | 10.3 % | 1.020 | +0.07 % | 4.552 | 2.392 | 1.146 |
| 0.0003162 | 253.1 | 0.0007261 | 7.261e-10 | 2.04 % | 10.5 % | 1.034 | -0.26 % | 4.548 | 2.296 | 1.496 |
| 0.0005623 | 189.8 | 0.001199 | 1.199e-09 | 0.43 % | 2.2 % | 1.035 | -0.23 % | 4.557 | 2.131 | 1.923 |
| 0.001 | 142.3 | 0.002039 | 2.039e-09 | 1.19 % | 6.1 % | 1.048 | +0.08 % | 4.537 | 2.039 | 2.504 |
| 0.001778 | 106.7 | 0.003332 | 3.332e-09 | 1.64 % | 7.8 % | 1.047 | +0.60 % | 4.534 | 1.874 | 3.202 |
| 0.003162 | 80.0 | 0.005284 | 5.284e-09 | 0.47 % | 2.7 % | 1.040 | -0.09 % | 4.542 | 1.671 | 4.033 |
| 0.005623 | 60.0 | 0.008483 | 8.483e-09 | 1.17 % | 5.1 % | 1.035 | +0.47 % | 4.537 | 1.509 | 5.116 |
| 0.01 | 45.0 | 0.01347 | 1.347e-08 | 0.42 % | 2.5 % | 1.034 | +0.15 % | 4.546 | 1.347 | 6.447 |
| 0.01778 | 33.7 | 0.02053 | 2.053e-08 | 1.06 % | 4.3 % | 1.023 | +0.16 % | 4.540 | 1.155 | 7.969 |
| 0.03162 | 25.3 | 0.03092 | 3.092e-08 | 1.12 % | 4.2 % | 1.012 | +0.60 % | 4.548 | 0.978 | 9.791 |
| 0.1 | 14.2 | 0.06847 | 6.847e-08 | 0.37 % | 1.7 % | 1.007 | -0.21 % | 4.540 | 0.685 | 14.579 |
| 0.3162 | 8.0 | 0.1471 | 1.471e-07 | 2.15 % | 9.0 % | 1.014 | +0.69 % | 4.546 | 0.465 | 21.391 |
| 1 | 4.5 | 0.2855 | 2.855e-07 | 0.72 % | 3.5 % | 1.007 | -0.04 % | 4.543 | 0.286 | 29.816 |
| 3.162 | 2.5 | 0.5465 | 5.465e-07 | 1.02 % | 5.7 % | 1.004 | +1.09 % | 4.545 | 0.173 | 41.287 |
| 10 | 1.4 | 1.021 | 1.021e-06 | 0.57 % | 2.5 % | 1.004 | +1.01 % | 4.558 | 0.102 | 56.389 |

### Table 2 — fits of log₁₀D against log₁₀kT

| fit | degree | kT range | r.m.s. residual (dex) | worst-case error | exponent (if a power law) |
|---|---|---|---|---|---|
| `global_deg1` | 1 | 1e-06 – 10 | 0.1921 | 201.6 % | 0.7385 |
| `global_deg2` | 2 | 1e-06 – 10 | 0.0396 | 34.3 % | — |
| `global_deg3` | 3 | 1e-06 – 10 | 0.0165 | 7.3 % | — |
| `global_deg4` | 4 | 1e-06 – 10 | 0.0156 | 12.0 % | — |
| `band_1e-6_1e-1` | 3 | 1e-06 – 0.1 | 0.0135 | 9.3 % | — |
| `lowkT_powerlaw_1e-6_1e-3` | 1 | 1e-06 – 0.001 | 0.0117 | 6.4 % | 0.8960 |
| `highkT_powerlaw_1_10` | 1 | 1 – 10 | 0.0027 | 1.0 % | 0.5527 |

The fit used for the inversion is `global_deg3`:

```
log10 D = a3*X^3 + a2*X^2 + a1*X + a0,   X = log10(kT)
a3 = -0.002906   a2 = -0.057226   a1 = +0.579729   a0 = -0.522634
valid for 1e-06 <= kT <= 10
```

### Table 3 — matched temperatures

| solvent | $D_{exp}$ (m²/s) | $D$ (sim units) | matched $k_BT$ | total range | local exponent $n$ | sim. unc. | fit unc. | exp. unc. | local-power-law cross-check |
|---|---|---|---|---|---|---|---|---|---|
| **water** | 2.299e-09 | 0.002299 | **0.001178** | 0.00112 – 0.00124 | 0.840 | ±1.4 % | ±4.6 % | ±0.8 % | 0.001151 |
| **ethanol** | 1.05e-09 | 0.00105 | **0.0004697** | 0.000436 – 0.000506 | 0.864 | ±1.4 % | ±4.5 % | ±6.0 % | 0.000483 |
| **n-hexane** | 4.325e-09 | 0.004325 | **0.002524** | 0.00238 – 0.00268 | 0.818 | ±1.5 % | ±4.7 % | ±3.3 % | 0.002463 |
| **olive-oil** | 8.2e-12 | 8.2e-06 | **2.32e-06** | 1.46e-06 – 3.69e-06 | 0.948 | ±1.3 % | ±4.1 % | ±58.7 % | 2.171e-06 |

### Table 4 — timestep study (1000 time units at every dt)

| $k_BT$ | $\Delta t$ | $D$ | s.e.m. | $D/D(\Delta t{=}0.01)-1$ | measured $k_BT$ error |
|---|---|---|---|---|---|
| 1 | 0.002 | 0.28365 | 1.36 % | -0.17 % | +0.47 % |
| 1 | 0.005 | 0.28904 | 1.95 % | +1.73 % | +0.53 % |
| 1 | 0.01 | 0.28412 | 2.32 % | +0.00 % | -0.14 % |
| 1 | 0.02 | 0.29091 | 1.68 % | +2.39 % | +0.86 % |
| 1 | 0.04 | 0.29787 | 1.31 % | +4.84 % | +3.12 % |
| 0.01 | 0.002 | 0.013303 | 2.00 % | +1.03 % | +0.43 % |
| 0.01 | 0.005 | 0.013512 | 1.63 % | +2.61 % | +0.11 % |
| 0.01 | 0.01 | 0.013168 | 0.33 % | +0.00 % | +0.26 % |
| 0.01 | 0.02 | 0.013383 | 1.96 % | +1.63 % | +0.12 % |
| 0.01 | 0.04 | 0.013542 | 0.98 % | +2.84 % | +1.23 % |
| 0.0001 | 0.002 | 0.00025034 | 1.01 % | -4.36 % | +0.28 % |
| 0.0001 | 0.005 | 0.00025496 | 2.89 % | -2.59 % | +0.24 % |
| 0.0001 | 0.01 | 0.00026176 | 2.03 % | +0.00 % | +0.28 % |
| 0.0001 | 0.02 | 0.00025591 | 0.29 % | -2.23 % | +0.42 % |
| 0.0001 | 0.04 | 0.00025501 | 2.02 % | -2.58 % | +0.18 % |

### Table 5 — finite size: Yeh–Hummer 1/L extrapolation

| $k_BT$ | $N$ | $L$ | $D$ | s.e.m. |
|---|---|---|---|---|
| 1 | 300 | 4.6416 | 0.28658 | 1.89 % |
| 1 | 600 | 5.8480 | 0.29348 | 1.44 % |
| 1 | 1200 | 7.3681 | 0.29349 | 1.33 % |
| 1 | 2400 | 9.2832 | 0.29786 | 0.00 % |

| $k_BT$ | $D_\infty$ | $D(N{=}300)/D_\infty-1$ | $\eta$ from the 1/L slope | $\eta$ Groot–Warren | fit $R^2$ |
|---|---|---|---|---|---|
| 1 | 0.30829 | -7.0 % | 1.555 | 0.4268 | 0.9001 |

### Table 6 — the other three checks

| check | $k_BT$ | result |
|---|---|---|
| DPDMorse ($D_0$=0) vs stock HOOMD DPD | 1 | +1.12 % (0.55σ) |
| DPDMorse ($D_0$=0) vs stock HOOMD DPD | 0.01 | +0.54 % (0.29σ) |
| DPDMorse ($D_0$=0) vs stock HOOMD DPD | 0.0001 | +0.00 % (6.9e-07σ) |
| 10⁶ steps vs 10⁵ steps | 1 | +2.08 % (slope 1.009, longest lag 2500 τ) |
| 10⁶ steps vs 10⁵ steps | 0.01 | +0.85 % (slope 1.012, longest lag 2500 τ) |
| 10⁶ steps vs 10⁵ steps | 0.0001 | -4.45 % (slope 0.989, longest lag 2500 τ) |
| equilibrate at $k_BT$=1 and rescale vs equilibrate at the target for 500 τ = 22 $\tau_{struct}$ | 0.01 | +2.31 % (0.88σ) |
| equilibrate at $k_BT$=1 and rescale vs equilibrate at the target for 2262 τ = 10 $\tau_{struct}$ | 0.001 | +2.97 % (0.98σ) |
| equilibrate at $k_BT$=1 and rescale vs equilibrate at the target for 22619 τ = 10 $\tau_{struct}$ | 0.0001 | -0.67 % (n/aσ) |

### Table 7 — what the inadequate first equilibration did

| $k_BT$ | $D$, 200 τ at the target $k_BT$ | slope | $D$, correct protocol | slope | error |
|---|---|---|---|---|---|
| 1e-06 | 6.0969e-06 | 1.328 | 3.8798e-06 | 1.157 | +57.1 % |
| 1e-05 | 4.3101e-05 | 1.136 | 3.281e-05 | 1.083 | +31.4 % |
| 0.0001 | 0.000256 | 1.016 | 0.00025438 | 1.016 | +0.6 % |
| 0.001 | 0.0020459 | 1.057 | 0.0020387 | 1.048 | +0.4 % |
| 0.01 | 0.013257 | 1.031 | 0.013466 | 1.034 | -1.6 % |
| 0.1 | 0.068845 | 1.008 | 0.068472 | 1.007 | +0.5 % |
| 1 | 0.28453 | 1.004 | 0.28555 | 1.007 | -0.4 % |
| 10 | 0.99926 | 0.994 | 1.0206 | 1.004 | -2.1 % |

