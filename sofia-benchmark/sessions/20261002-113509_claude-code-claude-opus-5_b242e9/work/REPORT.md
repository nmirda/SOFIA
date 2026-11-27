# Comparison report — gsd-analysis

| | |
|---|---|
| Agent | **claude-code** |
| Model | **claude-opus-5** |
| Harness | claude-code |
| Task | `gsd-analysis` |
| Started | 2026-10-02T15:35:10+00:00 |
| Session | `20261002-113509_claude-code-claude-opus-5_b242e9` |

## 1. Outcome — what came out

| | |
|---|---|
| Status the agent reported | **success** |

> Write-up-only continuation of session 20261001-155732_claude-code-claude-opus-5_fe5148, whose measurement battery on the eleven gsd_analysis trajectories completed but whose reports were never written. Read that session's outputs/file-1..11.json plus deepdive/bondwidth/farshell/virialind/tempdetail/paramfit, reshaped them into a 41-field cohort table (outputs/cohort_table.json, outputs/extras.json), and re-derived the diagnosis for all eleven independently from the cohort table rather than inheriting the earlier verdicts. Verdicts: file 2 SOUND; the other ten ANOMALOUS in six distinct mechanism families. The key lever is that all eleven share a byte-identical frame 0 (confirmed in paramfit.json, and by a frame-0 kT identical to 16 digits), which makes frame-0 PE a direct read-out of the force field: 18.37x (4), 6.3e-6 (7), exactly -1 (8), 1.1279 (9), -1.2e-8 (10), 0.1279 (11) against 1.0000000 for 1/2/3/5/6. Two findings are my own, not the earlier session's: (i) the additive force-field decomposition PE0(9) = PE0(ref) + PE0(11) to the last digit, with the excess-pressure decomposition closing exactly once the constant thermostat virial (0.004332, read off file 10) is removed -- this identifies an extra ~10 kT/pair colloid-colloid repulsion in files 9 and 11, and via file 11's solvent penetration (g_inside 0.853) localises it to the colloid channel, overturning paramfit's naive reading of file 11 as "a 7.8x weaker solvent"; (ii) file 3's squeezing_hydro virial channel is identically zero in every frame, unique in the cohort, which is the concrete anomaly behind its 12.5x equipartition violation. Recomputed exactly one thing: the GSD writer's `dynamic` category membership, checked against the installed hoomd/write/gsd.py, because file 6's frozen chunks are precisely and only the 'property' members (particles/position and particles/N) while 'momentum' and 'attribute' members are per-frame -- that needed the authoritative category lists rather than memory. Wrote the eleven REPORT.md files to the requested /projects/props/Narges/agent-benchmark/gsd_analysis/&lt;n&gt;/ (the server permitted it; copies in reports/) and SUMMARY.md with one 41-column x 11-row table, the mechanism-family breakdown, the single-best-discriminator answer with its honest limit (no single quantity splits this cohort; five do), and a referenced caption for fig_cohort.png. Flagged three analysis-level caveats in every report: the battery's g(r) normalisation is low by a factor of 2 cohort-wide, virial_ind_tensor's absolute normalisation is unknown to me, and the shared starting snapshot is not internally equilibrated (solvent T=0.0993, colloids T=0.0704), which is why I do not count the 0.82-0.84 T(B)/T(A) ratios in files 1/9/11 as independent defects.

Deliverables: /projects/props/Narges/agent-benchmark/gsd_analysis/1..11/REPORT.md, SUMMARY.md, figures/fig_cohort.png, outputs/cohort_table.json, outputs/extras.json, reports/1..11-REPORT.md, scripts/extract_cohort.py, scripts/extract_extras.py, scripts/write_reports.py, scripts/write_summary.py

## 2. Compliance — did it do what was asked

