# hoomd-agent-mcp

A **thin** MCP server that gives any LLM agent a way to run HOOMD-blue colloid
simulations on the Northeastern Explorer cluster — and records everything needed
to compare how well different agents/models do the job.

Built to replace `colloid_gel_mcp.py`, which hard-coded the science (fixed
`sim-init/sim-eq/sim-gel` scripts, a hidden parameter "corrector", and an
auto-retry layer). That design measured the server, not the agent.

---

## 1. Design philosophy: the server does not do science

| The server does | The agent does |
|---|---|
| Move bytes to/from the cluster | Write the simulation scripts |
| Serve the task text identically to every agent | Interpret the task |
| Submit Slurm jobs and report their state | Choose the physics (φ, N, kT, D0, κ, dt, r_cut …) |
| Grep the installed HOOMD build on request | Decide BD vs DPD and design the workflow |
| Time, log, and score the attempt | Read errors, diagnose, fix, resubmit |
| Cap output sizes so nothing floods context | Write and run post-processing/analysis |

There is **no** parameter validation, **no** error classification, **no**
auto-retry, and **no** built-in simulation protocol anywhere in this server.

One line worth drawing carefully: **documentation retrieval is in scope,
correctness verification is not.** `search_hoomd` hands every agent the same
library — the docs, the installed source, and working examples — which is fair,
because a human researcher would have exactly that. A tool that *checked* an
agent's script against the docs and told it what was wrong would be different:
the server would be doing the physics, every agent's output would converge on
whatever the checker knows, and the comparison would flatten. So the server
makes the docs easy to reach, tells the agent (in the server instructions and in
the tool docstring) that consulting them is mandatory for an unfamiliar
simulation type, and then **records whether it actually did** — the
`docs_searches` metric. You get to measure whether checking the docs correlates
with getting the physics right, instead of forcing it and learning nothing.
That is deliberate: if the server silently repairs a too-small box or resubmits
a crashed job, you can no longer tell whether the *agent* solved the problem.
Every guardrail you remove from the server becomes a thing you can measure.

The one exception is a *warning* string (never a block) when `run_shell` looks
like it is running a simulation on the login node.

---

## 2. Requirements

* Python 3.10+ locally, with `mcp` installed: `pip install -r requirements.txt`
* **Passwordless SSH to the cluster.** The server enforces `BatchMode=yes`, so
  it will never prompt. Verify first:

  ```bash
  ssh <user>@<cluster-host> hostname   # must print e.g. login-00
  ```

  If that prompts for a password or a Duo code, fix your SSH key/config before
  going further — the server cannot.
* An account with access to `/projects/props/Narges/`.

Connections are multiplexed (`ControlMaster` + `ControlPersist=600`), so the
first tool call pays connection setup and the rest are fast.

---

## 3. Install and register

```bash
pip install -r requirements.txt
cp .env.example .env      # only needed if you are not Narges on Explorer
```

**Claude Code**

```bash
claude mcp add hoomd-agent -- python3 "/absolute/path/to/hoomd_agent_mcp.py"
```

**Claude Desktop / Cursor / any stdio MCP client** — add to the client's JSON
config:

```json
{
  "mcpServers": {
    "hoomd-agent": {
      "command": "python3",
      "args": ["/absolute/path/to/hoomd_agent_mcp.py"],
      "env": {}
    }
  }
}
```

**Non-MCP harnesses** (OpenAI Agents SDK, LangGraph, plain scripts): the tools
are ordinary Python functions. `import hoomd_agent_mcp as h; h.start_session(...)`
works, and telemetry is identical — which is what makes cross-*harness*
comparison possible, not just cross-model.

---

## 4. What each part of the code does

`hoomd_agent_mcp.py` is one file in six numbered sections.

### Section 1 — Configuration
Every path is `os.environ.get(name, default)`. Defaults point at Narges'
Explorer setup; `.env.example` documents each one. Nothing is hard-coded in a
way that blocks another user. Key values:

| Variable | Meaning |
|---|---|
| `HOOMD_MCP_HOST` | SSH target |
| `HOOMD_MCP_BASE` | root for all benchmark data on the cluster |
| `HOOMD_MCP_ENV_SCRIPT` | script that makes `python` import HOOMD (the **hoomd4.2.1-mod** conda env) |
| `HOOMD_MCP_HOOMD_PKG` | installed `hoomd/` package — the API ground truth `search_hoomd` greps |
| `HOOMD_MCP_DOCS` | the build's own sphinx documentation (~100 `.rst`: concepts, how-tos, tutorials, API reference) |
| `HOOMD_MCP_TEMPLATES` | on-cluster repo of working BD/DPD example scripts |
| `HOOMD_MCP_GPU_TYPE` | GPU model to pin (default `v100-sxm2`) |
| `HOOMD_MCP_SHELL_MODE` | `open` / `guarded` (default) / `readonly` — see §10 |
| `HOOMD_MCP_READ_ROOTS` | optional colon-separated read jail for `run_shell` |
| `HOOMD_MCP_MAX_WATCH_S` | hard cap on one `watch_job` call (default 90; raise only if your client allows longer tool calls) |

