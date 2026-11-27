# bd-gel-phi010 — 17 September 2026

| | |
|---|---|
| Task | `bd-gel-phi010` |
| Agent | claude-code |
| Model | claude-opus-5 |
| Date | 2026-09-17 13:46 |
| Time taken | 0h 38m |
| Result | **success** |

## What was asked

  # Task: colloidal Brownian-dynamics gelation at phi = 0.10
  
  Run a BD colloid gelation on the GPU and determine whether the system gels.
  
  System
  - N = 500 colloids, radius R = 1, volume fraction phi = 0.10
  - kT = 0.1, Morse well depth D0 = 20 kT, kappa = 30
  - r_cut = 1.0 surface-to-surface, dt = 1e-3
  
  Protocol
  - equilibrate first with the attraction OFF (D0 = 0); keep this trajectory,
    it is the negative control for your analysis
  - then gel for at least 5e6 steps
  
  Deliverables
  - the initialisation, equilibration and gelation scripts you wrote
  - the gel trajectory
  - the post-processing that postprocessing_catalog() asks for, on BOTH the gel
    and the equilibration control
  - a mean-squared-displacement plot, and a short written interpretation of
    whether the system actually gelled, with the evidence for your verdict
  
  You must determine the correct API from the installed HOOMD build yourself.

## What the agent did

I was asked to run a simulation of 500 sticky colloidal particles in water and work out whether they set into a gel -- a connected network that spans the whole box, like jelly -- at a particle packing of 10%.

I ran it in two stages on one of the cluster's GPUs. First a control run with the stickiness turned off, so the particles just bounced around freely. Then the real run with the stickiness turned on, for 6 million steps, which took about 9 minutes.

The particles did clump together, and strongly: by the end, 344 of the 500 were stuck in one big lump, and the number of separate clumps had dropped from 464 down to 6. But the big lump never joined up with itself across the edges of the box, so it was not a network spanning the whole box. It was a large blob floating in empty space. I checked this carefully, because "no network" was the key finding and I did not want to trust a single piece of code for it: I tested my method on shapes where I already knew the right answer, and I wrote a second, completely different method. Both agreed, on every frame.

The particles also slowed down about 10 times compared with the control. That sounds like freezing, but it is not: the motion was still ordinary free drifting, just slower, because each particle is now stuck to a big heavy lump and has to move when the lump moves. A big lump drifts more slowly than a single particle. So the slowdown is about size, not about being locked in place.

My answer is that the system did not gel at these settings. It separated into dense clumps instead. This is a real physical result, not a broken simulation -- the temperature held steady at the right value, no frames were lost, and no particles passed through each other. Running it longer would not help and would probably make it worse, because the clumps were still merging into fewer and bigger ones, which moves away from a network rather than towards one. To get a gel I would pack the particles more densely, or make the stickiness reach a little further; making it stickier would not help, as it is already far too sticky to ever come apart.

I wrote a note of the results, made all five required plots including pictures of the final structure from four angles, and saved all my code so the next run can start from it.

## Cluster jobs

```
  10404695  COMPLETED  47s  on d1022
  10404730  COMPLETED  586s  on d1010
  10405168  COMPLETED  78s  on c0690
  10405357  COMPLETED  53s  on c0643
  10405486  COMPLETED  42s  on c0657
```

## What is in this folder

| folder | contents |
|---|---|
| `scripts/` | every script the agent wrote |
| `outputs/` | trajectories (`.gsd`) and analysis results (`.json`) |
| `figures/` | the plots and renders (`fig_*.png`) |
| `logs/` | Slurm output and the generated job files |
| `.history/` | earlier versions of every script, one per rewrite |

Main results: RESULTS.md, scripts/sim-init-BD.py, scripts/sim-eq-BD.py, scripts/sim-gel-BD.py, scripts/preflight.py, scripts/anlib.py, scripts/an_gsd_health.py, scripts/an_log.py, scripts/an_msd.py, scripts/an_structure.py, scripts/an_validate_percolation.py, scripts/an_figures.py, scripts/an_render.py, scripts/an_verdict.py, scripts/run_postprocessing.py, init-BD.gsd, Equilibrium-BD.gsd, Gelation-BD.gsd, figures/fig_msd.png, figures/fig_thermo.png, figures/fig_structure.png, figures/fig_clusters.png, figures/fig_render.png, figures/render_equilibrium_4views.png, outputs/preflight.json, outputs/gsd_health_gel.json, outputs/gsd_health_equilibrium.json, outputs/log_gel.json, outputs/log_equilibrium.json, outputs/msd.json, outputs/structure_gel.json, outputs/structure_equilibrium.json, outputs/structure_validation.json, outputs/ovito_render.json, outputs/figures.json, outputs/verdict.json

`REPORT.md` next to this file is the scorecard for this run — outcome,
compliance, effort, cost, problems and the human grade — in the same layout
for every agent, so two runs can be read side by side.

The full record of the run — every tool call with timings, the problems hit,
and the final scorecard — is one level up in `events.jsonl`, `issues.jsonl`
and `metrics.json`.
