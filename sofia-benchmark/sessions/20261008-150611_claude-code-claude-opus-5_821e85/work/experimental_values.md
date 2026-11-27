# Experimental self-diffusion coefficients used as targets (25 °C, 1 atm)

Every number below is the **translational self-diffusion coefficient of the neat
liquid at 25 °C / 298.15 K and atmospheric pressure**. The last column of each
entry says plainly what I was able to verify and what I was not.

Unit mapping used to convert to simulation units: the task fixes
`r_c = 1 nm` and `tau = 1 ps`, so

```
1 r_c^2 / tau  =  (1e-9 m)^2 / (1e-12 s)  =  1e-6 m^2/s  =  1e-2 cm^2/s
D_sim = D_exp[m^2/s] / 1e-6
```

| solvent | D (10^-9 m^2/s) | D (sim units, r_c^2/tau) | spread used as experimental uncertainty |
|---|---|---|---|
| water | 2.299 | 2.299e-3 | 2.27 – 2.30 (±1.5 %) |
| ethanol | 1.05 | 1.05e-3 | ±0.05 assumed (±5 %, see note) |
| n-hexane | 4.21 **or** 4.44 | 4.21e-3 – 4.44e-3 | 4.21 – 4.44 (±2.7 % about the midpoint 4.33) |
| olive oil (TAG) | 0.0082 | 8.2e-6 | 5e-3 – 12e-3 across individual oils; 6.5e-2 from one dissenting method |

---

## 1. Water — 2.299 × 10^-9 m^2 s^-1

**Value taken:** D(25 °C) = 2.299 × 10^-9 m^2 s^-1.

**Primary source:** M. Holz, S. R. Heil, A. Sacco, *"Temperature-dependent
self-diffusion coefficients of water and six selected molecular liquids for
calibration in accurate ^1H NMR PFG measurements"*, **Phys. Chem. Chem. Phys.
2** (2000) 4740–4742, DOI `10.1039/b005319h`. ^1H PFG NMR from +5 to +55 °C,
combined with tracer literature data and fitted to a Speedy–Angell power law;
the authors quote **error limits < 1 %** for the water primary standard.

**Verification status: PARTIAL.** I confirmed from the RSC listing that the
paper exists, covers water from 5 to 55 °C by ^1H PFG NMR, and quotes <1 %
error limits. The RSC full text returned HTTP 403, so **I did not read the
2.299 figure in the original table.** I took it from two independent secondary
citations:

* arXiv:2411.12545 (2024), *"When Theory Meets Experiment: ... ^1H NMR Dipolar
  Relaxation Rates in Neat Liquid Water"*, which cites "the experimental
  self-diffusion coefficient at 298 K of 2.299 × 10^-9 m^2 s^-1 by Holz and
  coworkers using ^1H PFG NMR";
* a Hebrew University diffusion-NMR reference page, "at 25 °C the
  self-diffusion constant of water is 2.299 × 10^-9 m^2 s^-1".

**Disagreement between sources:** Krynicki et al. give 2.3 × 10^-9; a 1978 ^2H
tracer study gives 2.27 × 10^-9 m^2 s^-1 extrapolated to 25 °C; a 2021 review
notes explicitly that different sources disagree on water self-diffusion at
1 atm. **Range adopted: 2.27 – 2.30 × 10^-9 m^2 s^-1 (±1.5 %).**

## 2. Ethanol — 1.05 × 10^-9 m^2 s^-1

**Value taken:** D(298.15 K, 1 bar) = 1.05 × 10^-9 m^2 s^-1.

**Source actually read:** B. Zêzere, T. V. B. Fonseca, I. Portugal,
M. M. Q. Simões, C. M. Silva, J. R. B. Gomes, *"Influence of Ethanol
Parametrization on Diffusion Coefficients Using OPLS-AA Force Field"*,
**Int. J. Mol. Sci. 24** (2023) 7316, DOI `10.3390/ijms24087316`. Table 3 lists
the **experimental** D11 of liquid ethanol at 298.15 K / 1 bar as
**1.05 × 10^-9 m^2 s^-1** (their simulated value 1.01, deviation −3.81 %).

**Verification status: VERIFIED AS A COMPILED VALUE, NOT AT SOURCE.** I read
Table 3 of the 2023 paper directly. That paper does **not** attribute the
single 298.15 K value to one measurement; its Table 5 lists eight experimental
references collectively for ethanol D11 over 298.15–333.15 K:

* S. Meckl, M. D. Zeidler, *Mol. Phys.* **63** (1988) 85–95
* A. P. Hardt et al., *J. Phys. Chem.* **63** (1959) 2059–2061
* R. E. Rathbun, A. L. Babb, *J. Phys. Chem.* **65** (1961) 1072–1074
* R. L. Hurle, A. J. Easteal, L. A. Woolf, *J. Chem. Soc. Faraday Trans. 1*
  **81** (1985) 769
* P. A. Johnson, A. L. Babb, *J. Phys. Chem.* **60** (1956) 14–19
* J. R. Partington, R. F. Hudson, K. W. Bagnall, *Nature* **169** (1952) 583–584
* K. Graupner, E. R. S. Winter, *J. Chem. Soc.* (1952) 1145–1150
* M. Holz, H. Weingärtner, *J. Magn. Reson.* **92** (1991) 115–125

**No error bar is given in that table.** Simulation papers in the same area
quote ~10 % as the typical experimental uncertainty on liquid self-diffusion;
I adopt a conservative **±5 %** for ethanol, which is wider than the scatter
between modern PFG-NMR determinations but narrower than that 10 % blanket
figure. This assumption is flagged in the report.

## 3. n-Hexane — 4.21 or 4.44 × 10^-9 m^2 s^-1 (sources disagree)