The `FastMCP(instructions=...)` block is the server-level prompt every client
shows the agent: the expected tool loop, "never run sims through run_shell",
and "this is a modified build — verify the API, don't recall it".

### Section 2 — SSH plumbing
`_ssh` / `_sh` / `_in_env` are the only ways anything reaches the cluster.

* `_sh(script)` runs a bash snippet, `shlex.quote`d as a single argument, so
  agent-supplied filenames and arguments cannot break out of the command.
* `_in_env(script)` additionally sources `/etc/profile.d/modules.sh` and the
  HOOMD env script, so `python` is the conda `hoomd421` interpreter.
* Every call has a timeout and returns `{ok, returncode, stdout, stderr}`
  instead of raising — a hung cluster degrades to an error message, it does not
  wedge the server.
* `_clip` truncates long output **from the front**, keeping the tail, because
  the end of a Slurm log is where the traceback is.

### Section 2b — `run_shell` policy
The allowlist/denylist/path-jail checker behind `HOOMD_MCP_SHELL_MODE`, with a
frank statement of what it does and does not protect against. Full explanation
in §10.

### Section 3 — Session state and automatic telemetry
`STATE` holds the active session: id, work directory, start time, tool-call
counter, job ids, and per-file revision counts.

`@instrumented` wraps every tool. It times the call, catches exceptions so a
crashing tool is still recorded, and appends one JSON line to `events.jsonl` on
the cluster containing: sequence number, timestamp, seconds since session start,
tool name, ok/fail, duration, argument bytes, result bytes, and a truncated copy
of the arguments.

This is the important half of the benchmark: **the agent cannot opt out of it.**
It may forget or misreport its token usage, but it cannot hide a tool call, a
failed job, or how long it took.

### Section 4 — Benchmark tools
`start_session` / `report_usage` / `end_session` / `compare_sessions` /
`get_task` / `grade_session` / `replay_session` / `estimate_runtime`.
See §6 for the data model.

`compare_sessions`, `replay_session`, and `estimate_runtime` ship a small Python
reducer to the cluster and run it there (`_remote_python`), so scanning 50
sessions costs **one** SSH round-trip instead of hundreds.

### Section 5 — Cluster primitives
`cluster_info`, `run_shell`, `write_file`, `read_file`, `search_hoomd`,
`snapshot_gsd`.

`write_file` transfers content base64-encoded, so quotes, backslashes, and
unicode in a generated script survive intact, and it archives the previous
version to `.history/<name>.vN` before overwriting. Those version counts become
the `script_revisions` metric — a direct proxy for debugging iterations.

### Section 6 — Slurm tools
`submit_job`, `job_status`, `job_output`, `watch_job`.

`submit_job` generates an sbatch wrapper (env sourced, GPU pinned, node/GPU/
HOOMD version echoed for the record) and runs the agent's command verbatim
inside it. It returns immediately with a job id — **it never waits**. Blocking
polls inside a tool call were the single largest token sink in the old server
and they hit client timeouts on any real run.

`job_status` checks `squeue` and falls back to `sacct`, so it still answers
after a job completes. (Plain `squeue -j` returns nothing for a finished job,
which is indistinguishable from "no such job" — a real bug in the old server.)

---

## 5. Tool reference