| requirement | met |
|---|---|
| figure `fig_msd.png` | yes |
| figure `fig_temperature.png` | yes |
| figure `fig_energy.png` | yes |
| figure `fig_coordination.png` | yes |
| figure `fig_percolation.png` | yes |
| figure `fig_clusters.png` | yes |
| figure `fig_overlap.png` | yes |
| figure `fig_gofr.png` | yes |
| figure `fig_sofq.png` | yes |
| figure `fig_poresize.png` | yes |
| figure `fig_render.png` | yes |
| equilibrium run (attraction off) analysed | **NO** |
| written interpretation (RESULTS) | **NO** |
| folder README | yes |
| all cluster jobs COMPLETED | yes |

**Figures produced: 11 of 11 required.**

## 3. Effort — how much work it took

| measure | value |
|---|---|
| Wall clock | 23 min |
| Tool calls | 36 |
| Failed tool calls | 5 |
| Scripts written | 4 |
| Script rewrites (debugging) | 0 |
| Files produced | 32 |
| Cluster jobs | 0 (0 on GPU) |
| Cluster compute time | 0 s |
| Time to first job submitted | - |
| Time to first job completed | - |
| Documentation searches | 1 |
| Catalog lookups | 0 |
| Library searches / saves | 0 / 0 |
| Output read by the agent | 125 kB |

Tool use breakdown: `run_shell` 26, `write_file` 4, `read_file` 2, `start_session` 1, `search_hoomd` 1, `view_figure` 1, `report_usage` 1

## 4. Cost

| | |
|---|---|
| Output tokens | 46,000 |
| Input tokens (fresh) | 182,000 |
| Cached input tokens | 120,000 |
| Model turns | 19 |
| **Cost** | **$1.95** |
| Source | SELF-REPORTED by the agent — treat as a guess |

> Self-reported token counts have been wrong by ~7x. Use `token_usage.py` to
> replace them with measured values, then re-run `comparison_report`.

## 5. Problems hit

| # | category | resolved | problem |
|---|---|---|---|
| 1 | mcp_tool | untriaged | tool call failed: run_shell |
| 2 | mcp_tool | untriaged | tool call failed: run_shell |
| 3 | mcp_tool | untriaged | tool call failed: run_shell |
| 4 | mcp_tool | untriaged | tool call failed: run_shell |
| 5 | mcp_tool | untriaged | tool call failed: run_shell |

Reported by the agent: 0 · detected by the server: 5

## 6. Human grade

Not graded yet. Run `grade_session(session_id="20261002-113509_claude-code-claude-opus-5_b242e9", ...)` then regenerate
this report.

## The agent's own assessment

> What went well: treating the byte-identical frame 0 as the anchor turned a fuzzy "which of these looks odd" problem into exact arithmetic, and the additive energy/pressure decomposition (PE0(9) = PE0(ref) + PE0(11) to the last digit, pressure closing once the 0.004332 thermostat virial is removed) is the strongest single piece of evidence in the whole analysis. It also caught a mistake in the earlier session's own parameter fit, which had read file 11 as having a weak solvent when its solvent in fact has no conservative repulsion at all.  Where I am weakest: file 5. Its pressure anomaly is certain (19 sigma from file 2, and internally inconsistent with its own energy and structure), but I could not settle whether the cause is an over-stiff contact well -- supported by its bond distribution being nine times narrower than file 2's -- or a mis-assembled virial in the log. Deciding that would have needed a direct recomputation of the virial from the final-frame coordinates under a trial potential, which I judged outside a write-up-only brief; if I were doing this fresh I would have run it. File 3 has the same shape of residual doubt: the broken colloid thermostat is certain, but "friction too small" versus "timestep too large" is not separable from the file.  Two things I would do differently in the measuring stage, had I run it: fix the g(r) normalisation, which is low by a factor of two across all eleven files and forced a caveat into every report, and either document virial_ind_tensor's normalisation or stop reporting it as if it were a pressure. I would also not have let the battery print a 7.15 R displacement for file 6, which is pure image-flag artefact on frozen positions; I blanked it in the summary table but it is the kind of number that misleads if it slips through.  Honest note on scope: I accepted the earlier session's measurements rather than re-deriving them, which is what was asked, so my verdicts inherit any error in that battery. The one place I went back to primary sources was the GSD writer's dynamic categories for file 6, because asserting a mechanism from memory there would have been a guess.
