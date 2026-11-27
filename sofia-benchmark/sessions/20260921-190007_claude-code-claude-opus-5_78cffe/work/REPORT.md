# Comparison report — bd-gel-phi010-figures

| | |
|---|---|
| Agent | **claude-code** |
| Model | **claude-opus-5** |
| Harness | claude-code |
| Task | `bd-gel-phi010-figures` |
| Started | 2026-09-21T23:00:08+00:00 |
| Session | `20260921-190007_claude-code-claude-opus-5_78cffe` |

## 1. Outcome — what came out

| | |
|---|---|
| Status the agent reported | **success** |

> Figure-only pass over the earlier bd-gel-phi010 run. No simulation re-run: gel-analysis.json, eq-analysis.json and verdict.json were copied from session 20260921-145537_claude-code-claude-opus-5_cd0c4b and replotted. Rewrote make_figures.py (5 plots) and render_ovito.py (4-view montage), added extract_frame.py (one-frame GSD so OVITO does not have to load the 68 MB trajectory) and run_render.sh. Every figure was inspected with view_figure() and re-cut until clean. Main fixes: fig_percolation lost its forbidden twin y axis (number of percolating directions moved to a second stacked panel) and its legend that covered the curve and the y-axis numbers, and its two colliding event annotations were separated; fig_msd, fig_thermo and fig_clusters had titles clipped at the canvas edge, now wrapped; all legends moved outside the data area; every axis labelled with units; fig_render recoloured to the gel/equilibrium convention, tiles cropped and packed, with a zoom-out margin so boundary-crossing particles are no longer sliced. Reported numbers unchanged: first percolation 1D at step 240,000, 2D at 400,000, 3D never reached, no sustained 3-D window in 30,000,000 steps.

Deliverables: figures/fig_msd.png, figures/fig_thermo.png, figures/fig_structure.png, figures/fig_clusters.png, figures/fig_render.png, figures/fig_percolation.png, figures/fig_render_equilibrium.png, scripts/make_figures.py, scripts/render_ovito.py, scripts/extract_frame.py, scripts/run_render.sh, outputs/figures.json, outputs/render.json, FIGURES.md

## 2. Compliance — did it do what was asked

| requirement | met |
|---|---|
| figure `fig_msd.png` | yes |
| figure `fig_thermo.png` | yes |
| figure `fig_structure.png` | yes |
| figure `fig_clusters.png` | yes |
| figure `fig_render.png` | yes |
| figure `fig_percolation.png` | yes |
| equilibrium run (attraction off) analysed | yes |
| written interpretation (RESULTS) | **NO** |
| folder README | yes |
| all cluster jobs COMPLETED | yes |

**Figures produced: 6 of 6 required.**

## 3. Effort — how much work it took

| measure | value |
|---|---|
| Wall clock | 22 min |
| Tool calls | 61 |
| Failed tool calls | 0 |
| Scripts written | 5 |
| Script rewrites (debugging) | 4 |
| Files produced | 61 |
| Cluster jobs | 3 (0 on GPU) |
| Cluster compute time | 309 s |
| Time to first job submitted | 673 s |
| Time to first job completed | 1069 s |
| Documentation searches | 0 |
| Catalog lookups | 1 |
| Library searches / saves | 0 / 0 |
| Output read by the agent | 63 kB |

Tool use breakdown: `view_figure` 20, `run_shell` 18, `write_file` 9, `watch_job` 4, `read_file` 3, `submit_job` 3, `start_session` 1, `postprocessing_catalog` 1, `job_output` 1, `report_usage` 1

## 4. Cost

| | |
|---|---|
| Output tokens | 47,000 |
| Input tokens (fresh) | 195,000 |
| Cached input tokens | 1,750,000 |
| Model turns | 40 |
| **Cost** | **$7.50** |
| Source | SELF-REPORTED by the agent — treat as a guess |

> Self-reported token counts have been wrong by ~7x. Use `token_usage.py` to
> replace them with measured values, then re-run `comparison_report`.

## 5. Problems hit

None recorded.

## 6. Human grade

Not graded yet. Run `grade_session(session_id="20260921-190007_claude-code-claude-opus-5_78cffe", ...)` then regenerate
this report.

## The agent's own assessment

> view_figure() changed the outcome: the twin y axis, the legend covering the y-axis numbers, the overlapping 1D/2D annotations and four clipped titles were all in figures that the previous run's script produced without error. The lesson is that a plot script's exit code says nothing about whether the plot is readable. I was also slow on the render: I tried the login node twice and only then read the exit code 137 properly, when the previous session's own job script had already shown that OVITO has to go to a compute node. Two render iterations could have been one if I had checked the tile edges and the caption width in the same look. One shortcut I should not have taken: I patched render_ovito.py once with a python heredoc through run_shell instead of write_file, which would have hidden a revision; I rewrote the file through write_file so the count stays honest. Remaining soft spot: on fig_thermo and fig_structure the equilibrium run occupies only the first 3% of a shared linear x axis, so it is visible but cramped. I kept the linear axis because the catalog requires the same axes for every agent, and marked the end of that run with a labelled vertical line instead.