### Benchmark
| Tool | Purpose |
|---|---|
| `start_session(agent_name, model, task_id, task_prompt, harness, notes)` | **Required first call.** Starts the clock, creates the work directory. `task_id` is the join key for comparison — every agent attempting the same task must use the same string. |
| `report_usage(input_tokens, output_tokens, cached_input_tokens, reasoning_tokens, llm_turns, cost_usd, label)` | Self-reported token/cost accounting, summed across calls. The server cannot see your context, so this is the only path for token data. |
| `end_session(status, summary, plain_summary, deliverables, self_assessment)` | Closes the clock, pulls Slurm accounting for every job, writes `metrics.json`, appends to the shared index. Also **files the working directory into `scripts/ outputs/ figures/ logs/` and writes a `README.md`** from `plain_summary` — the run folder has to be readable by a human who did not watch the run. `status` ∈ success / partial / failed / abandoned. |
| `comparison_report(session_id)` | Writes `REPORT.md` into the run folder: outcome, compliance (are all five required figures there? was the equilibrium run analysed? did every job complete?), effort, cost, problems, and the human grade — one fixed layout for every agent, so two reports read side by side. Generated automatically by `end_session`; re-run it after grading. |
| `compare_sessions(task_id, limit)` | The scoreboard. Derives metrics from all session logs. Scoped: an agent sees only its own rows; the full cross-agent table appears when called with no session open. |
| `postprocessing_catalog(name)` | The menu of analyses the agent must run (preflight, gsd_health, log_analysis, msd, structure, verdict; optional ovito_render, snapshot_qc) with the measurement conventions for each. **Requirements, never code.** |
| `save_to_library(path, name, kind, description, status, notes)` | Promote a working script into the shared cluster library with provenance (who, which session, which model, verified or not). |
| `search_library(query, kind, limit)` | Find scripts earlier sessions wrote, to reuse instead of rewriting. |
| `log_issue(summary, category, error_text, resolved, resolution, where)` | Report any problem hit, solved or not. |
| `issue_report(task_id, limit, unresolved_only)` | All issues across all sessions, for the researchers. Same scoping as `compare_sessions`. |
| `get_task(task_id)` | Fetch the task text from `$BASE/tasks/<task_id>.md`, with a sha256. No args = list task ids. Guarantees every agent got byte-identical instructions. |
| `grade_session(session_id, physics_correct, parameters_sensible, postprocessing, result_usable, overall, verdict, grader, notes)` | **Your** manual quality grade, 0–5 per rubric field. Written to `grade.json` and surfaced by `compare_sessions`. |
| `replay_session(session_id, max_events)` | Renders one session as a timeline — what it did, in what order, how long each call took. Use it to see *why* a model was slow. |
| `estimate_runtime(n_particles, steps, workflow, gpu)` | Wall-clock estimate from `sacct` records of past completed jobs, plus a suggested `time_limit`. Empirical linear N·steps scaling, not a performance model. |

### Cluster
| Tool | Purpose |
|---|---|
| `cluster_info()` | HOOMD version, `gpu_enabled`, the list of available pair potentials in **this** build, all relevant paths, Slurm partition limits. |
| `run_shell(command, timeout_s, in_workdir)` | Short login-node commands with the HOOMD env sourced: `ls`, `grep`, `sacct`, `scancel`, `python -c "import hoomd..."`. Max 600 s. **Not for simulations.** |
| `write_file(path, content)` | Write a script into the session work directory. Versioned. |
| `read_file(path, tail_lines, max_bytes)` | Read anything on the cluster — your scripts, Slurm logs, HOOMD sources, templates. Relative → work directory; absolute also allowed. |
| `search_hoomd(query, where, max_results, context)` | Search three corpora on the cluster: `docs` (sphinx `.rst` — concepts, how-tos, tutorials), `package` (installed source + docstrings — authoritative), `templates` (working BD/DPD scripts). `where` ∈ all (default) / docs / package / templates / both. |
| `snapshot_gsd(path, frame)` | Frame count, N, types, box, timestep, position bounds, bond count, and volume fraction of a `.gsd` — without writing a script. Reads one indexed frame, so it is cheap on multi-GB files. |

### Jobs
| Tool | Purpose |
|---|---|
| `submit_job(command, job_name, gpu, gpu_type, cpus, time_limit, partition, extra_sbatch)` | The only correct way to run compute. Returns `job_id`; does not wait. |
| `job_status(job_id)` | squeue → sacct. Works before, during, and after the run. |
| `job_output(job_id, tail_lines, stream)` | Tail of `slurm-<id>.out` / `.err`. No interpretation — diagnosing is the agent's job. |
| `watch_job(job_id, until, max_wait_s, poll_s)` | **Bounded** wait (10 s to `HOOMD_MCP_MAX_WATCH_S`, default **90**) so an agent doesn't spend 30 turns polling a PENDING job. Returns `timed_out: true` rather than blocking. Capped below the MCP clients' own per-call timeout — Claude Code cuts a tool call off at 120 s and backgrounds it, losing the synchronous result; larger requests are clamped and the reply says so. |

---

## 5b. Post-processing, the code library, and the issue log

Three additions that make a session useful *after* it ends.

### The agent is told what to measure, not how

`postprocessing_catalog()` lists the analyses expected of every run and, for
each one, the conventions that decide the answer:

