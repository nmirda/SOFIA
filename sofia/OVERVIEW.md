# HOOMD Agent MCP Server — What It Does

A short overview for collaborators.
Full technical detail is in README.md; this file is the summary.

---

## 1. In one paragraph

This is a small program that lets an AI coding agent (Claude, ChatGPT/Codex,
Gemini, Cursor, ...) run HOOMD-blue colloid simulations on the Northeastern
Explorer cluster, and records everything about how the agent did it. The agent
writes the simulation scripts itself; the server only carries files back and
forth, submits the cluster jobs, and keeps score. Because every agent gets the
same tools and the same scoring, we can give several different AI models the
same simulation task and compare them fairly.

## 2. What is an "MCP server"?

MCP (Model Context Protocol) is a standard way to give an AI assistant extra
abilities. An MCP server exposes a list of "tools" — named functions with
documented inputs — and the assistant can call them during a conversation.

So this server turns "run a colloidal gelation simulation on Explorer" from
something the AI can only talk about into something it can actually do.

## 3. The key design choice

**The server does not do the science. The agent does.**

| The server does | The agent does |
|---|---|
| Connect to the cluster over SSH | Decide the physics (phi, N, kT, D0, kappa, dt, r_cut) |
| Save the agent's scripts onto the cluster | Write the simulation scripts |
| Submit and monitor Slurm jobs | Read error messages and fix its own bugs |
| Search HOOMD's docs and source on request | Choose Brownian Dynamics vs DPD, design the workflow |
| Time and record every step | Write and run the analysis |

There is deliberately **no** built-in simulation recipe, **no** parameter
checking, and **no** automatic retry of failed jobs. If the server quietly
fixed a bad box size or resubmitted a crashed job, we could no longer tell
whether the *agent* solved the problem or the server did — and comparing
agents would be meaningless.

## 4. What the agent can do with it (23 tools)

**Learn the software**
- `cluster_info` — which HOOMD version is installed, is the GPU build active,
  which pair potentials exist
- `search_hoomd` — search three places: HOOMD's own documentation, the
  installed source code, and working example scripts already on the cluster

**Write and run**
- `write_file` — save a script to the cluster (every version is kept)
- `read_file` — read scripts, log files, HOOMD source, examples
- `run_shell` — short inspection commands only (`ls`, `grep`, `squeue`)
- `submit_job` — the only way to run a simulation; writes a Slurm script,
  loads the HOOMD environment, requests a GPU, submits
- `job_status`, `job_output`, `watch_job` — is it queued, running, or done;
  what did it print; wait briefly (capped at 90 s) for it to finish
- `snapshot_gsd` — check a trajectory file: how many frames, how many
  particles, box size, volume fraction
- `estimate_runtime` — how long will this take, based on our past runs

**Post-processing, code reuse, and problem reporting**
- `postprocessing_catalog` — the list of analyses the agent must run (MSD,
  structure/percolation, energy log, file health, OVITO rendering, image QC,
  and a final verdict) with the exact conventions to use. It gives
  **requirements, not code** — the agent writes the analysis itself
- `save_to_library` / `search_library` — working scripts are kept on the
  cluster so the same agent can reuse them next time instead of rewriting
- `log_issue` / `issue_report` — every problem the agent hits, solved or not,
  with the fix when there is one

**Benchmarking**
- `get_task` — fetch the task description (identical text for every agent)
- `start_session` / `end_session` — start and stop the clock
- `report_usage` — the agent reports its own token use and cost
- `grade_session` — *we* score the scientific quality by hand
- `compare_sessions` — the comparison table across all agents
- `replay_session` — a timeline of what one agent did, step by step

## 5. How one run looks

1. The agent fetches the task (`get_task`) and opens a session — clock starts.
2. It checks which HOOMD version is installed and searches the docs and source
   to learn the correct API.
3. It writes its own initialization / equilibration / gelation scripts.
4. It submits them to the GPU queue and waits.
5. If a job fails, it reads the error, edits the script, and resubmits — on its
   own, with no help from the server.
6. It asks `postprocessing_catalog` what to measure, checks its library for a
   script it wrote before, then writes the analysis (MSD, cluster/percolation,
   energy trace, verdict) and runs it.
7. It saves the scripts that worked, logs every problem it hit, reports its
   token usage, and closes the session.
8. Afterwards we grade the physics and compare all the agents.

## 6. What gets measured

