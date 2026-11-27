# bd-gel-demo — 14 September 2026

| | |
|---|---|
| Task | `bd-gel-demo` |
| Agent | claude-code |
| Model | claude-opus-5 |
| Date | 2026-09-14 15:20 |
| Time taken | 0h 50m |
| Result | **success** (run completed; see the verdict below) |

## What was asked

  Make a gel out of 500 sticky colloid particles using Brownian dynamics,
  on the GPU.

    - 500 particles, radius 1, filling 10% of the box
    - temperature kT = 0.1, stickiness D0 = 20 kT, kappa = 30
    - first settle the particles with the stickiness OFF, then turn it ON
      and run at least 500,000 steps

  Deliver the scripts, the trajectory, a plot of how far the particles move,
  and a short written answer to: did it actually gel?

  The agent had to work out how to drive the simulation software on its own.

## What the agent did

First it checked how the simulation software on this cluster actually works,
instead of assuming. That caught two things that would have quietly ruined the
results: a setting called `alpha` means two completely different things in two
different places, and the software only saves the information needed to track
particle motion if you explicitly ask it to.

Then it checked the numbers before spending any GPU time — is the box big
enough, is the sticky force weaker than the force that stops particles passing
through each other, is the time step small enough. All fine.

It ran the simulation in two stages: settle the particles with no stickiness,
then turn the stickiness on. That took 41 seconds. It then wrote its own
analysis code and measured five things: was the file written properly, did the
temperature hold steady, how far do particles move, what does the structure
look like, and an overall verdict. It measured all of these on the settling
stage too, as a baseline.

**The run was too short.** After 500,000 steps the particles had clumped a lot
but the clumps had not joined into one connected network, and the energy was
still dropping fast. So it ran again, ten times longer — six minutes — and got
a real answer.

**The answer: yes, it formed a gel, but a young one.** 93% of the particles
ended up in one connected network that wraps around the box, and their movement
slowed down 12-fold compared to the equilibrium run. Under the strict scoring rule it
is labelled "percolating but fluid", because the particles have not stopped
moving completely. The full argument is in `RESULTS.md`.

## Cluster jobs

```
  10347711  COMPLETED   50s  on d1022   (settle + gel, 500k steps)
  10347825  COMPLETED   16s  on c0625   (analysis)
  10347849  COMPLETED  340s  on d1022   (gel, 5 million steps + analysis)
  10352181  COMPLETED   11s  on c0669   (pictures)
```

## What is in this folder

| folder | contents |
|---|---|
| `scripts/` | every script the agent wrote |
| `outputs/` | trajectories (`.gsd`) and analysis results (`.json`) |
| `figures/` | the plots and renders (`fig_*.png`) |
| `logs/` | Slurm output and the generated job files |
| `.history/` | earlier versions of every script, one per rewrite |

**Start here:** `RESULTS.md` for the full write-up, then `figures/fig_render.png`
to see the gel and `figures/fig_msd.png` for the motion.

The four trajectories, in order: `init.gsd` is just the starting positions,
`Equilibrium.gsd` is the settling stage (the equilibrium run), `Gel.gsd` is the
too-short gel run, and `Gel_5M.gsd` is the real result.

The full record of the run — every tool call with timings, the problems hit,
and the final scorecard — is one level up in `events.jsonl`, `issues.jsonl`
and `metrics.json`.