| analysis | what it settles |
|---|---|
| `preflight` | is this parameter set doomed before we spend GPU hours? |
| `equilibration` | has the attraction-off stage actually finished, or was a step count guessed? |
| `gsd_health` | did the run actually write usable frames? |
| `log_analysis` | temperature, energies, pressure over time |
| `msd` | diffusing or arrested, and D when it is meaningful |
| `structure` | clusters, coordination, percolation, overlap |
| `ovito_render`, `snapshot_qc` | look at it, then check the picture |
| `verdict` | one label plus the evidence behind it, and which arrest test it used |

Each entry carries the conventions and the traps, because those decide the
result: equilibration stops when the **overlap count reaches zero and stays
zero**, not at a guessed step count, and is cross-checked against a
coordination number *below* the random-placement expectation `(N/L³)·(4/3)πr_b³`
— while potential energy is identically zero there and carries no convergence
information at all; the bond cutoff is a **contact gap of 2R + 0.1**, not `2R + r_cut`
(the wrong one reports a purely repulsive fluid as ~77% aggregated instead of
~4%); percolation is a **winding test** against a cluster's own periodic image,
not a bounding box; arrest and D come from the same late-time log-log MSD slope
and D is reported **only** when the run is diffusive; equilibration is the
**baseline** and must not percolate; DPD solvent is judged separately
because pure repulsive DPD cannot gel at any parameters.

The catalog contains **no implementations, deliberately**. Writing the analysis
is part of what we are measuring. The trade-off is real and worth stating: a
frozen server-side implementation would guarantee that two runs are directly
comparable, whereas agent-written analysis can differ subtly between runs. The
conventions above are the compromise — they pin down the decisions that change
the answer, and `postprocessing_catalog` states them as requirements so a
reviewer can check whether a script actually followed them.

### Every script is kept and reused — by its own author only

Everything the agent writes lands on the cluster and is versioned. Beyond that,
`save_to_library()` promotes a working script into that agent's own library area
with its provenance — which session, which model, and whether it was verified to
run — and `search_library()` is how *the same agent* finds it in a later session.
Agents are told to search their library before writing anything.

**The library is partitioned per agent, and sessions are private.**

```
library/
├── claude-code-claude-opus-5/   analysis/  simulation/  index.jsonl
└── gpt-5-codex-gpt-5/           analysis/  …
```

Identity is `agent_name + model`, the same string used in the session directory
name, so ownership is decided from the path alone. The resulting access rules:

| target | read | write |
|---|---|---|
| own current session work dir | yes | yes |
| own earlier sessions | yes | no — history is immutable |
| own library | yes | yes |
| **another agent's session or library** | **no** | **no** |
| HOOMD sources, docs, templates, task files | yes | no |

This is enforced on `run_shell`, `read_file`, `snapshot_gsd`, `write_file`,
`save_to_library`, `search_library` and `replay_session` alike. `compare_sessions`
and `issue_report` are scoped the same way: **with a session active they return
only the caller's own rows**, and the full cross-agent view appears only when
they are called with no session open — which is how you, not an agent, will use
them.

The reason is the whole point of the exercise: we are comparing how well each
agent writes simulation and analysis code. If a weaker agent can read a stronger
one's finished scripts, it reproduces that work and the comparison measures
copying rather than capability. Agents accumulate experience across their *own*
sessions, which is the intended kind of learning.

`end_session` also inventories the whole work directory, so trajectories,
plots, job scripts and Slurm logs are all listed as deliverables, not just the
files written through `write_file`.

### Every problem is reported

`log_issue()` records anything that went wrong — a failed job, a wrong API
guess, a missing default, a documentation gap, a dead end — **whether or not
the agent solved it**, with the fix when there is one. `issue_report()`
aggregates them across sessions.

Agents cannot silently skip this. On `end_session` the server adds its own
entries for every failed tool call and every job that did not reach
`COMPLETED`, so even a session that crashed without reporting anything still
contributes. Server-detected entries carry `resolved: null` (nobody has triaged
it), which the report counts separately from `resolved: false` (the agent tried
and failed).

## 6. The benchmark

### Where the data lives (all on the cluster, nothing is downloaded)

