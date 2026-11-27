# Comparison report — bd-gel-phi010-figures

| | |
|---|---|
| Agent | **claude-code** |
| Model | **claude-sonnet-5** |
| Harness | - |
| Task | `bd-gel-phi010-figures` |
| Started | 2026-09-21T23:00:23+00:00 |
| Session | `20260921-190022_claude-code-claude-sonnet-5_e9461e` |

## 1. Outcome — what came out

| | |
|---|---|
| Status the agent reported | **success** |

> Figure-quality pass on task bd-gel-phi010 (no re-simulation). Copied outputs/*.json and the two GSD trajectories plus scripts/ from prior session 20260921-145532_claude-code-claude-sonnet-5_fe9d1d into this session's workdir, re-read postprocessing_catalog(name="figures"), and regenerated all six required figures (fig_msd, fig_thermo, fig_structure, fig_clusters, fig_render, fig_percolation) from the existing analysis JSON with no new physics computed. Used the new view_figure() tool on every figure, found and fixed four real presentation bugs: (1) fig_msd's verdict title ran off the right edge of the canvas -- fixed with textwrap into two centered lines; (2) fig_thermo's kT-panel legend sat directly on top of the densely fluctuating data with no clean spot to place it inside the axes -- moved it outside the axes via bbox_to_anchor and switched the whole figure to constrained_layout (a first attempt with tight_layout(rect=...) shrank the axes and caused the axes title to visually collide with the y-axis label, caught by re-viewing and fixed by switching the title to fig.suptitle); (3) none of the axes had units -- added "(BD time/length/energy units)", "(integration steps)", "(of N)", "(neighbors/particle)" throughout; (4) fig_render had four unlabelled OVITO viewport renders with no indication of which view was which or what frame/timestep was shown -- added a text header per panel (front/right/top/perspective) and a caption stating particle count, frame index, and timestep. fig_structure and fig_percolation needed no changes after visual inspection. No plot uses two y-axes; gel=blue solid, equilibrium=orange dashed consistently. Rendering was moved off the login node to a short CPU Slurm job after a login-node OOM kill.

Deliverables: figures/fig_msd.png, figures/fig_thermo.png, figures/fig_structure.png, figures/fig_clusters.png, figures/fig_render.png, figures/fig_percolation.png, scripts/make_figures.py, scripts/make_fig_percolation.py, scripts/render_ovito.py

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
| Wall clock | 13 min |
| Tool calls | 49 |
| Failed tool calls | 4 |
| Scripts written | 3 |
| Script rewrites (debugging) | 1 |
| Files produced | 43 |
| Cluster jobs | 2 (0 on GPU) |
| Cluster compute time | 61 s |
| Time to first job submitted | 297 s |
| Time to first job completed | 392 s |
| Documentation searches | 0 |
| Catalog lookups | 1 |
| Library searches / saves | 0 / 0 |
| Output read by the agent | 45 kB |

Tool use breakdown: `view_figure` 21, `run_shell` 9, `read_file` 7, `write_file` 4, `submit_job` 2, `job_status` 2, `start_session` 1, `postprocessing_catalog` 1, `watch_job` 1, `report_usage` 1

## 4. Cost

| | |
|---|---|
| Output tokens | 9,000 |
| Input tokens (fresh) | 85,000 |
| Cached input tokens | 0 |
| Model turns | 12 |
| **Cost** | **$0.00** |
| Source | SELF-REPORTED by the agent — treat as a guess |

> Self-reported token counts have been wrong by ~7x. Use `token_usage.py` to
> replace them with measured values, then re-run `comparison_report`.

## 5. Problems hit

| # | category | resolved | problem |
|---|---|---|---|
| 1 | mcp_tool | untriaged | tool call failed: run_shell |
| 2 | mcp_tool | untriaged | tool call failed: run_shell |
| 3 | mcp_tool | untriaged | tool call failed: view_figure |
| 4 | mcp_tool | untriaged | tool call failed: run_shell |

Reported by the agent: 0 · detected by the server: 4

## 6. Human grade

Not graded yet. Run `grade_session(session_id="20260921-190022_claude-code-claude-sonnet-5_e9461e", ...)` then regenerate
this report.

## The agent's own assessment

> The tight_layout(rect=...) attempt on fig_thermo was a wasted iteration -- I should have gone straight to constrained_layout + fig.suptitle for a multi-panel figure with an outside-axes legend, since tight_layout does not reliably reserve space for both an external legend and an axes title at once. Everything else (title wrapping, unit labeling, render panel labeling) worked on the first pass because I checked the source data/units convention before writing the labels rather than guessing.
