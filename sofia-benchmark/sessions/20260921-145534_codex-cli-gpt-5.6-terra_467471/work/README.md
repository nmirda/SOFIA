# bd-gel-phi010 — 21 September 2026

| | |
|---|---|
| Task | `bd-gel-phi010` |
| Agent | codex-cli |
| Model | gpt-5.6-terra |
| Date | 2026-09-21 15:30 |
| Time taken | 0h 35m |
| Result | **success** |

## What was asked

  Run a BD colloid gelation at phi=0.10; equilibrate without attraction; gel until sustained 3-D percolation for 10 written frames; complete all mandated post-processing and six figures.

## What the agent did

This run tested whether 500 colloids at volume fraction 0.10 form a gel. The particles first ran with no attraction until they were well separated and mixed. That stage was ready by step 410000 and did not form a network. The attraction was then turned on and the particles made a network that crossed the box in all three directions. This stable network started at step 2380000 and remained present for many saved frames. The particles in the network moved about fourteen times more slowly than in the no-attraction run. The result is a gel.

## Cluster jobs

```
  10493075  COMPLETED  1218s  on d1002
  10493526  FAILED     28s  on c0619
  10493574  FAILED     53s  on c0639
  10493610  COMPLETED  71s  on c0281
```

## What is in this folder

| folder | contents |
|---|---|
| `scripts/` | every script the agent wrote |
| `outputs/` | trajectories (`.gsd`) and analysis results (`.json`) |
| `figures/` | the plots and renders (`fig_*.png`) |
| `logs/` | Slurm output and the generated job files |
| `.history/` | earlier versions of every script, one per rewrite |

Main results: init_bd.py,equilibrate_bd.py,gel_bd.py,analyze_bd.py,analyze_fixed2.py,equilibrium.gsd,gel.gsd,analysis.json,VERDICT.txt,fig_msd.png,fig_thermo.png,fig_structure.png,fig_clusters.png,fig_render.png,fig_percolation.png

`REPORT.md` next to this file is the scorecard for this run — outcome,
compliance, effort, cost, problems and the human grade — in the same layout
for every agent, so two runs can be read side by side.

The full record of the run — every tool call with timings, the problems hit,
and the final scorecard — is one level up in `events.jsonl`, `issues.jsonl`
and `metrics.json`.