```
$HOOMD_MCP_BASE/                       # default /projects/props/Narges/agent-benchmark
├── index.jsonl                        # one line per completed session
├── tasks/
│   └── bd-gel-demo.md                 # task definitions you write; served by get_task
└── sessions/
    └── 20260909-143656_claude-code-claude-opus-5_4ced38/
        ├── manifest.json              # who/what/when: agent, model, task, prompt, harness
        ├── events.jsonl               # every tool call, auto-recorded
        ├── usage.jsonl                # agent-reported tokens/cost
        ├── metrics.json               # final scorecard + Slurm accounting
        ├── grade.json                 # your manual quality grade (grade_session)
        └── work/                      # the agent's own territory
            ├── sim-gel-BD.py          # scripts it wrote
            ├── job-1757442000.sbatch  # generated wrappers
            ├── slurm-10234188.out/.err
            ├── Gel.gsd                # its results
            └── .history/sim-gel-BD.py.v1   # every superseded version
```

Session ids are unique per agent+model+timestamp, so **several agents can work
concurrently without clobbering each other** — impossible in the old flat
`Hoomd_Agent/` directory where everyone wrote `Gel.gsd`.

### Metrics recorded automatically (agent cannot influence these)

| Metric | Meaning |
|---|---|
| `wall_clock_s` | start_session → end_session, the headline "how long to solve it" |
| `tool_calls`, `tool_breakdown` | total and per-tool counts — shows *strategy*, e.g. lots of `search_hoomd` (researches first) vs lots of `submit_job` (guesses and retries) |
| `failed_tool_calls` | calls that returned `ok: false` |
| `files_written`, `script_revisions` | per-file rewrite counts = debugging iterations |
| `jobs_submitted`, `job_ids` | how many cluster attempts it took |
| `job_accounting` | from `sacct`: State, ElapsedRaw, TotalCPU, MaxRSS, ReqTRES, NodeList, ExitCode — the real compute cost, and which GPU it landed on |
| `time_to_first_job_s` | how long before it got *anything* running (research vs. paralysis) |
| `time_to_first_completed_job_s` | time to first job that reached COMPLETED |
| `bytes_returned_to_agent` / `bytes_sent_by_agent` | exact byte counts through the tool boundary — an unfakeable proxy for context consumption, useful as a sanity check on self-reported tokens |
| `docs_searches`, `shell_calls` | research effort — how much the agent consulted the docs/source before writing. Compare against the physics grade to see whether it pays off. |

### Metrics the agent reports (trust but verify)

`model`, `agent_name`, `harness` (at `start_session`); `input_tokens`,
`output_tokens`, `cached_input_tokens`, `reasoning_tokens`, `llm_turns`,
`cost_usd` (via `report_usage`); `status`, `summary`, `self_assessment`
(at `end_session`).

**Use `token_usage.py` instead of trusting `report_usage`.** It reads the real
numbers out of the Claude Code session transcript
(`~/.claude/projects/<project>/<uuid>.jsonl`, field `message.usage`):

```bash
python3 token_usage.py --per-turn                    # cost of every prompt, cumulative
python3 token_usage.py --window <start> <end>        # totals for one benchmark session
python3 token_usage.py --window <start> <end> --emit-usage-line   # paste into usage.jsonl
```

Measured on the first real run, the agent's self-report was **7x low** ($3.60
guessed vs $13.47 measured). Two traps the script handles and hand-rolled
versions miss: one API response appears as up to four transcript records
sharing a `requestId` (summing records double-counts), and almost all input
arrives as `cache_read_input_tokens` rather than `input_tokens` (ignoring it
makes a $13 run look like $0.20). Transcript totals are a lower bound; Claude
Code's own `cost-state` records run ~10-20% higher because a retried request is
billed but only its successful response is written down. The script prints both.

**Run every benchmark task in a FRESH session.** Cache reads dominate the bill
and they scale with everything already in the conversation. The first run cost
$13.47 with ~460k tokens of unrelated prior context re-read on every turn; the
same task from an empty session would cost a fraction of that. Comparing an
agent that started clean against one that did not measures conversation length,
not capability.

Tokens cannot be observed from inside an MCP server — no server can see the
model's context. If your harness exposes real usage (Claude Code's
`/cost`, the API's `usage` block, LiteLLM/OpenRouter logs), prefer those numbers
and have the agent pass them through `report_usage`. Cross-check against
`bytes_returned_to_agent`, which the server measures exactly.

### Scientific quality is *not* scored

Nothing here decides whether the resulting gel is physically correct. That's
your call: read `work/` and grade it yourself. A run with `status: "success"`,
a 4-minute wall clock, and a garbage trajectory should score worse than a slow,
correct one — the server records the facts, you supply the verdict.

`grade_session(...)` records exactly that: `physics_correct`,
`parameters_sensible`, `postprocessing`, `result_usable` (0–5 each), an
`overall` 0–10, and a free-text verdict. It lands in `grade.json` and appears in
every `compare_sessions` row, so speed and quality sit side by side.

### Defining a task

