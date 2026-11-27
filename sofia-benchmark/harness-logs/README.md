# Harness logs: the LLM side of the benchmark sessions

Copied from the local machine on 2026-11-25. All 14 files were verified by
SHA-256 against the originals after the copy.

## Why this directory exists

A session under `agent-benchmark/sessions/` holds everything the MCP server saw:
the timestamped tool-call log with full arguments (`events.jsonl`), the metrics,
the problem log, the task prompt, and the whole `work/` directory. It does not
hold the conversation, because the server never receives it. The prompts as the
model saw them, the model's own replies, and the per-request token counts with
the cache breakdown that the cost is computed from are written only by the
command-line harness, on the machine the harness ran on.

Those harness logs are kept under each tool's own retention policy. Claude Code's
window has already passed, so no LLM-side record survives for Claude Opus 5 or
Claude Sonnet 5. Codex CLI and the Antigravity CLI still had theirs, and this
directory is a copy of what they had, made before it could age out too.

Costs reported in the paper were computed from these logs while they still
existed for all four agents.

## codex-cli/

Codex CLI rollout logs, one JSONL record per line, zstd compressed. Read with
`zstd -dc <file>`. Each carries a `session_meta` record with the harness version
(0.154.0), `turn_context` records with the model, and one
`token_usage_record` per API response with the input, cached-input, and output
token counts.

### 09/21, the two comparison rounds

| File | Thread | Model | API responses |
|---|---|---|---|
| `rollout-2026-09-21T14-55-12-...7d90...` | round 1, the agent | `gpt-5.6-terra` | 79 |
| `rollout-2026-09-21T14-55-13-...7e8c...` | round 1, approval reviewer | `codex-auto-review` | 70 |
| `rollout-2026-09-21T18-59-54-...8227...` | round 2, the agent | `gpt-5.6-terra` | 30 |
| `rollout-2026-09-21T18-59-54-...82df...` | round 2, approval reviewer | `codex-auto-review` | 34 |

Round 1 is task `bd-gel-phi010`, MCP session
`20260921-145534_codex-cli-gpt-5.6-terra_467471`. Round 2 is
`bd-gel-phi010-figures`, MCP session
`20260921-190008_codex-cli-gpt-5.6-terra_a8966f`.

**Read the pair of files per round carefully.** Within a round the two files
share one Codex session id but have disjoint `response_id` and `turn_id` sets, so
they are two separate threads, not duplicate logs. The agent thread is a single
turn containing many model calls, which is how `codex exec` runs a task. The
other thread is Codex CLI's own command-approval reviewer: it runs a different
model, `codex-auto-review`, at low reasoning effort, and each of its turns is
prompted with the agent's transcript and asked to assess the command the agent
wants to run. It performs no simulation work, and it is part of the harness, not
the model under test. GPT-5.6-terra itself made 79 model requests for the task,
not 149.

Deduplicating by `response_id` and pricing the agent thread at the published
rates for GPT-5.6-terra ($2 and $12 per million input and output tokens, cached
reads at 0.1x the input rate) reproduces the costs reported in the paper: $1.55
for the task against the reported $1.57, and $0.50 for the figure pass against
the reported $0.51.

### 09/15

Four rollouts from 2026-09-15, three on `gpt-5.6-terra` and one on
`codex-auto-review`. None of them contacts the MCP server, so none is a run
reported in the paper. They are kept as found rather than filtered out.

## antigravity-cli/

Antigravity CLI conversation stores, one SQLite database per conversation. The
agent's steps are in the `steps` table as protocol-buffer blobs, so they are not
plain text; the MCP session ids are recoverable by scanning the blobs for the
session-id pattern, which is how the mapping below was made. These stores carry
no model identifier and no sampling settings of their own.

| File | Local time | MCP session ids referenced |
|---|---|---|
| `e95d16e5-...` | 2026-09-21 16:03 | round 1: `20260921-145522_antigravity-cli-gemini-3.6-flash_f3cdda` |
| `81bd3b82-...` | 2026-09-21 19:10 | round 2: `...-190000_...afb41f`, and round 1 by reference |
| `cd475a5d-...` | 2026-09-22 19:21 | all eight round-1 and round-2 sessions, plus `20260922-191625_antigravity-cli-gemini-3.6-flash_993abc` |
| `5ba4c4d4-...` | 2026-09-22 19:29 | `20260922-192146_antigravity-cli-gemini-3.6-flash_7ce811` |
| `312fbadb-...` | 2026-09-22 19:09 | none |
| `38c56bcb-...` | 2026-09-22 19:09 | none |

The first two are the Gemini 3.6 Flash agent runs for the two rounds. The third
reads across all eight sessions of both rounds and is a later comparison session,
not an agent run. Two of the session ids seen here,
`20260922-191625_...993abc` and `20260922-192146_...7ce811`, do not appear in
`agent-benchmark/index.jsonl` or under `agent-benchmark/sessions/`, so there were
Gemini sessions on 2026-09-22 whose server-side records were never indexed. They
are not used in the paper.

## Caveat on model identifiers

Throughout the benchmark, the model name attached to a session is the name the
agent declared to the MCP server when it opened the session. Codex CLI is the one
harness here that records a model identifier of its own, and it agrees:
`gpt-5.6-terra`. For the other agents there is no independent confirmation from
the harness side.