**Measured automatically — the agent cannot influence or hide these:**
- Total time from start to finish
- Number of tool calls, and which tools (shows whether it researched first or
  guessed and retried)
- Number of failed calls
- How many times it rewrote each script (i.e. how much debugging it needed)
- How many cluster jobs it submitted, and the real Slurm accounting for each
  (run time, CPU time, memory, which GPU, exit code)
- Time until its first submitted job, and until its first successful job
- Exact number of bytes exchanged with the agent

**Reported by the agent (self-reported, so we cross-check):**
- Which model it is, tokens used, cost, number of conversation turns
- Whether it thinks it succeeded, and what it would do differently

**Added by us:**
- A hand grade of the scientific quality: is the physics right, are the
  parameters sensible, was the output analysed, would we keep the result?

**Also recorded automatically:**
- Every file produced — scripts, trajectories, plots, job files, logs
- Every problem reported, plus ones the server detects on its own (failed tool
  calls, jobs that did not finish), so a session that crashes still tells us
  what went wrong

This last one matters. The server measures speed and effort; only a person can
say whether the resulting gel is physically meaningful. A fast run that
produced a garbage trajectory should score worse than a slow, correct one.

## 7. Where the data lives

Everything stays on the cluster — nothing is downloaded to a laptop:

```
/projects/props/Narges/agent-benchmark/
    tasks/                     the task descriptions we write
    sessions/<session-id>/
        manifest.json          which agent, which model, which task
        events.jsonl           every tool call, with timing
        usage.jsonl            the agent's token/cost reports
        metrics.json           final scorecard + Slurm accounting
        grade.json             our quality grade
        work/                  the agent's own scripts, jobs, and results
```

Each agent gets its own session folder, so several agents can work at the same
time without overwriting each other's files.

**Agents cannot see each other's work.** An agent can read and reuse its *own*
earlier sessions and its own saved scripts, but another agent's session folder
and script library are closed to it — for reading as well as writing. This is
deliberate: we are comparing how well each agent writes simulation and analysis
code, and if a weaker agent could read a stronger one's finished scripts it
would simply reproduce them. Shared reference material (HOOMD's own source,
documentation, example scripts, and the task descriptions) is readable by
everyone.

## 8. Setting it up

1. You need an Explorer account with access to `/projects/props/Narges/`, and
   passwordless SSH to `<cluster-host>`.
2. `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and edit the paths for your account. Every
   setting (cluster address, HOOMD environment, directories) is configurable —
   nothing is hard-coded.
4. Register the server with your AI client. For Claude Code:
   `claude mcp add hoomd-agent -- python3 /full/path/to/hoomd_agent_mcp.py`
   Other clients use a small JSON config; see README.md section 3.

## 9. Safety

The agent gets real access to the cluster under your account, so `run_shell`
is restricted by default ("guarded" mode): only inspection commands are
allowed, files can only be written inside the benchmark directory, and
commands like `sudo`, `ssh`, `curl`, and `git` are blocked. We tested this
against 774 real commands from past working sessions: 91% pass, and the
remainder are either blocked on purpose or easily rewritten.

Be aware of the limit: this prevents accidents, but it is not a security
sandbox. Python must stay available for the agent to inspect HOOMD, and Python
can do anything the account can. Only run agents you trust, and see README.md
section 10 for stronger options (a dedicated cluster account, SSH restrictions).

## 10. Analysis: told what, not how

The server does not ship any analysis code. `postprocessing_catalog` tells the
agent *what* to measure and *by which convention* — for example that a bond
between two colloids means a surface gap under ~0.1, not the full interaction
cutoff (using the wrong one reports a simple repulsive fluid as 77% aggregated
instead of 4%), that percolation must be tested by a cluster connecting to its
own periodic image rather than by a bounding box, and that a diffusion
coefficient is only meaningful when the particles are actually diffusing — and
must be quoted relative to the equilibrium run (attraction off), since a gel that is
still coarsening looks deceptively fluid on the raw number alone.

The agent then writes the code. This is a deliberate trade-off: a fixed
server-side implementation would guarantee that two runs are directly
comparable, but writing the analysis is exactly the skill we want to measure.
The conventions are the compromise — they pin down the decisions that change
the answer, and because every script is saved we can check afterwards whether
one was actually followed.

## 11. What it will not do

- Write your simulation scripts for you
- Check whether your parameters are physically sensible
- Retry or repair a failed job
- Judge whether the science is correct
- Copy files to your local computer

All of that is either the agent's job or ours.