Task files are plain markdown on the cluster, written by you, never by an agent:

```bash
mkdir -p /projects/props/Narges/agent-benchmark/tasks
cat > /projects/props/Narges/agent-benchmark/tasks/bd-gel-phi010.md <<'EOF'
# Task: colloidal BD gelation
N = 500 colloids, R = 1, phi = 0.10, kT = 0.1, D0 = 20 kT, kappa = 30 ...
Deliverables: your scripts, the gel trajectory, an MSD plot + interpretation.
You must determine the correct API from the installed HOOMD build yourself.
EOF
```

The agent then calls `get_task(task_id="bd-gel-phi010")` and starts a session
with that same `task_id`. The sha256 in the reply is your proof that two agents
read the same bytes.

### Running a fair comparison

1. Have every agent call `get_task` and pass the same `task_id` to
   `start_session` — do not paste the task by hand.
2. Do not paste hints about HOOMD's API into the prompt — finding the right API
   in the modified build is part of what you're measuring.
3. Let each agent run to `end_session` (or crash — `compare_sessions` reports
   unfinished sessions as `in_progress_or_crashed`, which is a real result).
4. `compare_sessions(task_id="bd-gel-demo")`, then `replay_session` on the
   interesting ones and `grade_session` to add the physics verdict.

---

## 7. A typical agent run

```python
get_task()                                  # -> ["bd-gel-demo", ...]
get_task(task_id="bd-gel-demo")             # verbatim task text + sha256

start_session(agent_name="claude-code", model="claude-opus-5",
              task_id="bd-gel-demo",
              task_prompt="<the text get_task returned>")

cluster_info()
# -> hoomd 4.2.1, gpu_enabled True, pair_potentials includes DPDMorse,
#    templates at .../scripts/sim-templates/Brownian-sims

search_hoomd(query="Brownian", where="docs")        # the concept
search_hoomd(query="class Brownian", where="package")  # the exact API of THIS build
read_file(path=".../sim-templates/Brownian-sims/fixed-box/3-gelation/sim-gel-BD.py")

write_file(path="sim-init-BD.py", content="...")          # agent-authored
submit_job(command="python sim-init-BD.py --N 500 --phi 0.10", gpu=False,
           time_limit="00:30:00")
job_status(job_id="10234188")        # poll sensibly, not every 5 s
job_output(job_id="10234188")

write_file(path="sim-gel-BD.py", content="...")
estimate_runtime(n_particles=500, steps=500000, workflow="BD")   # pick a time_limit
submit_job(command="python sim-gel-BD.py --N 500 --steps 500000", gpu=True,
           time_limit="2:00:00")
watch_job(job_id="10234301", max_wait_s=120)   # bounded, not an 8-hour block
# ... fails; agent reads the traceback, rewrites (revision 2), resubmits ...
snapshot_gsd(path="Gel.gsd")                   # did it really write frames?

write_file(path="analyze-msd.py", content="...")
submit_job(command="python analyze-msd.py Gel.gsd", gpu=False)

report_usage(input_tokens=310000, output_tokens=24000, llm_turns=41, cost_usd=2.90)
end_session(status="success", summary="...", deliverables="Gel.gsd, msd.png")
```

Afterwards, on your side:

```python
replay_session(session_id="20260909-...")      # what did it actually do, and when
grade_session(session_id="20260909-...", physics_correct=4, parameters_sensible=5,
              postprocessing=3, result_usable=4, overall=8,
              grader="narges", verdict="correct BD gel; MSD plot thin")
compare_sessions(task_id="bd-gel-demo")        # the scoreboard, now with grades
```

---

## 8. Cluster facts worth knowing (verified 2026-09-09)

* HOOMD **4.2.1**, `gpu_enabled=True`, Python 3.10.19, conda env `hoomd421`.
* This build **has** `hoomd.md.pair.DPDMorse` (added by the Rheoinformatics
  group) and does **not** have `DLVOMorseVariant` — that lives in the separate
  crystal-rigidity build. Never assume; call `cluster_info()`.
* The fork ships its **own sphinx documentation** on the cluster at
  `hoomd-4.2.1-procf/sphinx-doc/` (100 `.rst` files: concepts, `howto/` guides,
  tutorials, API reference). `search_hoomd(where="docs")` reads it, so an agent
  on any machine gets the narrative docs without a local mirror.
* **Blind spot, verified 2026-09-09:** grepping those `.rst` files for
  `DPDMorse`, `RHEOINF`, or `procf` returns **nothing** — the fork authors added
  code but never updated the docs. For anything the fork added, the installed
  package (`where="package"`) is the only truth, and `search_hoomd` says so in
  its `note` field when a docs search comes back empty.
