#!/usr/bin/env python3
"""
token_usage.py — measure what an agent run actually cost, from the transcript.

`report_usage` in the MCP server is self-reported: a model cannot see its own
token usage, so it guesses, and the guess is wrong (in the first benchmark run
it was off by ~7x). This reads the ground truth out of the Claude Code session
transcript instead.

Three things it does:

  --per-turn            one row per typed user prompt: what that turn cost
  --window A B          totals between two timestamps (one benchmark session)
  --emit-usage-line     print the JSON line to put in a session's usage.jsonl

Two details that make hand-rolled versions wrong, both handled here:

  1. One API response can appear as SEVERAL transcript records (they share a
     `requestId` and each repeats the same `usage` block). Summing records
     double-counts; this dedupes by requestId. In the run that prompted this
     script, 417 records carried only 214 distinct requests.
  2. Almost all input arrives as CACHE READS, not fresh input tokens. Ignoring
     cache_read_input_tokens makes a $24 run look like $0.20.

ACCURACY: transcript-derived totals are a LOWER BOUND. Claude Code also writes
periodic `cost-state` records carrying its own billing-side accounting, and
those run ~10-20% higher on cache reads because a retried request is billed but
only its successful response reaches the transcript. Use cost-state for the
absolute total (it is authoritative but only refreshed every so often, so the
last one can be stale) and the transcript for attribution -- which turn, which
window. Both are printed.

For the other CLIs in the benchmark:
    Codex   : ~/.codex/sessions/<date>/rollout-*.jsonl, "token_usage_record" entries
    Antigravity : run it with --output-format json (or stream-json) and read the
              "usage" block from the result line. It is NOT written to the
              conversation .db, so it must be captured at launch time.

Usage:
    python3 token_usage.py --per-turn
    python3 token_usage.py --window 2026-09-14T19:20:39Z 2026-09-14T20:11:30Z
    python3 token_usage.py --window ... --emit-usage-line --label "measured"
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import sys

# $ per 1M tokens. Cache read = 0.1x input, cache write = 1.25x input
# (standard Anthropic prompt-caching rates).
PRICES = {
    "claude-opus-5":        (5.00, 25.00),
    "claude-opus-4-8":      (5.00, 25.00),
    "claude-sonnet-5":      (2.00, 10.00),
    "claude-sonnet-4-6":    (3.00, 15.00),
    "claude-haiku-4-5":     (1.00, 5.00),
    # non-Anthropic, for the cross-agent benchmark
    "gpt-5.6-terra":        (2.00, 12.00),
    "gpt-5.6-luna":         (0.20, 1.00),
    "gemini-3.6-flash":     (0.75, 3.75),   # introductory rate to 31 Dec 2026
    "claude-fable-5-1":     (10.00, 50.00),
    "claude-fable-5":       (10.00, 50.00),
}
CACHE_READ_MULT = 0.10
CACHE_WRITE_MULT = 1.25


def price_for(model: str) -> tuple[float, float]:
    """Longest-prefix match, so 'claude-opus-5[1m]' and dated ids both resolve."""
    base = model.split("[")[0]
    best = None
    for known in PRICES:
        if base.startswith(known) and (best is None or len(known) > len(best)):
            best = known
    return PRICES.get(best, (0.0, 0.0))


def cost_of(model: str, u: dict) -> float:
    pin, pout = price_for(model)
    return (u["input"] / 1e6 * pin
            + u["output"] / 1e6 * pout
            + u["cache_read"] / 1e6 * pin * CACHE_READ_MULT
            + u["cache_write"] / 1e6 * pin * CACHE_WRITE_MULT)


def blank() -> dict:
    return {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0,
            "thinking": 0, "requests": 0}


def add(dst: dict, u: dict) -> None:
    for k in ("input", "output", "cache_read", "cache_write", "thinking", "requests"):
        dst[k] += u[k]


def parse_ts(s: str) -> dt.datetime | None:
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def cost_state(path: str) -> dict | None:
    """Claude Code's own billing snapshot: authoritative total, possibly stale."""
    last, last_line, total = None, 0, 0
    with open(path, errors="replace") as fh:
        for i, line in enumerate(fh):
            total = i
            if '"cost-state"' not in line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("type") == "cost-state":
                last, last_line = rec, i
    if last is None:
        return None
    return {"total_cost_usd": last.get("totalCostUSD"),
            "model_usage": last.get("modelUsage", {}),
            "snapshot_line": last_line, "file_lines": total,
            "stale_lines": total - last_line}


def newest_transcript(project_dir: str) -> str:
    files = glob.glob(os.path.join(project_dir, "*.jsonl"))
    if not files:
        sys.exit(f"no transcripts found in {project_dir}")
    return max(files, key=os.path.getmtime)


def load(path: str) -> tuple[list[dict], list[dict]]:
    """Return (turns, requests).

    turns:    one per typed user prompt, in order
    requests: deduped API responses, each tagged with its turn index
    """
    turns: list[dict] = []
    requests: list[dict] = []
    seen: set[str] = set()

    with open(path, errors="replace") as fh:
        for line in fh:
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            kind = rec.get("type")
            ts = parse_ts(rec.get("timestamp", ""))

            if kind == "user" and rec.get("promptSource") in ("typed", "suggestion_accepted"):
                msg = rec.get("message") or {}
                content = msg.get("content")
                if isinstance(content, list):
                    text = " ".join(c.get("text", "") for c in content
                                    if isinstance(c, dict) and c.get("type") == "text")
                else:
                    text = str(content or "")
                turns.append({"n": len(turns) + 1, "ts": ts,
                              "prompt": " ".join(text.split())[:100],
                              "usage": blank(), "models": set()})

            elif kind == "assistant":
                msg = rec.get("message") or {}
                u = msg.get("usage")
                rid = rec.get("requestId")
                if not u or not rid or rid in seen:
                    continue          # dedupe: one API response, several records
                seen.add(rid)
                det = u.get("output_tokens_details") or {}
                entry = {
                    "ts": ts,
                    "model": msg.get("model", "unknown"),
                    "turn": len(turns),          # 0 = before any typed prompt
                    "input": u.get("input_tokens", 0) or 0,
                    "output": u.get("output_tokens", 0) or 0,
                    "cache_read": u.get("cache_read_input_tokens", 0) or 0,
                    "cache_write": u.get("cache_creation_input_tokens", 0) or 0,
                    "thinking": det.get("thinking_tokens", 0) or 0,
                    "requests": 1,
                }
                requests.append(entry)
                if turns:
                    add(turns[-1]["usage"], entry)
                    turns[-1]["models"].add(entry["model"])
    return turns, requests


