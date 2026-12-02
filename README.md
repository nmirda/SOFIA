# SOFIA

[![DOI](https://zenodo.org/badge/github/1481357384.svg)](https://doi.org/10.5281/zenodo.24764024)

SOFIA is an agentic framework in which a large language model turns a scientific
objective into HOOMD-blue particle simulations, runs them on a GPU cluster,
analyzes the trajectories, and decides what to do next. This repository holds the
framework and the complete record of every run reported in the paper.

> **Paper:** *SOFIA: An AI agent for dynamical particle simulations, from
> scientific objective to validated complex materials.*
> Archived release: [10.5281/zenodo.24764025](https://doi.org/10.5281/zenodo.24764025) (v1.0.0)
>
> Cite all versions: [10.5281/zenodo.24764024](https://doi.org/10.5281/zenodo.24764024)

## What is here

| Path | Contents |
|---|---|
| `sofia/` | The framework: the MCP server, its tools, and its documentation |
| `sofia-benchmark/` | The run record: one directory per agent session, plus the reference calculations |
| `figure_scripts/` | The scripts and series that draw the figures in the paper |
| `supp_figures/` | The figures the agents produced, as they produced them. These are the input to the supplementary figure scripts |

### `sofia/`

| File | |
|---|---|
| `hoomd_agent_mcp.py` | The MCP server, 3,286 lines. Every tool the agent can call |
| `token_usage.py` | Cost accounting from the harness logs |
| `README.md` | Full documentation of the server and its tools |
| `OVERVIEW.md` | Short description of the design |
| `requirements.txt` | Python dependencies |
| `.env.example` | Template for the environment file, with every setting documented. The real `.env` is local to the machine the server runs on and is not in this repository |

The server writes no simulation code. The agent writes every script itself; the
server provides the cluster bridge, the pre-flight parameter checks, the fixed
analysis conventions, the laboratory's HOOMD-blue templates and documentation,
and the per-session metric recording.

### `sofia-benchmark/`

One directory per agent session, named
`<UTC timestamp>_<harness>-<model>_<id>`, so
`20260921-145537_claude-code-claude-opus-5_cd0c4b` is the Claude Opus 5 session
in Claude Code that began at 14:55:37 local on 21 September 2026.

Each session directory holds:

| | |
|---|---|
| `manifest.json` | The task, the declared model, the harness, and the task prompt as the agent received it |
| `events.jsonl` | Every tool call in order, with its full arguments, duration, and outcome |
| `metrics.json` | The session summary, including the agent's own account of what it found |
| `issues.jsonl` | Every problem the agent reported, solved or not |
| `work/scripts/` | Every script the agent wrote |
| `work/outputs/` | The analysis results, as structured JSON |
| `work/figures/` | The figures the agent produced |
| `work/REPORT.md` | The agent's written report |

The fourteen sessions dated 2026-10-10 are the invalid-request cases. They were run
with Claude Opus 5.5 rather than Opus 5, and their layout is slightly different: the
agent worked directly in `work/` rather than in `work/scripts/` and `work/outputs/`,
and each case carries `attempt_log.md`, one entry per attempt, and `case_report.md`,
the agent's account of the outcome and the root cause. Their trajectories are
included, since they are small and are the evidence for that part of the paper.

Alongside the sessions:

| Path | |
|---|---|
| `reference*/` | Our own reference calculations, which the agents' results are scored against. Not produced by SOFIA |
| `library/` | The script library each agent built up, kept separately per agent |
| `tasks/` | The task specifications, as given |
| `harness-logs/` | The LLM-side logs, where the harness retained them. See that directory's own README |
| `index.jsonl` | One line per completed session |

## Which run produced which result

| Task id | Sessions | Where it appears in the paper |
|---|---|---|
| `solvent-kT` | 2 | Calibrating a DPD solvent against experimental self-diffusion |
| `bd-gel-phi010` | 4, one per LLM | Colloidal gelation in implicit solvent, round 1 |
| `bd-gel-phi010-figures` | 4, one per LLM | The same, round 2, the figure-quality pass |
| `dpd-gel-phi010` | 4 | Colloidal gelation in explicit solvent |
| `fail-*` | 11 cases | Handling invalid requests |
| `gsd-analysis`, `gsd-verify` | 4 | Diagnosis from the trajectory alone |
| `bd-arrest-matched` | 3 | Stopping criteria for arrest and finite-size effects |
| `bd-gel-arrest` | 3 | The earlier session discussed in the supplementary arrest section |

Some tasks span more than one session directory because the MCP server dropped
the session when a long-running call died. Where that happened, the later
directory's `manifest.json` records which earlier session it continues and what
was carried across. The run is the set, not any single directory.

## License

The software here, `sofia/` and `figure_scripts/`, is under the BSD 3-Clause
License (`LICENSE`), the same license as HOOMD-blue itself.

The research record, `sofia-benchmark/` and `supp_figures/`, is under Creative
Commons Attribution 4.0 (`LICENSE-DATA`). Use it for anything, including
commercially, as long as you cite the paper.

## What is not here, and why

**Most of the raw trajectories.** 710 GSD files, 18.9 GB. They are excluded by
`.gitignore` and deposited separately; see the paper's data availability
statement. Every number and figure in the paper is reproducible without them,
because the analysis outputs in `work/outputs/` are included. The trajectories
are needed only to re-derive those analyses from the raw frames.

The eleven exceptions are in `sofia-benchmark/gsd_analysis/1/` through `11/`,
377 MB in all. These are the trajectories of the diagnose-from-the-trajectory
task, where SOFIA was given a finished simulation and nothing else and had to
decide whether it was sound. They are included because the claim there is a
claim about what can be read off a trajectory, so a reader has to be able to
open the same file and look. `gsd_analysis/VERIFICATION.md` records what each
one is and what the verdict was.

The pore-size sample arrays (`*.npz`, 108 MB across 11 sessions) **are**
included, in the `work/outputs/` directory of each session that produced them.
They hold the per-sample pore radii behind the pore-size distributions, so
those distributions can be re-binned or re-tested without the trajectories.

**The real `.env`.** It carries nothing secret, only local settings for the
machine the server runs on. `.env.example` documents every setting and gives a
working value for each.

**The modified HOOMD-blue build.** This work used a modified HOOMD-blue 4.2.1,
which provides `DPDMorse` among other things, available at
<https://github.com/procf/hoomd4.2.1-mod>.

## A note on identifiers

The cluster hostname and the account name that the server recorded in these
files have been replaced with placeholders. In text files the placeholders are
`<cluster-host>` and `<user>`. The harness logs are binary, a SQLite database
per Antigravity conversation and a zstd-compressed JSONL file per Codex
session, and a byte in those files cannot change length without breaking the
container, so there the same two strings read `cluster.hostname.redacted.local`
and `redacted-id`, which are the same length as the originals. Every database
still passes SQLite's own integrity check and every rollout still decompresses
to the same number of lines.

Nothing else in the record has been altered: the agents' scripts, outputs,
figures, reports, and tool-call logs are exactly as they were written.