* Example scripts on the cluster, both workflows, all three stages:
  `scripts/sim-templates/{Brownian-sims,DPD-sims}/{fixed-box,fixed-number-of-colloids}/{1-initialize,2-equilibrium,3-gelation}`
* `gpu` partition: **8 h max**. `short` partition: 2 days, no GPU.
* GPU models available: `v100-sxm2`, `v100-pcie`, `a100`, `h200`, `t4`.
  Pin one. A t4 can be 7–10× slower than a v100-sxm2 and will silently distort
  both the science and the benchmark.
* Public docs for the *stock* parts of the API:
  <https://hoomd-blue.readthedocs.io/en/v4.2.1/> — use your own web tools; the
  server does not proxy the internet. The installed package always wins on
  conflicts, since it is modified.

---

## 9. Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Every tool returns `ssh failed` | Passwordless SSH isn't set up. Test `ssh <host> hostname` manually. |
| `no active session — call start_session first` | `write_file`/`submit_job`/`report_usage` need a session; `cluster_info`, `search_hoomd`, and absolute-path `read_file` do not. |
| `run_shell` returns rc 137 with no output | The login node killed your process. That's the point — use `submit_job`. |
| `rejected by shell policy` | The command hit the §10 allowlist. Read `reason`; use `write_file`/`submit_job`, or relax `HOOMD_MCP_SHELL_MODE`. |
| `estimate_runtime` says no samples | No completed jobs with `--N`/`--steps` recorded yet. Run a short scaling test. |
| Job goes PENDING for a long time | GPU queue. Check `run_shell("squeue -u $USER")`, or try a different `gpu_type`. |
| `timeout after 60s` | Raise `timeout_s` (max 600) if it's genuinely a slow inspection; otherwise it belongs in a job. |
| Session shows `in_progress_or_crashed` | `end_session` was never called. Metrics are still derived from `events.jsonl`. |
| Multiple sessions from one client run | Each `start_session` replaces the active session in memory; the previous one keeps its files and events but never gets a `metrics.json`. |

## 10. Restricting `run_shell`

`run_shell` is the one tool that can do anything, so it is the one tool with a
policy. Set `HOOMD_MCP_SHELL_MODE`:

| mode | what it allows |
|---|---|
| `open` | Everything. The original behaviour. Only for agents you trust as much as yourself. |
| `guarded` **(default)** | Allowlisted programs only. File-modifying commands and output redirection must stay inside `$HOOMD_MCP_BASE`. Privilege, networking, and destructive commands are blocked. |
| `readonly` | Inspection only. No `mkdir`/`cp`/`mv`/`rm`, no redirection, no `sbatch`. Every file must go through `write_file` and every job through `submit_job`. |

How the check works, in order:

1. **Deny patterns** on the whole command line: pipe-to-shell, fork bombs, raw
   block devices, anything touching `.ssh/`, `chmod 777`, writes into `$HOME`,
   `rm` aimed at `/`.
2. **Segment splitting.** The line is split on `|`, `;`, `&`, and newlines with
   quote awareness, and the contents of `$(...)` and backticks are pulled out and
   checked too — so a blocked program cannot hide inside a substitution.
3. **Per-segment program check.** The leading program of each segment (after
   skipping `VAR=value` prefixes) must be on one of three lists: read/inspect
   (`ls cat grep find awk sed python squeue sacct module nvidia-smi …`), write
   (`mkdir cp mv rm touch tee tar chmod …`, guarded only), or job control
   (`sbatch scancel`, guarded only). Anything else is refused with a message
   telling the agent what *is* allowed. Blocked outright in every non-open mode:
   `sudo ssh scp curl wget git dd systemctl crontab kill srun mpirun bash sh eval exec`.
4. **Write-path jail.** Arguments to write commands, and every `>`/`>>` target,
   must be relative (no `..`) or absolute under `$HOOMD_MCP_BASE` (`/dev/null`
   and `/tmp` excepted). Write commands additionally require `in_workdir=True`
   so relative paths land in the session directory.
5. **Optional read jail.** If `HOOMD_MCP_READ_ROOTS` is set (colon-separated
   prefixes), every absolute path in the command must sit under one of them.
   Off by default, because the reference HOOMD builds and templates live under
   other users' project directories and reading them is legitimate.

Rejections return `{ok: false, error: "rejected by shell policy", reason: ...}`,
counted as a failed tool call in the telemetry — so an agent repeatedly fighting
the policy is visible in the comparison.

### Does guarded mode get in the agent's way?