def fmt(n: int) -> str:
    return f"{n:,}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--transcript", default=None,
                    help="path to a .jsonl transcript (default: newest in --project-dir)")
    ap.add_argument("--project-dir",
                    default=os.path.expanduser("~/.claude/projects/-Users-narges"))
    ap.add_argument("--per-turn", action="store_true",
                    help="one row per typed user prompt, with a running total")
    ap.add_argument("--window", nargs=2, metavar=("START", "END"),
                    help="ISO timestamps; total over this interval only")
    ap.add_argument("--emit-usage-line", action="store_true",
                    help="print the JSON line for a session's usage.jsonl")
    ap.add_argument("--label", default="measured from Claude Code transcript")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args()

    path = args.transcript or newest_transcript(args.project_dir)
    turns, requests = load(path)

    cs = cost_state(path)
    if not args.json:
        print(f"transcript : {path}")
        print(f"requests   : {len(requests)} deduped API responses "
              f"across {len(turns)} typed prompts")
        if cs:
            stale = ""
            if cs["stale_lines"] > 20:
                stale = (f"  [STALE: {cs['stale_lines']} lines written since; "
                         "transcript totals below are more current]")
            print(f"cost-state : ${cs['total_cost_usd']:,.2f} "
                  f"(Claude Code's own billing snapshot){stale}")
        print()

    # ---- window mode ------------------------------------------------------
    if args.window:
        t0, t1 = parse_ts(args.window[0]), parse_ts(args.window[1])
        tot, models = blank(), {}
        for r in requests:
            if r["ts"] and t0 <= r["ts"] <= t1:
                add(tot, r)
                models.setdefault(r["model"], blank())
                add(models[r["model"]], r)
        total_cost = sum(cost_of(m, u) for m, u in models.items())

        if args.emit_usage_line:
            print(json.dumps({
                "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                "label": args.label,
                "input_tokens": tot["input"],
                "output_tokens": tot["output"],
                "cached_input_tokens": tot["cache_read"],
                "reasoning_tokens": tot["thinking"],
                "llm_turns": tot["requests"],
                "cost_usd": round(total_cost, 4),
                "source": "transcript",
                "cache_write_tokens": tot["cache_write"],
                "models": sorted(models),
            }))
            return

        print(f"window     : {args.window[0]} .. {args.window[1]}")
        for k in ("requests", "input", "output", "thinking", "cache_read", "cache_write"):
            print(f"  {k:<12s} {fmt(tot[k]):>14s}")
        print(f"  {'COST':<12s} {'$' + format(total_cost, ',.2f'):>14s}   (lower bound)")
        for m, u in sorted(models.items()):
            print(f"     {m:<28s} ${cost_of(m, u):>8,.2f}")
        return

    # ---- per-turn mode ----------------------------------------------------
    if args.per_turn:
        rows, running = [], 0.0
        for t in turns:
            c = sum(cost_of(m, t["usage"]) for m in t["models"]) if t["models"] \
                else cost_of("claude-opus-5", t["usage"])
            running += c
            rows.append({"turn": t["n"],
                         "time": t["ts"].isoformat(timespec="seconds") if t["ts"] else "",
                         "prompt": t["prompt"],
                         "requests": t["usage"]["requests"],
                         "output_tokens": t["usage"]["output"],
                         "cache_read_tokens": t["usage"]["cache_read"],
                         "cost_usd": round(c, 4),
                         "cumulative_usd": round(running, 4)})
        if args.json:
            print(json.dumps(rows, indent=1))
            return
        print(f"{'#':>3} {'cost':>8} {'cum':>9} {'reqs':>5} {'out tok':>9} "
              f"{'cache rd':>11}  prompt")
        print("-" * 100)
        for r in rows:
            print(f"{r['turn']:>3} {r['cost_usd']:>8.2f} {r['cumulative_usd']:>9.2f} "
                  f"{r['requests']:>5} {r['output_tokens']:>9,} "
                  f"{r['cache_read_tokens']:>11,}  {r['prompt'][:52]}")
        print("-" * 100)
        print(f"{'':>3} {'':>8} {running:>9.2f}  total")
        return

    # ---- default: whole transcript ---------------------------------------
    tot, models = blank(), {}
    for r in requests:
        add(tot, r)
        models.setdefault(r["model"], blank())
        add(models[r["model"]], r)
    total_cost = sum(cost_of(m, u) for m, u in models.items())
    for k in ("requests", "input", "output", "thinking", "cache_read", "cache_write"):
        print(f"  {k:<12s} {fmt(tot[k]):>14s}")
    print(f"  {'COST':<12s} {'$' + format(total_cost, ',.2f'):>14s}")
    for m, u in sorted(models.items()):
        print(f"     {m:<28s} ${cost_of(m, u):>8,.2f}")


if __name__ == "__main__":
    main()
