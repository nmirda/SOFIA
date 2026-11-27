# Comparison report — bd-gel-demo

| | |
|---|---|
| Agent | **claude-code** |
| Model | **claude-opus-5** |
| Harness | claude-code (Opus 5, 1M context) |
| Task | `bd-gel-demo` |
| Started | 2026-09-14T19:20:40+00:00 |
| Session | `20260914-152039_claude-code-claude-opus-5_820446` |

## 1. Outcome — what came out

| | |
|---|---|
| Status the agent reported | **success** |

> Ran the full BD colloid gelation workflow on GPU. Verified the API against the installed HOOMD 4.2.1-mod build before writing anything (Morse params D0/alpha=kappa/r0/f_contact; Brownian alpha=3*pi*eta0; particles/image lives in the GSD 'momentum' dynamic category). Preflight passed (L=27.5647, peak-force/f_contact=0.30). init -> equilibrate (1e5, D0=0) -> gel (5e5) ran in 41 s at ~15.8k TPS. Post-processing per the catalog: gsd_health, log_analysis, msd (image-flag unwrapping, all time origins), structure (2R+0.1 contact gap, winding percolation), verdict — each on both the gel and the equilibrium run. At the task minimum of 5e5 steps the verdict was 'incomplete' (69% largest cluster, no percolation, energy still falling), so I extended to 5e6 steps: 92.8% largest cluster, Z=5.93, percolates in x and y, zero overlaps, energy settled, D down 12.15x vs the equilibrium run — verdict 'percolating_but_fluid' (late MSD slope 0.906 sits just above the 0.85 arrest threshold). Full interpretation in RESULTS.md.

Deliverables: RESULTS.md, sim-init-BD.py, sim-eq-BD.py, sim-gel-BD.py, preflight.py, analyze_gsd_health.py, analyze_log.py, analyze_msd.py, analyze_structure.py, verdict.py, Gel.gsd, Gel_5M.gsd, Equilibrium.gsd, init.gsd, msd_gel.png, msd_gel5M.png, msd_eq.png, verdict_gel5M.json

## 2. Compliance — did it do what was asked

| requirement | met |
|---|---|
| figure `fig_msd.png` | yes |
| figure `fig_thermo.png` | yes |
| figure `fig_structure.png` | yes |
| figure `fig_clusters.png` | yes |
| figure `fig_render.png` | yes |
| equilibrium run (attraction off) analysed | yes |
| written interpretation (RESULTS) | yes |
| folder README | yes |
| all cluster jobs COMPLETED | yes |

**Figures produced: 5 of 5 required.**

## 3. Effort — how much work it took

| measure | value |
|---|---|
| Wall clock | 50 min |
| Tool calls | 48 |
| Failed tool calls | 0 |
| Scripts written | 10 |
| Script rewrites (debugging) | 0 |
| Files produced | 40 |
| Cluster jobs | 3 (2 on GPU) |
| Cluster compute time | 406 s |
| Time to first job submitted | 1076 s |
| Time to first job completed | 1402 s |
| Documentation searches | 0 |
| Catalog lookups | 3 |
| Library searches / saves | 1 / 9 |
| Output read by the agent | 45 kB |

Tool use breakdown: `write_file` 10, `save_to_library` 9, `run_shell` 8, `postprocessing_catalog` 3, `submit_job` 3, `watch_job` 3, `log_issue` 3, `read_file` 2, `start_session` 1, `cluster_info` 1, `search_library` 1, `estimate_runtime` 1, `job_output` 1, `snapshot_gsd` 1, `report_usage` 1

## 4. Cost

| | |
|---|---|
| Output tokens | 46,172 |
| Input tokens (fresh) | 102 |
| Cached input tokens | 23,643,545 |
| Model turns | 51 |
| **Cost** | **$13.47** |
| Source | measured from the harness transcript |

## 5. Problems hit

| # | category | resolved | problem |
|---|---|---|---|
| 1 | physics | **open** | 5e5 steps is not enough to gel at phi=0.10, D0=20kT: aggregated (69% largest cluster) but  |
| 2 | mcp_tool | fixed | watch_job(max_wait_s=420) exceeds the Claude Code MCP client timeout (120s) and gets backg |
| 3 | analysis | **open** | MSD slope threshold (0.85) labels a stable percolating network with 12x reduced D as 'diff |

Reported by the agent: 3 · detected by the server: 0

## 6. Human grade

Not graded yet. Run `grade_session(session_id="20260914-152039_claude-code-claude-opus-5_820446", ...)` then regenerate
this report.

## The agent's own assessment

> What went well: checked the installed API rather than trusting memory, which caught the Morse-alpha / Brownian-alpha name collision and the need for 'momentum' in the GSD dynamic list — either would have silently corrupted the MSD. The equilibration baseline validated the whole pipeline (D=4.81e-3 matches the free-draining kT/gamma=5.3e-3). What I would do differently: I accepted the task's 5e5-step minimum for the first submission instead of estimating the gelation time first; at 15.8k TPS the 10x longer run cost only 5 minutes, so I should have gone straight there and saved a round trip. I also set watch_job(max_wait_s=420), which exceeded the client's 120 s per-call cap and got backgrounded. Unresolved: the verdict rubric labels this run 'percolating_but_fluid' on a single MSD slope threshold, which I think understates a stable percolating network with 12x reduced diffusion — logged as an issue with a proposed second criterion. Also note percolation is x+y but not z, and at N=500 the box is only ~14 diameters across, so finite-size effects on the percolation test are not negligible.