Measured, not assumed. I replayed **774 distinct commands actually sent to this
cluster** across past working sessions (extracted from Claude Code transcripts)
through the guarded checker:

| outcome | count |
|---|---|
| allowed | **704 (91%)** |
| blocked by design — write outside `$HOOMD_MCP_BASE` | 9 |
| blocked by design — `ssh` / `scp` / `git` / `mpirun` | 12 |
| artifacts of the replay harness's own escaping | 21 |
| genuine parser gaps | ~14 |

The first audit round was much worse and exposed real bugs, all now fixed:
`2>&1` was being parsed as a background operator (`&`) and thus rejected almost
every command; heredoc bodies (`python3 <<'EOF' … EOF`) were scanned as if they
were shell commands; `\`-newline continuations split a command in two; and paths
containing spaces were mis-tokenised. `timeout`, `sacctmgr`, `sleep`, `mapfile`,
`ps`, `exit`, `break` and shell function definitions were also added after the
audit showed them in legitimate use.

What still gets refused, and why it doesn't matter for an agent doing a task:

* **Writes outside the benchmark tree.** By design — an agent works in its own
  session directory. Reads are *not* restricted (unless you set
  `HOOMD_MCP_READ_ROOTS`), so the HOOMD sources, other users' reference scripts,
  and any existing trajectory remain fully readable.
* **`ssh`/`scp`/`git`/`mpirun`/`srun`.** Replaced by `write_file` and
  `submit_job`, which do the same job *and* record it.
* **A variable as the program name** (`$MYPROG script.py`). Unresolvable
  statically, and the obvious way to smuggle a blocked program, so it's refused;
  write the literal name.
* **Multi-line shell programs with a command name on its own continuation
  line.** A parser limitation. Trivially avoided, and if an agent wants real
  scripting it should `write_file` a script and run it.

Verdict: guarded mode does not meaningfully constrain the workflow this server
exists for — inspect the build, write scripts, submit jobs, read logs, analyse
output. It constrains everything *around* that workflow. Rejections also carry a
message naming the right tool, so an agent can correct itself in one turn, and
they show up as failed tool calls in the telemetry if it can't.

### This is not a security boundary

Be clear-eyed about what the modes buy you. `python` has to stay allowlisted for
an agent to inspect HOOMD at all, and `python -c` can do anything the account
can. Even in `readonly`, an agent can `write_file` a script and `submit_job` it.
So in every mode, an agent retains the full power of your cluster account.

What you actually get is: protection against accidents (`rm -rf` in the wrong
directory), no casual exfiltration path, blast radius confined to
`$HOOMD_MCP_BASE` for ordinary file operations, and honest telemetry — because
`cat > file` and bare `sbatch` bypass the versioning and job tracking that
`write_file` and `submit_job` provide.

If you need real enforcement, it has to come from the OS, not from this server:

* a dedicated low-privilege cluster account for agent runs, with group access to
  only the HOOMD builds and the benchmark tree;
* an **SSH forced command** (`command="…" ssh-rsa …` in `authorized_keys`) that
  restricts what an inbound key may execute;
* filesystem permissions that make everything outside `$HOOMD_MCP_BASE`
  unwritable by that account;
* Slurm account limits (`sacctmgr`) so a runaway agent cannot burn your fairshare.

Recommendation: `guarded` for your own agents, `readonly` when handing the server
to an agent you did not write or when you want the cleanest possible telemetry,
`open` only while debugging the server itself.

## 11. Known limitations

* One active session per server process (the agent's own run). Concurrent agents
  need separate server processes — which is the normal setup anyway.
* Token counts are self-reported; see §6.
* `run_shell` is policy-checked (§10) but not sandboxed. Even in `readonly`,
  an agent can `write_file` a script and `submit_job` it, so it retains the full
  power of your cluster account. Run agents you trust, keep `HOOMD_MCP_BASE` on
  scratch-like space, and see §10 for real enforcement options.
* `estimate_runtime` needs history: it only learns from jobs submitted through
  `submit_job` whose command line contains parseable `--N` / `--steps`. Expect
  "insufficient data" on a fresh install.
* `watch_job` blocks the server process while waiting. That is fine for one
  agent per process (the normal setup), and it is capped at 90 s by default —
  see `HOOMD_MCP_MAX_WATCH_S`.
* `postprocessing_catalog` states conventions but cannot enforce them. Two
  agents can follow the same catalog and still implement the bond cutoff
  differently — check the saved script when a number looks surprising.
* No file download to the local machine, by design. Inspect results on the
  cluster, or `scp` them yourself when you want to look at a `.gsd`.