**Values found:** 4.21 × 10^-9 **and** 4.44 × 10^-9 m^2 s^-1 at 298.15 K,
1 atm; also 3.93 × 10^-9 at 294.15 K.

**Where I found them:** the sentence *"The experimental n-hexane diffusion
coefficients are 4.21 or 4.44 (10^-9) m^2 s^-1 at 298.15 K [refs 49,50] and
3.93 (10^-9) at 294.15 K on 1 atm"* appears in
L. F. Gladden / M. D. Mantle / L. F. D'Agostino / G. D. Moggridge,
*"Prediction of binary diffusion coefficients in non-ideal mixtures from NMR
data: Hexane–nitrobenzene near its consolute point"*, **Chem. Eng. Sci. 66**
(2011), DOI `10.1016/j.ces.2011.05.014`.

**Verification status: NOT VERIFIED AT SOURCE.** I read that sentence only as
an indexed snippet of the paper; I could not open the full text, and therefore
could not identify which papers its references 49 and 50 are. The canonical
primary measurement is

* K. R. Harris, *"Temperature and density dependence of the self-diffusion
  coefficient of n-hexane from 223 to 333 K and up to 400 MPa"*, **J. Chem.
  Soc., Faraday Trans. 1, 78** (1982) 2265–2274, DOI `10.1039/F19827802265`,
  NMR spin-echo at 223, 248, 273, 298 and 333 K.

I confirmed from the RSC listing that this paper exists and includes 298 K, but
the full text was not accessible, so **I did not read its 0.1 MPa value.**

**Range adopted: 4.21 – 4.44 × 10^-9 m^2 s^-1**, i.e. midpoint 4.33 × 10^-9
with ±2.7 %. The two literature values differ by 5.5 %, which is larger than
the simulation uncertainty on this target, so the spread is reported rather
than one of the two being picked.

## 4. Olive oil — 8.2 × 10^-12 m^2 s^-1 (and what that actually means)

Olive oil is **not a pure liquid.** It is ~98–99 % triacylglycerols (TAGs) —
predominantly triolein (OOO), with POO, POL, OOL and others — plus ~1–2 %
minor polar components. There is no single molecular species whose
self-diffusion one can quote. What NMR measures, and what I am matching, is the
**average translational self-diffusion of the triacylglycerol molecules**,
averaged over the TAG proton resonances. The DPD solvent here is a single
structureless bead, so matching that average TAG mobility is the only sensible
reading of "olive oil".

**Value taken:** D = (8.2 ± 0.3) × 10^-12 m^2 s^-1 at 298 K.

**Source:** D. Ancora, J. Milavec, A. Gradišek, M. Cifelli, A. Sepe, T. Apih,
B. Zalar, V. Domenici, *"Sensitivity of Proton NMR Relaxation and Proton NMR
Diffusion Measurements to Olive Oil Adulterations with Vegetable Oils"*,
**J. Agric. Food Chem. 69** (2021) 12081–12088, DOI
`10.1021/acs.jafc.1c00914` (PMC8532151). ^1H NMR DOSY, pulsed-gradient
stimulated echo at 500 MHz, δ = 10 ms, Δ = 30 ms, gradients 1–74 G/cm; the
quoted D is the average over the cross-peaks of the 2-D DOSY plot, relative
error < 5 %.

**Verification status: VERIFIED.** I read the full text. It reports:

| sample set | D (10^-12 m^2 s^-1) | T |
|---|---|---|
| reference EVOO "ap_18" | 8.2 ± 0.3 | room temperature (not numerically stated in text) |
| Tuscan EVOOs, group mean | ~8.1 ± 0.7 | 298 K (Figure 4) |
| Apulian EVOOs, group mean | 8.2 ± 1.0 | 298 K (Figure 4) |
| individual EVOOs (59 samples) | ~5 to ~12 | 298 K (Figure 4) |

**Sources disagree, badly.** A low-field unilateral-NMR adulteration study
(Sensors **14** (2014) 2028, DOI `10.3390/s140202028`) reports values around
6.5 × 10^-11 m^2 s^-1 for olive-oil / sunflower-oil mixtures — about **eight
times larger**. I could not open that paper (HTTP 403) and could not establish
its measurement temperature or whether the quoted figure is for neat olive oil.
A third snippet from a high-resolution-NMR TAG paper mentions 4.5 × 10^-10
m^2 s^-1, but the text was garbled and the species/temperature could not be
identified, so I discarded it.

**Range adopted: 5 × 10^-12 to 12 × 10^-12 m^2 s^-1** (the real sample-to-
sample spread of EVOOs in the one study I could read in full), with
8.2 × 10^-12 as the central value. The 6.5 × 10^-11 outlier from the
unilateral-NMR method is reported in the main text as an unresolved
method-dependent discrepancy; it is **not** folded into the error bar, because
I could not verify its conditions. If that value were right, the matched kT
would be ~8× higher.

---

## What I could NOT source

* A primary, directly-read table entry for water, ethanol or n-hexane at
  298.15 K. All three come from compilations or secondary citations; the
  primary papers were paywalled or returned 403. The values are stated with
  that caveat throughout and no remembered number is presented as verified.
* A PFG-NMR self-diffusion coefficient for pure **triolein** at 25 °C, which
  would have been the cleanest single-component stand-in for olive oil. The
  measurement exists (Callaghan & Jolley, PGSE NMR on OOO, SSS and LLL at
  several temperatures, cited as ref. 35 of *Cryst. Growth Des.* **17** (2017),
  DOI `10.1021/acs.cgd.6b01621`) but I could not retrieve its numbers.
* An experimental uncertainty quoted *at source* for ethanol; the ±5 % used is
  my own assumption and is labelled as such.
