#!/usr/bin/env python3
"""
hoomd-agent-mcp — a thin cluster bridge + benchmark recorder for LLM agents
running HOOMD-blue colloid simulations on the Northeastern Explorer cluster.

Design rule: THE SERVER DOES NOT DO SCIENCE.
It does not write simulation scripts, does not validate physics parameters,
does not retry failed jobs, and does not diagnose errors. The agent does all
of that. The server only:

  1. moves bytes to/from the cluster (write_file / read_file / run_shell),
  2. submits and reports on Slurm jobs (submit_job / job_status / job_output),
  3. helps the agent find ground truth in the installed HOOMD build
     (search_hoomd),
  4. records everything measurable about the agent's attempt so that
     different agents/models can be compared (start_session ... end_session,
     compare_sessions).

Every tool call is timed and logged to events.jsonl on the cluster.
See README.md for the full data model and metric definitions.
"""

from __future__ import annotations

import base64
import functools
import json
import os
import re
import shlex
import subprocess
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from mcp.server.fastmcp import FastMCP, Image

try:  # optional: load a .env sitting next to this file
    from dotenv import load_dotenv

    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
except Exception:  # pragma: no cover - dotenv is a convenience, not a requirement
    pass


###############################################################################
# 1. Configuration — everything is overridable through the environment so that
#    another person (or another agent harness) can use this server unmodified.
###############################################################################

HOST = os.environ.get("HOOMD_MCP_HOST", "<user>@<cluster-host>")
BASE = os.environ.get("HOOMD_MCP_BASE", "/projects/props/Narges/agent-benchmark")
ENV_SCRIPT = os.environ.get(
    "HOOMD_MCP_ENV_SCRIPT", "/projects/props/Narges/software/hoomd_mod_env.sh"
)
HOOMD_PKG = os.environ.get(
    "HOOMD_MCP_HOOMD_PKG",
    "/projects/props/Narges/software/conda_envs/hoomd421/lib/python3.10/site-packages/hoomd",
)
TEMPLATES = os.environ.get(
    "HOOMD_MCP_TEMPLATES", "/projects/props/Narges/software/hoomd4.2.1-mod/scripts"
)
DOCS = os.environ.get(
    "HOOMD_MCP_DOCS",
    "/projects/props/Narges/software/hoomd4.2.1-mod/hoomd-4.2.1-procf/sphinx-doc",
)
REMOTE_PYTHON = os.environ.get(
    "HOOMD_MCP_PYTHON", "/projects/props/Narges/software/conda_envs/hoomd421/bin/python"
)
_POSTPROC_VENV_PY = os.environ.get(
    "HOOMD_MCP_POSTPROC_PYTHON",
    "/projects/props/Narges/software/postproc-venv/bin/python")
GPU_TYPE = os.environ.get("HOOMD_MCP_GPU_TYPE", "v100-sxm2")
GPU_PARTITION = os.environ.get("HOOMD_MCP_GPU_PARTITION", "gpu")
CPU_PARTITION = os.environ.get("HOOMD_MCP_CPU_PARTITION", "short")

SESSIONS = f"{BASE}/sessions"
INDEX = f"{BASE}/index.jsonl"
LIBRARY = f"{BASE}/library"            # reusable scripts, written by agents
                                       # partitioned per agent: library/<agent>-<model>/

# run_shell policy: "open" | "guarded" (default) | "readonly". See section 2b.
SHELL_MODE = os.environ.get("HOOMD_MCP_SHELL_MODE", "guarded").strip().lower()

# Optional read jail for run_shell: colon-separated absolute prefixes the agent
# may read from. Empty (default) = reads are governed by unix permissions only,
# which is usually what you want since the reference builds live in other
# users' project directories.
READ_ROOTS = [r for r in os.environ.get("HOOMD_MCP_READ_ROOTS", "").split(":") if r]

# Hard caps so a single tool result can never blow up the agent's context.
MAX_RESULT_BYTES = int(os.environ.get("HOOMD_MCP_MAX_RESULT_BYTES", "40000"))
DEFAULT_SHELL_TIMEOUT = 60
MAX_SHELL_TIMEOUT = 600
# Hard cap for watch_job. MCP clients impose their own per-call timeout --
# Claude Code cuts a single tool call off at 120 s and backgrounds it, which
# loses the synchronous result. Default below that; raise only if your client
# allows longer calls.
MAX_WATCH_S = int(os.environ.get("HOOMD_MCP_MAX_WATCH_S", "90"))

mcp = FastMCP(
    "hoomd-agent",
    instructions=(
        "Thin bridge to the Northeastern Explorer cluster for HOOMD-blue 4.2.1-mod "
        "colloid simulations (Brownian Dynamics and DPD).\n"
        "\n"
        "YOU write the simulation and post-processing scripts. This server will not "
        "write them for you, will not check your physics, and will not fix your "
        "errors. Expected loop:\n"
        "  1. get_task(...)                 <- if you were pointed at a task id\n"
        "  2. start_session(...)            <- required; starts the clock\n"
        "  3. cluster_info()                <- paths, HOOMD version, GPU\n"
        "  4. search_hoomd(...) + read_file(...) <- learn the real API of THIS build.\n"
        "     MANDATORY for any simulation type you have not run here before: check\n"
        "     the docs corpus for the concept, the package corpus for the exact API,\n"
        "     and the templates corpus for a working example. Do not write a force\n"
        "     field or integrator from memory.\n"
        "  5. write_file(...)               <- your sim script\n"
        "  6. estimate_runtime(...) then submit_job(...) <- run it on a compute node\n"
        "  7. watch_job / job_status / job_output <- wait, diagnose, fix, resubmit\n"
        "  8. snapshot_gsd(...)             <- verify frames were actually written\n"
        "  9. postprocessing_catalog()      <- what to analyse and by which convention;\n"
        "     search_library() FIRST (someone may have written it), then write your own\n"
        "     analysis scripts and save_to_library() the ones that work\n"
        " 10. report_usage(...) then end_session(...)\n"
        "\n"
        "THREE STANDING DUTIES, for every task:\n"
        "  * ANALYSE. A finished job is not a result. Work through\n"
        "    postprocessing_catalog() -- at minimum preflight, gsd_health, log_analysis,\n"
        "    equilibration, msd, structure, rdf, pair_correlation, structure_factor,\n"
        "    density_fluctuation, pore_size, figures, ovito_render, verdict -- following\n"
        "    its conventions\n"
        "    exactly, and report the numbers. The catalog gives requirements, never code:\n"
        "    you write the code. The eleven named figures are REQUIRED, not decoration: they\n"
        "    are how a human compares your run against another agent's.\n"
        "  * KEEP THE CODE. Everything you write lands on the cluster and is versioned.\n"
        "    Anything worth running again goes into save_to_library() so YOUR next\n"
        "    session starts from it. Check search_library() before writing anything.\n"
        "    Your library and your sessions are private to you: other agents' work is\n"
        "    not readable, and yours is not readable by them.\n"
        "  * LOOK AT YOUR FIGURES. Call view_figure() on each one and fix what you\n"
        "    see before finishing. You cannot judge a plot you have not looked at.\n"
        "  * LEAVE A READABLE FOLDER. end_session sorts your files into\n"
        "    scripts/ outputs/ figures/ logs/ and writes a README.md. You must supply\n"
        "    plain_summary= : the same story in plain words, for a researcher opening\n"
        "    the folder months later who did not watch you work.\n"
        "  * REPORT PROBLEMS. Call log_issue() for every failure, surprise, wrong\n"
        "    default, missing doc or dead end -- solved or not. Say what fixed it. This\n"
        "    is how difficulties reach the researchers instead of dying in your\n"
        "    transcript, and an issue you solved in seconds is still worth recording.\n"
        "\n"
        "NEVER run a simulation through run_shell: that executes on the LOGIN node "
        "and will be killed. run_shell is for inspection only (ls, grep, sacct, "
        "python -c 'import hoomd'). All compute goes through submit_job. run_shell "
        "is also allowlisted by default, so create files with write_file and submit "
        "jobs with submit_job rather than shell redirection or bare sbatch; if a "
        "command is rejected, the reason field tells you what is permitted.\n"
        "\n"
        "Ground truth for the API is the INSTALLED package on the cluster, not your "
        "memory: this is a modified HOOMD 4.2.1 build (it has hoomd.md.pair.DPDMorse, "
        "which stock HOOMD does not). Use search_hoomd before guessing a class name, "
        "parameter, or default. Reference scripts for both BD and DPD workflows are "
        "on the cluster under the templates directory reported by cluster_info()."
    ),
)


###############################################################################
# 2. SSH plumbing
#
#    One connection is multiplexed across all calls (ControlMaster), so tool
#    latency stays low even though every call is a fresh ssh invocation.
###############################################################################

_CTL = f"/tmp/hoomd-mcp-{os.getuid()}-%C"
_SSH_OPTS = [
    "-o", "BatchMode=yes",
    "-o", "ConnectTimeout=15",
    # Keepalives. Without these a connection that goes quiet -- a long grep, a
    # busy scheduler, a VPN in the middle -- can be silently reaped by a NAT or
    # firewall, which surfaces as "the cluster keeps disconnecting".
    "-o", "ServerAliveInterval=30",
    "-o", "ServerAliveCountMax=6",
    "-o", "TCPKeepAlive=yes",
    # Reuse one authenticated connection across tool calls.
    "-o", "ControlMaster=auto",
    "-o", f"ControlPath={_CTL}",
    "-o", "ControlPersist=1800",
]

# ssh exit 255 = ssh itself failed (dropped connection, dead multiplex socket,
# refused auth) rather than the remote command failing. The usual cause in a
# long session is a stale control socket left behind when the laptop slept or
# the VPN dropped: the file still exists, the connection behind it is gone.
_SSH_TRANSIENT = (
    "Connection closed", "Connection reset", "Connection timed out",
    "broken pipe", "Broken pipe", "control socket", "multiplex",
    "Timeout, server", "kex_exchange_identification", "Connection refused",
)


def _clear_control_socket() -> None:
    """Drop a dead multiplex socket so the next ssh opens a fresh connection."""
    import glob as _glob
    for sock in _glob.glob(f"/tmp/hoomd-mcp-{os.getuid()}-*"):
        try:
            os.unlink(sock)
        except OSError:
            pass


def _ssh_once(remote: str, timeout: int, stdin: bytes | None) -> dict:
    cmd = ["ssh", *_SSH_OPTS, HOST, remote]
    try:
        p = subprocess.run(cmd, input=stdin, capture_output=True, timeout=timeout)
        return {
            "ok": p.returncode == 0,
            "returncode": p.returncode,
            "stdout": p.stdout.decode("utf-8", "replace"),
            "stderr": p.stderr.decode("utf-8", "replace"),
        }
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "returncode": 124,
            "stdout": "",
            "stderr": f"timeout after {timeout}s (login-node commands must be short; use submit_job for compute)",
        }
    except Exception as exc:
        return {"ok": False, "returncode": 255, "stdout": "", "stderr": f"ssh failed: {exc}"}


def _ssh(remote: str, timeout: int = DEFAULT_SHELL_TIMEOUT, stdin: bytes | None = None) -> dict:
    """Run one command on the cluster login node. Never raises.

    Retries once on a transient ssh-level failure after clearing the multiplex
    socket, so a dropped connection costs a second rather than a manual restart.
    A command that runs and fails is NOT retried -- only ssh itself failing.
    """
    res = _ssh_once(remote, timeout, stdin)
    if res["returncode"] == 255 and any(m in res["stderr"] for m in _SSH_TRANSIENT):
        _clear_control_socket()
        retry = _ssh_once(remote, timeout, stdin)
        retry["ssh_retried"] = True
        retry["first_attempt_stderr"] = res["stderr"][-300:]
        return retry
    if res["returncode"] == 255 and "Permission denied" in res["stderr"]:
        res["stderr"] += (
            "\n[mcp] ssh authentication failed, not a dropped connection. "
            "Passwordless key auth must work: test `ssh " + HOST + " hostname` in a terminal."
        )
    return res


def _sh(script: str, timeout: int = DEFAULT_SHELL_TIMEOUT) -> dict:
    """Run a bash snippet remotely, quoting it as a single argument."""
    return _ssh(f"bash -c {shlex.quote(script)}", timeout=timeout)


def _in_env(script: str, timeout: int = DEFAULT_SHELL_TIMEOUT) -> dict:
    """Run a bash snippet remotely with the HOOMD conda environment sourced."""
    return _sh(
        "source /etc/profile.d/modules.sh >/dev/null 2>&1; "
        f"source {shlex.quote(ENV_SCRIPT)} >/dev/null 2>&1; {script}",
        timeout=timeout,
    )


def _remote_python(source: str, timeout: int = 120) -> dict:
    """Ship a short python program to the cluster, run it, parse its JSON stdout.

    Used for anything that would otherwise need many round-trips (scanning all
    session logs, reading a gsd header). One ssh call instead of dozens.
    """
    payload = base64.b64encode(source.encode()).decode()
    tmp = f"/tmp/_hoomd_mcp_{uuid.uuid4().hex[:8]}.py"
    res = _sh(
        f"base64 -d > {tmp} <<'B64EOF'\n{payload}\nB64EOF\n"
        f"{shlex.quote(REMOTE_PYTHON)} {tmp}; rc=$?; rm -f {tmp}; exit $rc",
        timeout=timeout,
    )
    if not res["ok"]:
        return {"ok": False, "error": "remote python failed",
                "stderr": res["stderr"][-3000:], "stdout": res["stdout"][-1000:]}
    try:
        return {"ok": True, **json.loads(res["stdout"])}
    except json.JSONDecodeError:
        return {"ok": False, "error": "could not parse remote output",
                "raw": res["stdout"][-3000:]}


def _clip(text: str, limit: int = MAX_RESULT_BYTES) -> tuple[str, bool]:
    """Truncate from the FRONT so the most recent/most relevant tail survives."""
    if len(text) <= limit:
        return text, False
    return "...[truncated: showing last %d of %d chars]...\n%s" % (
        limit, len(text), text[-limit:],
    ), True


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")



###############################################################################
# 2b. run_shell policy
#
#     run_shell is the one tool that can do anything, so it is the one tool
#     that needs a policy. HOOMD_MCP_SHELL_MODE selects it:
#
#       open     - no checks. Original behaviour. Use only with agents you
#                  trust as much as you trust yourself.
#       guarded  - DEFAULT. Allowlisted programs only; file-modifying commands
#                  and output redirection confined to the benchmark tree;
#                  privilege, networking, and destructive commands blocked.
#       readonly - inspection only. No mkdir/cp/mv/rm, no redirection, no
#                  sbatch. Every file must be created through write_file
#                  (versioned + instrumented) and every job through submit_job,
#                  which also makes the telemetry complete rather than partial.
#
#     READ THIS BEFORE RELYING ON IT: these modes are a SAFETY mechanism, not a
#     security boundary. `python` must stay allowlisted for the agent to inspect
#     HOOMD at all, and any agent can write_file a script and submit_job it.
#     A determined agent therefore retains the full power of your cluster
#     account in every mode. What the modes buy you is protection against
#     accidents and casual misbehaviour, plus honest telemetry. If you need a
#     real boundary, enforce it in the OS: a dedicated low-privilege cluster
#     account, an SSH forced command wrapping this server's calls, or
#     filesystem permissions on everything outside HOOMD_MCP_BASE.
###############################################################################

_READ_CMDS = {
    # inspection
    "ls", "cat", "head", "tail", "tac", "nl", "wc", "stat", "file", "du", "df",
    "tree", "find", "grep", "egrep", "fgrep", "rg", "diff", "cmp", "md5sum",
    "sha256sum", "readlink", "realpath", "basename", "dirname",
    # text processing
    "awk", "sed", "cut", "sort", "uniq", "tr", "column", "paste", "join",
    "fold", "jq", "echo", "printf", "xargs", "seq", "timeout", "mapfile",
    "readarray",
    # environment / identity
    "pwd", "whoami", "id", "hostname", "date", "env", "which", "type",
    "module", "conda", "quota", "uname", "nproc", "free", "uptime",
    # python + data (see the caveat above: python is unrestricted by nature)
    "python", "python3", "pip", "h5ls", "h5dump", "ovitos",
    # slurm, read-only
    "squeue", "sacct", "sinfo", "sstat", "scontrol", "sshare", "sprio", "seff",
    "sacctmgr", "nvidia-smi",
    # shell keywords/builtins that can lead a segment
    "if", "then", "else", "elif", "fi", "for", "while", "do", "done", "case",
    "esac", "test", "[", "true", "false", "set", "export", "source", ".",
    "time", "cd", "read", "sleep", "break", "continue", "until", "wait", ":",
    "exit", "ps",
}

_WRITE_CMDS = {
    "mkdir", "cp", "mv", "rm", "rmdir", "touch", "ln", "tee", "tar", "gzip",
    "gunzip", "zip", "unzip", "split", "chmod",
}

_JOB_CMDS = {"sbatch", "scancel"}

_DENY_CMDS = {
    # privilege / identity
    "sudo", "su", "doas", "passwd", "chown", "chgrp", "useradd", "userdel",
    # networking / exfiltration
    "ssh", "scp", "sftp", "rsync", "curl", "wget", "nc", "ncat", "telnet",
    "ftp", "git",
    # host / disk destruction
    "dd", "mkfs", "fdisk", "shutdown", "reboot", "systemctl", "mount",
    # scheduling side channels
    "crontab", "at",
    # process control
    "kill", "killall", "pkill",
    # compute on the login node (that is what submit_job is for)
    "srun", "salloc", "mpirun", "mpiexec",
    # shells (would defeat the allowlist entirely)
    "bash", "sh", "zsh", "ksh", "eval", "exec",
}

_DENY_PATTERNS = [
    (re.compile(r"\brm\b[^|;&]*\s+/(\s|$)"), "rm targeting the filesystem root"),
    (re.compile(r":\s*\(\s*\)\s*\{.*\|.*&"), "fork bomb"),
    (re.compile(r"/dev/(sd|nvme|hd)"), "raw block device access"),
    (re.compile(r"\.ssh/"), "access to ssh credentials"),
    (re.compile(r"(curl|wget)[^|]*\|\s*(ba)?sh"), "pipe-to-shell"),
    (re.compile(r"\bchmod\b[^|;&]*\b777\b"), "world-writable chmod"),
    (re.compile(r">\s*(~|\$HOME)/"), "write into home directory"),
]

_SAFE_DEV = {"/dev/null", "/dev/stdout", "/dev/stderr", "/dev/zero"}


def _strip_heredocs(command: str) -> str:
    """Drop heredoc bodies before parsing.

    `python3 <<'EOF' ... EOF` feeds its body to python, not to the shell, so the
    body must not be scanned for program names — otherwise every inline script
    trips the allowlist on its first word. Safe to skip because the programs
    that would *execute* a heredoc body as shell (bash, sh, eval) are blocked.
    """
    lines, out, i = command.split("\n"), [], 0
    while i < len(lines):
        out.append(lines[i])
        marker = re.search(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1", lines[i])
        i += 1
        if marker:
            delim = marker.group(2)
            while i < len(lines) and lines[i].strip() != delim:
                i += 1
            i += 1                       # skip the terminator itself
    return "\n".join(out)


def _split_segments(command: str) -> list[str]:
    """Split a command line into pipeline/list segments, respecting quotes.

    Command substitutions are appended as extra segments so a disallowed
    program cannot hide inside $(...) or backticks.
    """
    text = _strip_heredocs(command).replace("\\\n", " ")   # join continuations
    text = re.sub(r"[0-9]?>&[0-9]", " ", text)      # 2>&1 is not a background op
    text = re.sub(r"&>>?", " > ", text)             # &> file / &>> file

    segs, cur, quote, prev = [], [], None, ""
    for ch in text:
        if quote == "\n":                          # inside a # comment
            if ch == "\n":
                quote = None
                segs.append("".join(cur))
                cur = []
        elif quote:
            cur.append(ch)
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
            cur.append(ch)
        elif ch == "#" and (prev == "" or prev.isspace()):
            quote = "\n"                            # swallow to end of line
        elif ch in "|;&\n":
            segs.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
        prev = ch
    segs.append("".join(cur))
    inner = (re.findall(r"\$\(([^()]*)\)", text)
             + re.findall(r"<\(([^()]*)\)", text)      # process substitution
             + re.findall(r"`([^`]*)`", text))
    return [x.strip() for x in segs + inner if x.strip()]


def _tokens(segment: str) -> list[str]:
    """Split a segment into words, respecting quotes so that a path containing
    spaces stays one token. Falls back to whitespace splitting on bad quoting."""
    cleaned = segment.strip().lstrip("(){}! \t")
    try:
        return shlex.split(cleaned)
    except ValueError:
        return cleaned.split()


def _head_token(segment: str) -> str | None:
    """First program name in a segment, skipping VAR=value prefixes."""
    toks = _tokens(segment)
    while toks and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", toks[0]):
        toks.pop(0)
    if toks and re.match(r"^[A-Za-z_][A-Za-z0-9_]*\(\)$", toks[0]):
        return None                      # function definition; its body is checked separately
    return toks[0] if toks else None


def _path_allowed(token: str) -> bool:
    """Is this argument a path we are willing to let a write command touch?"""
    if token.startswith("-") or not token:
        return True                      # a flag, not a path
    t = token.strip("'\"")
    if t in _SAFE_DEV:
        return True
    if t.startswith("/"):
        if t.startswith("/tmp/"):
            return True
        if _owns(t) is False:            # another agent's session or library
            return False
        wd = STATE.get("workdir") or ""
        if wd and (t == wd or t.startswith(wd + "/")):
            return True
        mine = f"{LIBRARY}/{_identity()}"
        if STATE.get("session_id") and (t == mine or t.startswith(mine + "/")):
            return True
        return False                     # inside BASE but not mine: no writing
    return ".." not in t.split("/")      # relative paths resolve inside the workdir


def _check_shell(command: str, in_workdir: bool) -> tuple[bool, str]:
    """Return (allowed, reason). Reason is written to be actionable by the agent."""
    if SHELL_MODE == "open":
        return True, ""

    for pattern, why in _DENY_PATTERNS:
        if pattern.search(command):
            return False, f"blocked ({why}). shell_mode={SHELL_MODE}"

    for segment in _split_segments(command):
        head = _head_token(segment)
        if head is None:
            continue
        prog = os.path.basename(head.strip("'\""))
        if not prog or prog.isdigit() or prog[0] in "-<>":
            continue                     # redirection fragment, not a program
        if prog in _DENY_CMDS:
            return False, f"'{prog}' is blocked in shell_mode={SHELL_MODE}"
        if prog in _READ_CMDS:
            continue
        if prog in _JOB_CMDS:
            if SHELL_MODE == "readonly":
                return False, f"'{prog}' is not allowed in readonly shell mode - use submit_job"
            continue
        if prog in _WRITE_CMDS:
            if SHELL_MODE == "readonly":
                return False, (f"'{prog}' modifies files, which readonly shell mode forbids. "
                               "Create files with write_file instead.")
            if not in_workdir:
                return False, f"'{prog}' requires in_workdir=True so relative paths stay in your session"
            for token in _tokens(segment)[1:]:
                if not _path_allowed(token):
                    return False, f"'{prog}' target {token!r} is outside {BASE}"
            continue
        return False, (
            f"'{prog}' is not on the allowlist (shell_mode={SHELL_MODE}). Allowed: "
            "file inspection, text processing, python, and slurm query commands"
            + ("." if SHELL_MODE == "readonly" else ", plus file operations inside the benchmark tree.")
            + " Compute belongs in submit_job; new files belong in write_file."
        )

    # Per-agent isolation. Applies to reads as well as writes: an agent that can
    # read a competitor's session can copy its solution, and then the comparison
    # measures copying rather than capability.
    for token in re.findall(r"(?<![\w=])/[^\s;|&<>()'\"]+", command):
        if _owns(token) is False:
            return False, _isolation_error(token)

    if READ_ROOTS:
        roots = READ_ROOTS + [BASE, "/tmp"]
        for token in re.findall(r"(?<![\w=])/[^\s;|&<>()'\"]+", command):
            if token in _SAFE_DEV or any(token == r or token.startswith(r.rstrip("/") + "/") for r in roots):
                continue
            return False, (f"path {token!r} is outside the configured read roots "
                           f"({':'.join(READ_ROOTS)})")

    for target in re.findall(r"[0-9]?>{1,2}\s*([^\s;|&<>()]+)", command):
        if target.startswith("&"):
            continue                     # 2>&1 and friends
        if SHELL_MODE == "readonly":
            return False, "output redirection is not allowed in readonly shell mode - use write_file"
        if not _path_allowed(target):
            return False, f"redirect target {target!r} is outside {BASE}"

    return True, ""


###############################################################################
# 3. Session state + automatic telemetry
#
#    A "session" is one agent's attempt at one task. It owns a directory on the
#    cluster and three append-only logs. The decorator below records EVERY tool
#    call without the agent's cooperation, which is what makes the comparison
#    trustworthy: the agent can lie in report_usage, but it cannot hide a tool
#    call, a failed job, or how long it took.
###############################################################################

STATE: dict[str, Any] = {
    "session_id": None,
    "workdir": None,
    "t0": None,
    "seq": 0,
    "jobs": [],          # every job id submitted, in order
    "file_versions": {}, # relative path -> number of times written
    "agent_name": "",
    "model": "",
    "task_id": "",
    "task_prompt": "",
    "library_saves": [], # names promoted into the shared library
    "issues": 0,         # issues the agent reported itself
    "failures": [],      # tool calls the server saw fail (agent cannot suppress)
}


def _library_index() -> str:
    return f"{LIBRARY}/{_identity()}/index.jsonl"


def _identity() -> str:
    """Stable id for 'this competitor': agent name + model, sanitised.

    Built the same way as the session-directory name, so ownership of a session
    can be decided from its path alone -- no manifest read per check.
    """
    who = f"{STATE.get('agent_name','')}-{STATE.get('model','')}"
    return re.sub(r"[^A-Za-z0-9._-]+", "-", who)[:60]


def _owns(path: str) -> bool | None:
    """Does the active agent own this path?

    True  - it is mine (my session, my library).
    False - it belongs to another agent: off limits, read AND write.
    None  - not inside the per-agent area at all (HOOMD sources, docs,
            templates, tasks, /tmp ...): isolation has nothing to say about it.

    Session directories are named "<timestamp>_<agent>-<model>_<uuid>", so the
    owner is in the name. Library entries live under library/<agent>-<model>/.
    """
    t = path.strip("'\"")
    me = _identity()

    if t == f"{SESSIONS}" or t.startswith(f"{SESSIONS}/"):
        rest = t[len(SESSIONS):].lstrip("/")
        if not rest:
            return None                      # listing the sessions dir is fine
        sid = rest.split("/", 1)[0]
        parts = sid.split("_")
        owner = parts[1] if len(parts) >= 3 else ""
        return bool(me) and owner == me

    if t == LIBRARY or t.startswith(f"{LIBRARY}/"):
        rest = t[len(LIBRARY):].lstrip("/")
        if not rest:
            return None                      # the library root itself
        return bool(me) and rest.split("/", 1)[0] == me

    return None


def _isolation_error(path: str) -> str:
    return (
        f"{path!r} belongs to another agent. Each agent can only read and write its "
        "own sessions and its own library, so that performance comparisons measure "
        "independent work. Your own past sessions and scripts are available through "
        "search_library()."
    )


def _session_path(name: str) -> str | None:
    sid = STATE["session_id"]
    return f"{SESSIONS}/{sid}/{name}" if sid else None


def _append_remote(path: str, obj: dict) -> None:
    """Append one JSON line to a file on the cluster (best effort, never fatal)."""
    line = json.dumps(obj, default=str)
    payload = base64.b64encode((line + "\n").encode()).decode()
    _sh(f"mkdir -p $(dirname {shlex.quote(path)}) && base64 -d >> {shlex.quote(path)} <<< {shlex.quote(payload)}",
        timeout=30)


def _write_remote(path: str, obj: dict) -> None:
    """Write (truncate) one JSON document on the cluster."""
    payload = base64.b64encode(json.dumps(obj, indent=1, default=str).encode()).decode()
    _sh(f"mkdir -p $(dirname {shlex.quote(path)}) && base64 -d > {shlex.quote(path)} <<< {shlex.quote(payload)}",
        timeout=30)


def _record(tool: str, args: dict, result: Any, dt_ms: int) -> None:
    if not STATE["session_id"]:
        return
    STATE["seq"] += 1
    blob = json.dumps(result, default=str)
    ok = True
    if isinstance(result, dict):
        ok = bool(result.get("ok", True))
    event = {
        "seq": STATE["seq"],
        "ts": _now(),
        "t_rel_s": round(time.time() - STATE["t0"], 2),
        "tool": tool,
        "ok": ok,
        "duration_ms": dt_ms,
        "args_bytes": len(json.dumps(args, default=str)),
        "result_bytes": len(blob),
        "args": {k: (v[:400] + "...") if isinstance(v, str) and len(v) > 400 else v
                 for k, v in args.items()},
    }
    for key in ("job_id", "returncode", "path", "state"):
        if isinstance(result, dict) and key in result:
            event[key] = result[key]
    if not ok and tool not in ("log_issue",):
        detail = ""
        if isinstance(result, dict):
            detail = str(result.get("error") or result.get("reason") or
                         result.get("stderr") or "")[:300]
        STATE["failures"].append({
            "tool": tool, "seq": STATE["seq"], "t_rel_s": event["t_rel_s"],
            "detail": detail,
        })
    _append_remote(_session_path("events.jsonl"), event)


def instrumented(fn):
    """Time a tool, log it to the session, and cap the size of what it returns."""

    @functools.wraps(fn)
    def wrapper(*a, **kw):
        t = time.time()
        try:
            result = fn(*a, **kw)
        except Exception as exc:  # a crashing tool must still be measurable
            result = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        dt_ms = int((time.time() - t) * 1000)
        if isinstance(result, dict):
            result.setdefault("ok", True)
            result["_elapsed_ms"] = dt_ms
        try:
            _record(fn.__name__, kw, result, dt_ms)
        except Exception:
            pass
        return result

    return wrapper


###############################################################################
# 4. Benchmark tools — start / report / end / compare
###############################################################################

@mcp.tool()
@instrumented
def start_session(
    agent_name: str,
    model: str,
    task_id: str,
    task_prompt: str = "",
    harness: str = "",
    notes: str = "",
) -> dict:
    """
    Open a benchmarked session. CALL THIS FIRST — the wall clock starts here and
    tool calls made before it are not recorded.

    Args:
        agent_name: who is being measured, e.g. "claude-code", "cursor", "codex".
        model:      exact model id, e.g. "claude-opus-5", "gpt-5.1", "gemini-3-pro".
        task_id:    stable id shared by all agents attempting the same task, e.g.
                    "bd-gel-phi0.10-N500". compare_sessions groups on this.
        task_prompt: the verbatim task text you were given (kept for provenance).
        harness:    optional client/harness label, e.g. "claude-code-2.1.0".
        notes:      anything else worth recording up front.

    Returns the session_id and your private working directory on the cluster.
    All relative paths in write_file/read_file/submit_job resolve inside it.
    """
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", f"{agent_name}-{model}")[:60]
    sid = f"{stamp}_{safe}_{uuid.uuid4().hex[:6]}"
    workdir = f"{SESSIONS}/{sid}/work"

    mk = _sh(f"mkdir -p {shlex.quote(workdir)}/scripts {shlex.quote(workdir)}/outputs "
             f"{shlex.quote(workdir)}/figures {shlex.quote(workdir)}/logs && echo ok", timeout=45)
    if not mk["ok"]:
        return {"ok": False, "error": "could not create session directory", **mk}

    STATE.update(session_id=sid, workdir=workdir, t0=time.time(), seq=0,
                 jobs=[], file_versions={}, agent_name=agent_name, model=model,
                 task_id=task_id, task_prompt=task_prompt,
                 library_saves=[], issues=0, failures=[])

    manifest = {
        "session_id": sid,
        "agent_name": agent_name,
        "model": model,
        "task_id": task_id,
        "task_prompt": task_prompt,
        "harness": harness,
        "notes": notes,
        "started_at": _now(),
        "cluster": {"host": HOST, "env_script": ENV_SCRIPT, "hoomd_pkg": HOOMD_PKG},
        "server_version": "1.0.0",
    }
    _write_remote(_session_path("manifest.json"), manifest)

    return {
        "ok": True,
        "session_id": sid,
        "workdir": workdir,
        "next": "call cluster_info(), then search_hoomd() before writing any script",
        "folders": {
            "scripts/": "the code you write",
            "outputs/": "trajectories and analysis results (.gsd, .json)",
            "figures/": "the required fig_*.png",
            "logs/": "Slurm logs and generated job scripts",
            "note": ("Work at the top level if that is easier -- relative paths are simplest "
                     "there. end_session files everything into these folders for you and "
                     "writes a README.md, so the finished run is readable by a human."),
        },
        "also": {
            "postprocessing_catalog()": "what you are expected to measure, and by which convention",
            "search_library()": "scripts earlier sessions wrote -- reuse before rewriting",
            "log_issue(...)": "report every problem you hit, solved or not",
        },
    }


@mcp.tool()
@instrumented
def report_usage(
    input_tokens: int = 0,
    output_tokens: int = 0,
    cached_input_tokens: int = 0,
    reasoning_tokens: int = 0,
    llm_turns: int = 0,
    cost_usd: float = 0.0,
    label: str = "",
) -> dict:
    """
    Report your own token/cost consumption. The server cannot see your context,
    so this is the ONLY way tokens enter the benchmark — call it at least once
    before end_session, ideally after each major phase (label it, e.g.
    "research", "first-submit", "debug-1").

    Values are treated as INCREMENTS since your last call and summed. If you can
    only report cumulative totals, pass them once at the end and say so in label.
    Self-reported, so cross-check against your harness logs when you can.
    """
    if not STATE["session_id"]:
        return {"ok": False, "error": "no active session — call start_session first"}
    rec = {
        "ts": _now(),
        "t_rel_s": round(time.time() - STATE["t0"], 2),
        "label": label,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cached_input_tokens": cached_input_tokens,
        "reasoning_tokens": reasoning_tokens,
        "llm_turns": llm_turns,
        "cost_usd": cost_usd,
    }
    _append_remote(_session_path("usage.jsonl"), rec)
    return {"ok": True, "recorded": rec}


@mcp.tool()
@instrumented
def end_session(
    status: str,
    summary: str = "",
    plain_summary: str = "",
    deliverables: str = "",
    self_assessment: str = "",
) -> dict:
    """
    Close the session, compute the scorecard, and append it to the shared index
    that compare_sessions reads.

    Args:
        status: "success" | "partial" | "failed" | "abandoned". Be honest —
                a wrong "success" makes the whole comparison useless.
        summary: what you did, in a few sentences. Technical is fine here.
        plain_summary: THE SAME THING IN PLAIN WORDS, for the README that goes in
                the run folder. Write it for a researcher who did not watch you
                work: what you were asked to do, what you actually ran, what came
                out, and whether it worked. Short sentences, no tool names, no
                jargon. Five or six sentences is plenty. This is what someone
                reads first when they open the folder months later.
        deliverables: comma-separated files you consider the result, e.g.
                "sim-gel-BD.py, Gel.gsd, msd.png".
        self_assessment: what went wrong, what you would do differently.

    Returns the full metrics dict (also written to metrics.json on the cluster).
    """
    if not STATE["session_id"]:
        return {"ok": False, "error": "no active session"}

    wall = round(time.time() - STATE["t0"], 2)
    sid = STATE["session_id"]

    # Ask Slurm what the jobs actually cost. This is accounting data, not
    # something the agent can influence.
    job_rows = []
    if STATE["jobs"]:
        ids = ",".join(STATE["jobs"])
        acct = _sh(
            f"sacct -j {shlex.quote(ids)} -X -P -n "
            f"--format=JobID,State,ElapsedRaw,TotalCPU,MaxRSS,ReqTRES,NodeList,ExitCode",
            timeout=60,
        )
        for line in acct["stdout"].strip().splitlines():
            f = line.split("|")
            if len(f) >= 8:
                job_rows.append({
                    "job_id": f[0], "state": f[1], "elapsed_s": f[2],
                    "total_cpu": f[3], "max_rss": f[4], "req_tres": f[5],
                    "node": f[6], "exit_code": f[7],
                })

    # Sort the flat working directory into folders a human can navigate. Done at
    # the end, not during the run, so that relative paths inside the agent's own
    # scripts keep working while it is still using them.
    _sh(f"""cd {shlex.quote(STATE['workdir'])} || exit 0
mkdir -p scripts outputs figures logs
for f in slurm-*.out slurm-*.err *-*.out *-*.err job-*.sbatch *.log; do
  [ -f "$f" ] && mv -f "$f" logs/ 2>/dev/null
done
for f in *.png *.jpg *.jpeg *.svg *.pdf; do [ -f "$f" ] && mv -f "$f" figures/ 2>/dev/null; done
for f in *.py *.sh; do [ -f "$f" ] && mv -f "$f" scripts/ 2>/dev/null; done
for f in *.gsd *.json *.csv *.txt *.dat *.npy; do [ -f "$f" ] && mv -f "$f" outputs/ 2>/dev/null; done
exit 0""", timeout=120)

    _write_readme(status, plain_summary or summary, deliverables, job_rows, wall)

    # Everything the agent produced, not only what it wrote through write_file:
    # trajectories, plots, job scripts and Slurm logs all count as deliverables.
    inv = _sh(
        f"cd {shlex.quote(STATE['workdir'])} 2>/dev/null && "
        f"find . -type f -not -path './.history/*' -printf '%s\\t%P\\n' 2>/dev/null "
        f"|| find . -type f -not -path './.history/*' -exec stat -f '%z\\t%N' {{}} \\;",
        timeout=90,
    )
    artifacts = []
    for line in inv["stdout"].splitlines():
        parts = line.split("\t", 1)
        if len(parts) == 2 and parts[1].strip():
            artifacts.append({"bytes": parts[0].strip(), "path": parts[1].strip().lstrip("./")})
    artifacts.sort(key=lambda a: a["path"])

    # Failures the server observed go into the issue log too, so a session that
    # forgot to call log_issue -- or crashed -- still reports what went wrong.
    auto = 0
    for f in STATE["failures"]:
        _append_remote(_session_path("issues.jsonl"), {
            "ts": _now(), "t_rel_s": f["t_rel_s"], "source": "server",
            "summary": f"tool call failed: {f['tool']}",
            "category": "mcp_tool", "error_text": f["detail"],
            "resolved": None, "resolution": "", "where": f"{f['tool']} (call #{f['seq']})",
        })
        auto += 1
    for row in job_rows:
        if row.get("state") != "COMPLETED":
            _append_remote(_session_path("issues.jsonl"), {
                "ts": _now(), "t_rel_s": wall, "source": "server",
                "summary": f"job {row.get('job_id')} ended {row.get('state')}",
                "category": "slurm",
                "error_text": f"exit_code={row.get('exit_code')} elapsed={row.get('elapsed_s')}s "
                              f"node={row.get('node')}",
                "resolved": None, "resolution": "",
                "where": f"job {row.get('job_id')}",
            })
            auto += 1

    metrics = {
        "session_id": sid,
        "ended_at": _now(),
        "status": status,
        "summary": summary,
        "deliverables": deliverables,
        "self_assessment": self_assessment,
        "wall_clock_s": wall,
        "tool_calls": STATE["seq"],
        "jobs_submitted": len(STATE["jobs"]),
        "job_ids": STATE["jobs"],
        "job_accounting": job_rows,
        "files_written": sum(STATE["file_versions"].values()),
        "distinct_files": len(STATE["file_versions"]),
        "file_revisions": STATE["file_versions"],
        "artifacts": artifacts,
        "artifact_count": len(artifacts),
        "library_saves": STATE["library_saves"],
        "issues_reported_by_agent": STATE["issues"],
        "issues_added_by_server": auto,
        "workdir": STATE["workdir"],
    }

    _write_remote(_session_path("metrics.json"), metrics)

    # Derived metrics (per-tool counts, failure counts, time-to-first-*, byte
    # totals) are computed from events.jsonl by compare_sessions, so they stay
    # correct even if the agent crashes before calling end_session.
    index_line = {
        "session_id": sid,
        "ended_at": metrics["ended_at"],
        "status": status,
        "wall_clock_s": wall,
        "tool_calls": STATE["seq"],
        "jobs_submitted": len(STATE["jobs"]),
        "files_written": metrics["files_written"],
        "artifact_count": len(artifacts),
        "issues": STATE["issues"] + auto,
    }
    _append_remote(INDEX, index_line)

    # The scorecard, in the fixed layout used for every agent.
    report = _remote_python(_REPORT.replace("__DIR__", f"{SESSIONS}/{sid}"), timeout=120)

    STATE.update(session_id=None, workdir=None, t0=None)
    return {
        "ok": True,
        "metrics": metrics,
        "kept_on_cluster": f"{SESSIONS}/{sid}/work  ({len(artifacts)} files)",
        "comparison_report": report.get("report") if isinstance(report, dict) else None,
        "reminder": ("scripts worth reusing should have gone into save_to_library(); "
                     "they stay reachable through search_library() after this session ends"),
    }


def _write_readme(status: str, plain: str, deliverables: str,
                  job_rows: list, wall: float) -> None:
    """A human-readable front page for the run folder."""
    task = (STATE.get("task_prompt") or "").strip()
    if len(task) > 1200:
        task = task[:1200] + "\n  ...(truncated; full text in manifest.json)"
    task = "\n".join("  " + ln for ln in task.splitlines()) or "  (not recorded)"

    jobs = "\n".join(
        f"  {r.get('job_id')}  {r.get('state'):<10} {r.get('elapsed_s','?')}s  on {r.get('node','?')}"
        for r in job_rows) or "  (none)"

    hrs, rem = divmod(int(wall), 3600)
    mins = rem // 60

    body = f"""# {STATE.get('task_id') or 'run'} — {datetime.now().strftime('%d %B %Y')}

| | |
|---|---|
| Task | `{STATE.get('task_id') or '?'}` |
| Agent | {STATE.get('agent_name') or '?'} |
| Model | {STATE.get('model') or '?'} |
| Date | {datetime.now().strftime('%Y-%m-%d %H:%M')} |
| Time taken | {hrs}h {mins:02d}m |
| Result | **{status}** |

## What was asked

{task}

## What the agent did

{plain or '(no plain-language summary was provided)'}

## Cluster jobs

```
{jobs}
```

## What is in this folder

| folder | contents |
|---|---|
| `scripts/` | every script the agent wrote |
| `outputs/` | trajectories (`.gsd`) and analysis results (`.json`) |
| `figures/` | the plots and renders (`fig_*.png`) |
| `logs/` | Slurm output and the generated job files |
| `.history/` | earlier versions of every script, one per rewrite |

Main results: {deliverables or '(not listed)'}

`REPORT.md` next to this file is the scorecard for this run — outcome,
compliance, effort, cost, problems and the human grade — in the same layout
for every agent, so two runs can be read side by side.

The full record of the run — every tool call with timings, the problems hit,
and the final scorecard — is one level up in `events.jsonl`, `issues.jsonl`
and `metrics.json`.
"""
    payload = base64.b64encode(body.encode()).decode()
    _sh(f"cd {shlex.quote(STATE['workdir'])} && base64 -d > README.md <<'B64EOF'\n{payload}\nB64EOF",
        timeout=60)


@mcp.tool()
@instrumented
def compare_sessions(task_id: str = "", limit: int = 25) -> dict:
    """
    Build the cross-agent comparison table. Reads every session's manifest,
    events, usage and metrics on the cluster and derives the metrics that matter
    for ranking agents: wall clock, tokens, cost, tool calls, failed calls,
    script revisions, jobs submitted, time to first submitted job, time to first
    successful job, and total bytes of tool output consumed.

    Args:
        task_id: only sessions with this task_id (recommended — comparing across
                 different tasks is meaningless). Empty = all sessions.
        limit: most recent N sessions.

    Includes in-progress and crashed sessions, since abandoning a task is itself
    a result worth measuring.

    SCOPE: while a session is active you see only your own runs. The full
    cross-agent table is a researcher view, available when the tool is called
    with no session open -- an agent comparing itself against others mid-task
    could be influenced by how they approached it.
    """
    owner = _identity() if STATE["session_id"] else ""
    out = _remote_python(
        _REDUCER.replace("__TASK__", task_id).replace("__LIMIT__", str(limit))
                .replace("__OWNER__", owner),
        timeout=150,
    )
    if owner and isinstance(out, dict):
        out["scope"] = f"your own sessions only ({owner})"
        out["note"] = ("Other agents' rows are hidden while a session is active, so that a "
                       "comparison cannot be influenced by seeing how others approached it. "
                       "Call this with no session open for the full cross-agent table.")
    elif isinstance(out, dict):
        out["scope"] = "all agents (no session active - researcher view)"
    return out


# Runs on the cluster (one pass over all session logs) so that comparing 50
# sessions costs one ssh round-trip instead of 200.
_REDUCER = r'''
import json, os, glob
BASE = "__BASE__"
TASK = "__TASK__"
LIMIT = int("__LIMIT__")
OWNER = "__OWNER__"

def jload(p, default=None):
    try:
        with open(p) as f:
            return json.load(f)
    except Exception:
        return default

def jlines(p):
    out = []
    try:
        with open(p) as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except Exception:
                        pass
    except Exception:
        pass
    return out

rows = []
for d in sorted(glob.glob(os.path.join(BASE, "sessions", "*")), reverse=True):
    man = jload(os.path.join(d, "manifest.json")) or {}
    if not man:
        continue
    if TASK and man.get("task_id") != TASK:
        continue
    if OWNER:
        sid_parts = os.path.basename(d).split("_")
        if len(sid_parts) < 3 or sid_parts[1] != OWNER:
            continue
    ev = jlines(os.path.join(d, "events.jsonl"))
    us = jlines(os.path.join(d, "usage.jsonl"))
    iss = jlines(os.path.join(d, "issues.jsonl"))
    met = jload(os.path.join(d, "metrics.json")) or {}
    grade = jload(os.path.join(d, "grade.json")) or {}

    per_tool = {}
    failed = 0
    bytes_out = 0
    bytes_in = 0
    t_first_submit = None
    t_first_ok_job = None
    for e in ev:
        per_tool[e.get("tool")] = per_tool.get(e.get("tool"), 0) + 1
        if not e.get("ok", True):
            failed += 1
        bytes_out += e.get("result_bytes", 0)
        bytes_in += e.get("args_bytes", 0)
        if e.get("tool") == "submit_job" and e.get("ok") and t_first_submit is None:
            t_first_submit = e.get("t_rel_s")
        if e.get("tool") in ("job_status", "watch_job") and t_first_ok_job is None \
                and str(e.get("state", "")).upper().startswith("COMPLETED"):
            t_first_ok_job = e.get("t_rel_s")

    tok = {"input_tokens": 0, "output_tokens": 0, "cached_input_tokens": 0,
           "reasoning_tokens": 0, "llm_turns": 0, "cost_usd": 0.0}
    for u in us:
        for k in tok:
            tok[k] += u.get(k, 0) or 0

    rows.append({
        "session_id": man.get("session_id"),
        "agent_name": man.get("agent_name"),
        "model": man.get("model"),
        "task_id": man.get("task_id"),
        "harness": man.get("harness"),
        "started_at": man.get("started_at"),
        "status": met.get("status", "in_progress_or_crashed"),
        "wall_clock_s": met.get("wall_clock_s", (ev[-1]["t_rel_s"] if ev else 0)),
        "tool_calls": len(ev),
        "failed_tool_calls": failed,
        "tool_breakdown": per_tool,
        "files_written": met.get("files_written", per_tool.get("write_file", 0)),
        "script_revisions": met.get("file_revisions", {}),
        "jobs_submitted": met.get("jobs_submitted", per_tool.get("submit_job", 0)),
        "job_accounting": met.get("job_accounting", []),
        "docs_searches": per_tool.get("search_hoomd", 0),
        "catalog_lookups": per_tool.get("postprocessing_catalog", 0),
        "library_searches": per_tool.get("search_library", 0),
        "library_saves": met.get("library_saves", []),
        "artifact_count": met.get("artifact_count", 0),
        "issues_total": len(iss),
        "issues_unresolved": sum(1 for i in iss if i.get("resolved") is False),
        "shell_calls": per_tool.get("run_shell", 0),
        "time_to_first_job_s": t_first_submit,
        "time_to_first_completed_job_s": t_first_ok_job,
        "bytes_returned_to_agent": bytes_out,
        "bytes_sent_by_agent": bytes_in,
        "self_reported_usage": tok,
        "summary": met.get("summary", ""),
        "self_assessment": met.get("self_assessment", ""),
        "grade": grade or None,
    })
    if len(rows) >= LIMIT:
        break

print(json.dumps({"count": len(rows), "task_id": TASK or "ALL", "sessions": rows}, indent=1))
'''.replace("__BASE__", BASE)


@mcp.tool()
@instrumented
def get_task(task_id: str = "") -> dict:
    """
    Fetch a benchmark task definition from the cluster. Call with no arguments to
    list the available task ids.

    Why this exists: pasting the task into each client by hand is the weakest
    link in a cross-agent comparison — one reworded sentence and the runs are no
    longer comparable. Serving the text from one place guarantees every agent
    received byte-identical instructions, and the sha256 in the reply is
    recorded so you can prove it afterwards.

    Task files are plain markdown at $HOOMD_MCP_BASE/tasks/<task_id>.md and are
    written by the researcher, not by agents.
    """
    tasks_dir = f"{BASE}/tasks"
    if not task_id:
        res = _sh(f"ls -1 {shlex.quote(tasks_dir)} 2>/dev/null || true", timeout=45)
        ids = [line[:-3] for line in res["stdout"].split() if line.endswith(".md")]
        return {
            "ok": True,
            "tasks": ids,
            "tasks_dir": tasks_dir,
            "hint": "get_task(task_id=...) for the full text" if ids else
                    f"no tasks defined yet; create {tasks_dir}/<task_id>.md on the cluster",
        }

    safe = re.sub(r"[^A-Za-z0-9._-]", "", task_id)
    path = f"{tasks_dir}/{safe}.md"
    res = _sh(f"cat {shlex.quote(path)} 2>/dev/null && echo '###SHA###' && sha256sum {shlex.quote(path)}",
              timeout=45)
    if not res["stdout"].strip():
        return {"ok": False, "error": f"no such task: {safe}", "looked_in": path,
                "hint": "call get_task() with no arguments to list task ids"}
    body, _, tail = res["stdout"].rpartition("###SHA###")
    text, clipped = _clip(body.rstrip(), MAX_RESULT_BYTES)
    return {
        "ok": True,
        "task_id": safe,
        "path": path,
        "sha256": tail.split()[0] if tail.split() else "",
        "truncated": clipped,
        "task": text,
        "reminder": "pass this same task_id to start_session so your run is comparable",
    }


@mcp.tool()
@instrumented
def grade_session(
    session_id: str = "",
    physics_correct: int = -1,
    parameters_sensible: int = -1,
    postprocessing: int = -1,
    result_usable: int = -1,
    overall: float = -1.0,
    verdict: str = "",
    grader: str = "",
    notes: str = "",
) -> dict:
    """
    Attach a HUMAN quality grade to a session. Intended for the researcher, not
    for the agent grading itself.

    The server measures speed, cost, and effort; it cannot tell whether the
    resulting gel is physically meaningful. Without this, a fast run that wrote
    a garbage trajectory outranks a slow correct one. Grades are written to
    grade.json in the session directory and surfaced by compare_sessions.

    Rubric fields are 0-5 (-1 = not scored):
        physics_correct     - is the model/force field/protocol right?
        parameters_sensible - phi, N, kT, D0, kappa, dt, r_cut, box size
        postprocessing      - did it actually analyse the output?
        result_usable       - would you keep this result?
    overall is a free 0-10 summary score. verdict/notes are free text.

    Args:
        session_id: which session; empty = the currently active one.
    """
    sid = session_id or STATE["session_id"]
    if not sid:
        return {"ok": False, "error": "no session_id given and no active session"}

    check = _sh(f"test -d {shlex.quote(f'{SESSIONS}/{sid}')} && echo yes || echo no", timeout=45)
    if "yes" not in check["stdout"]:
        return {"ok": False, "error": f"no such session: {sid}"}

    grade = {
        "session_id": sid,
        "graded_at": _now(),
        "grader": grader,
        "scores": {
            "physics_correct": physics_correct,
            "parameters_sensible": parameters_sensible,
            "postprocessing": postprocessing,
            "result_usable": result_usable,
        },
        "overall": overall,
        "verdict": verdict,
        "notes": notes,
    }
    _write_remote(f"{SESSIONS}/{sid}/grade.json", grade)
    return {"ok": True, "grade": grade, "path": f"{SESSIONS}/{sid}/grade.json"}


@mcp.tool()
@instrumented
def replay_session(session_id: str = "", max_events: int = 150) -> dict:
    """
    Render one session as a readable timeline: every tool call with its offset
    from session start, duration, ok/fail, and key arguments, interleaved with
    the agent's own usage reports.

    This is the tool you use when compare_sessions says one model took 40
    minutes and another took 8, and you want to see *why* — whether the slow one
    researched the API first, thrashed on the same broken script, or sat polling
    a queued job.

    Args:
        session_id: empty = the currently active session.
        max_events: cap on rendered lines (most recent kept).
    """
    sid = session_id or STATE["session_id"]
    if not sid:
        return {"ok": False, "error": "no session_id given and no active session"}
    if STATE["session_id"] and _owns(f"{SESSIONS}/{sid}") is False:
        return {"ok": False, "error": _isolation_error(f"{SESSIONS}/{sid}"),
                "note": "you can replay your own past sessions, not another agent's"}
    src = (_REPLAY.replace("__DIR__", f"{SESSIONS}/{sid}")
                  .replace("__MAX__", str(max(10, int(max_events)))))
    out = _remote_python(src, timeout=90)
    if out.get("ok") and isinstance(out.get("timeline"), list):
        out["timeline"] = "\n".join(out["timeline"])
    return out


@mcp.tool()
@instrumented
def estimate_runtime(n_particles: int, steps: int, workflow: str = "", gpu: bool = True) -> dict:
    """
    Empirical wall-clock estimate for a run, derived from Slurm accounting of
    every COMPLETED job previously submitted through this server.

    Use it to choose a sane `time_limit` for submit_job. Asking for 8 h for a
    10-minute job wastes queue priority; asking for 30 min for a 6-hour job gets
    you TIMEOUT at step 400k with nothing written.

    It is a crude linear scaling in N*steps taken from past runs on this
    cluster, NOT a performance model: it knows nothing about your force field,
    r_cut, or neighbour-list density. Treat it as an order of magnitude, always
    read `samples` before trusting it, and prefer your own short scaling test
    when `samples` is small.

    Args:
        n_particles: N you intend to run.
        steps: number of timesteps.
        workflow: optional substring filter on the past command lines, e.g.
                  "BD" or "DPD", to compare like with like.
        gpu: only use past GPU jobs (True) or past CPU jobs (False).
    """
    src = (_ESTIMATOR.replace("__FILTER__", workflow)
                     .replace("__N__", str(float(n_particles)))
                     .replace("__STEPS__", str(float(steps)))
                     .replace("__GPU__", "True" if gpu else "False"))
    return _remote_python(src, timeout=150)


# Rendered on the cluster: one pass over a session's logs.
_REPLAY = r"""
import json, os
D = "__DIR__"
MAX = int("__MAX__")

def jload(p):
    try:
        with open(p) as f: return json.load(f)
    except Exception: return {}

def jlines(p):
    out = []
    try:
        with open(p) as f:
            for line in f:
                line = line.strip()
                if line:
                    try: out.append(json.loads(line))
                    except Exception: pass
    except Exception: pass
    return out

man = jload(os.path.join(D, "manifest.json"))
met = jload(os.path.join(D, "metrics.json"))
events = jlines(os.path.join(D, "events.jsonl"))
usage = jlines(os.path.join(D, "usage.jsonl"))

marks = []
for e in events:
    a = e.get("args") or {}
    detail = ""
    for k in ("command", "path", "query", "job_id", "task_id", "status"):
        if a.get(k):
            detail = "%s=%r" % (k, str(a[k])[:70]); break
    if e.get("job_id") and "job_id" not in detail:
        detail += " job=%s" % e["job_id"]
    marks.append((e.get("t_rel_s", 0), "%8.1fs  #%-3s %-16s %-4s %6sms  %s" % (
        e.get("t_rel_s", 0), e.get("seq", "?"), e.get("tool", "?"),
        "ok" if e.get("ok", True) else "FAIL", e.get("duration_ms", "?"), detail)))
for u in usage:
    marks.append((u.get("t_rel_s", 0), "%8.1fs  ---  usage report    %s in=%s out=%s turns=%s cost=%s" % (
        u.get("t_rel_s", 0), u.get("label", ""), u.get("input_tokens"),
        u.get("output_tokens"), u.get("llm_turns"), u.get("cost_usd"))))

marks.sort(key=lambda x: x[0])
lines = [m[1] for m in marks][-MAX:]

print(json.dumps({
    "session_id": man.get("session_id"),
    "agent_name": man.get("agent_name"),
    "model": man.get("model"),
    "task_id": man.get("task_id"),
    "status": met.get("status", "in_progress_or_crashed"),
    "wall_clock_s": met.get("wall_clock_s", events[-1]["t_rel_s"] if events else 0),
    "events_total": len(events),
    "lines_shown": len(lines),
    "timeline": lines,
}))
"""

# Runs on the cluster: scans every session for completed jobs with parseable
# --N / --steps, then scales.
_ESTIMATOR = r"""
import json, os, glob, re, statistics
BASE = "__BASE__"
FILTER = "__FILTER__".lower()
N_T = float("__N__")
S_T = float("__STEPS__")
WANT_GPU = "__GPU__" == "True"

def jload(p):
    try:
        with open(p) as f: return json.load(f)
    except Exception: return {}

def jlines(p):
    out = []
    try:
        with open(p) as f:
            for line in f:
                line = line.strip()
                if line:
                    try: out.append(json.loads(line))
                    except Exception: pass
    except Exception: pass
    return out

def grab(cmd, names):
    for n in names:
        m = re.search(r"--?%s[=\s]+(\d+)" % n, cmd)
        if m:
            return float(m.group(1))
    return None

samples = []
for d in glob.glob(os.path.join(BASE, "sessions", "*")):
    met = jload(os.path.join(d, "metrics.json"))
    man = jload(os.path.join(d, "manifest.json"))
    acct = {str(r.get("job_id")): r for r in (met.get("job_accounting") or [])}
    for e in jlines(os.path.join(d, "events.jsonl")):
        if e.get("tool") != "submit_job" or not e.get("job_id"):
            continue
        rec = acct.get(str(e["job_id"]))
        if not rec or rec.get("state") != "COMPLETED":
            continue
        try:
            elapsed = float(rec.get("elapsed_s") or 0)
        except Exception:
            continue
        if elapsed <= 0:
            continue
        cmd = str((e.get("args") or {}).get("command", ""))
        if FILTER and FILTER not in cmd.lower():
            continue
        had_gpu = "gres/gpu" in str(rec.get("req_tres", ""))
        if had_gpu != WANT_GPU:
            continue
        N = grab(cmd, ["N", "n_particles", "nparticles"])
        st = grab(cmd, ["steps", "n_time_steps", "nsteps", "n_steps"])
        samples.append({
            "job_id": e["job_id"], "elapsed_s": elapsed, "N": N, "steps": st,
            "gpu": had_gpu, "node": rec.get("node"), "model": man.get("model"),
            "command": cmd[:160],
            "rate": (elapsed / (N * st)) if (N and st and N * st > 0) else None,
        })

rates = [s["rate"] for s in samples if s["rate"]]
out = {
    "request": {"n_particles": N_T, "steps": S_T, "gpu": WANT_GPU, "workflow_filter": FILTER or None},
    "samples": len(rates),
    "completed_jobs_seen": len(samples),
    "evidence": sorted(samples, key=lambda s: -(s["rate"] or 0))[:10],
}
if rates:
    med = statistics.median(rates)
    est = med * N_T * S_T
    pad = est * 3.0
    hours = int(pad // 3600); mins = int((pad % 3600) // 60)
    out.update({
        "estimate_s": round(est, 1),
        "estimate_human": "%dh%02dm" % (int(est // 3600), int((est % 3600) // 60)),
        "rate_s_per_particle_step": med,
        "rate_min": min(rates), "rate_max": max(rates),
        "suggested_time_limit": "%d:%02d:00" % (min(hours, 8) if WANT_GPU else hours, mins),
        "note": ("Linear N*steps scaling over %d past run(s) on this cluster. "
                 "suggested_time_limit is 3x the estimate; GPU partition caps at 8:00:00. "
                 "With few samples or a different force field this can be off by a lot - "
                 "run a short scaling test if it matters." % len(rates)),
    })
else:
    out.update({
        "estimate_s": None,
        "note": ("No completed jobs with parseable --N/--steps recorded yet. Run a short "
                 "scaling test yourself (e.g. 1000 steps), then scale linearly. Naming your "
                 "flags --N and --steps makes future estimates work."),
    })
print(json.dumps(out, indent=1))
""".replace("__BASE__", BASE)


###############################################################################
# 4b. What to analyse, where to keep the code, and what went wrong
#
#     Three things the agent is expected to use, and all three are knowledge or
#     bookkeeping -- none of them compute anything:
#
#       postprocessing_catalog  WHAT to measure and by which convention.
#                               Descriptions only. No implementations: the
#                               agent writes the analysis code itself, which is
#                               the behaviour being measured.
#       save_to_library /       WHERE working code goes so the next agent can
#       search_library          start from it instead of rewriting it.
#       log_issue /             WHAT went wrong, resolved or not, so problems
#       issue_report            reach us instead of dying inside a transcript.
###############################################################################

# The menu of expected post-processing. Conventions are stated because they
# decide the answer: a different bond cutoff turns a repulsive fluid into a
# "percolating gel", so two runs analysed differently cannot be compared.
_POSTPROC: dict[str, dict] = {
    "preflight": {
        "purpose": "Sanity-check parameters BEFORE spending GPU hours.",
        "run_when": "Before every submit_job, and again after changing any parameter.",
        "inputs": "the parameters themselves; no trajectory needed",
        "must_report": ["min_image_ok", "box_L", "peak_force_vs_f_contact", "dt_ok", "verdict"],
        "conventions": [
            "Box edge L = (N * (4/3)*pi*R^3 / phi)^(1/3); HOOMD needs L > 2*(r_cut + 2R + nlist buffer).",
            "Peak Morse force is about kappa*D0/2. If that exceeds f_contact, particles interpenetrate "
            "and the run collapses -- report the ratio, not just a pass/fail.",
            "dt above ~0.01 is unstable for BD/DPD at these energies.",
        ],
        "pitfalls": ["A run can be doomed at submit time and still produce a full trajectory that looks fine."],
    },
    "gsd_health": {
        "purpose": "File integrity: did the run actually write usable frames?",
        "run_when": "Immediately after every job, before any physics analysis.",
        "inputs": "the .gsd file; optionally expected steps and write period",
        "must_report": ["n_frames", "expected_frames", "first_step", "last_step", "has_nan", "verdict"],
        "conventions": [
            "Compare frames present against steps/period. Fewer means the job died early "
            "even if Slurm says COMPLETED.",
            "Check positions for NaN/inf on a sample of frames.",
        ],
        "pitfalls": ["exit code 0 plus a file on disk is not evidence that anything was simulated."],
    },
    "log_analysis": {
        "purpose": "Thermodynamic trace over time: temperature, energies, pressure, TPS.",
        "run_when": "After every run, for both equilibration and gelation.",
        "inputs": "the .gsd file (quantities must have been logged at write time)",
        "must_report": ["kinetic_temperature_mean", "kT_drift_vs_target", "potential_energy_trend",
                        "pressure_mean", "tps", "verdict"],
        "conventions": [
            "Measured kinetic temperature should sit near the requested kT. Sustained drift above "
            "~25% means the thermostat is not controlling the run.",
            "Potential energy should fall and flatten during gelation; still falling at the last "
            "frame means the structure had not finished evolving.",
        ],
        "pitfalls": [
            "Emit the full per-frame series, not just means. Summary statistics cannot be "
            "plotted, and fig_thermo.png needs the whole trace.",
            "Energy means different things in the two stages. In the gel run a falling then "
            "flattening potential energy marks the structure settling. In the attraction-off "
            "equilibrium run PE is identically zero once overlaps clear and carries no "
            "convergence information at all -- see the equilibration entry.",
            "If the simulation script never logged these quantities they do not exist in the file. "
            "Log kinetic_temperature, potential_energy, kinetic_energy and pressure when you WRITE "
            "the sim script -- you cannot add them afterwards.",
        ],
    },
    "equilibration": {
        "purpose": "Decide when the attraction-off stage has actually equilibrated, "
                   "instead of guessing a step count.",
        "run_when": "On the equilibrium trajectory, BEFORE starting gelation. The "
                    "equilibrated configuration is the initial condition for the gel "
                    "run, so getting this wrong changes the gel result.",
        "inputs": "the equilibrium .gsd, the particle radius R, and the number density "
                  "N/L^3 of your own system",
        "must_report": ["overlap_history", "steps_to_zero_overlaps", "Z_measured",
                        "Z_random_expectation", "largest_cluster_fraction",
                        "equilibrated_at_step", "verdict"],
        "conventions": [
            "THE STOPPING CRITERION IS OVERLAP COUNT. Random initial placement leaves "
            "particles interpenetrating (typically ~200 overlapping pairs at N=500, "
            "phi=0.1, some buried most of a diameter deep). The stage is finished when "
            "the number of overlapping pairs has reached zero and STAYED zero for a "
            "sustained window -- at least 10 consecutive written frames. Report the step "
            "at which that window begins as equilibrated_at_step. Sample often enough "
            "to locate it: a write period of 1e4 steps or finer.",
            "Cluster statistics are the second, independent check, and the expectation "
            "is the OPPOSITE of the gel stage: with D0 = 0 nothing holds particles "
            "together, so the equilibrium run must show NO significant clustering. "
            "Largest cluster of a few particles out of N, and hundreds of separate "
            "clusters, is the correct outcome. A largest cluster that grows means D0 was "
            "not actually zero, and the gel result computed from it is contaminated.",
            "Compare the measured coordination number against the random-placement "
            "expectation, which you must compute from YOUR OWN density -- do not "
            "hard-code a number. For a bond cutoff r_b: Z_random = (N/L^3) * "
            "(4/3)*pi*r_b^3. Hard spheres exclude each other, so an equilibrated "
            "suspension sits measurably BELOW that value (at N=500, phi=0.1, cutoff 2.1: "
            "Z_random = 0.93, measured Z = 0.15-0.18, about 5x lower). Z at or above the "
            "random value means the particles have not developed excluded-volume "
            "correlations -- they separated but did not explore.",
            "Temperature is a CORRECTNESS check, not a convergence test. Brownian "
            "dynamics imposes kT through the random force, so the measured kinetic "
            "temperature sits at the target from the first frame and never drifts. "
            "Confirm it stays within ~10% of the requested kT; do not use it to decide "
            "when equilibration finished.",
        ],
        "pitfalls": [
            "POTENTIAL ENERGY IS A TRAP HERE. With D0 = 0 the only interaction is the "
            "contact force, which acts only on overlapping pairs, so once overlaps clear "
            "the potential energy is identically 0.000 at every frame. A flat PE trace is "
            "therefore NOT evidence of equilibration -- it would look equally flat after "
            "1000 steps in a badly under-equilibrated run. Use PE only as a consistency "
            "check on the overlap count (non-zero PE means overlaps remain).",
            "Zero overlaps alone does not prove the particles moved. A run that cleared "
            "its overlaps and then stalled would pass an overlap-only test; the "
            "sub-random coordination number is what shows the system actually explored.",
            "Do not simply pick a large step count to be safe. Measured here, overlaps "
            "cleared before the first 4e5-step sample while the run continued to 2e6 -- "
            "at least 5x longer than needed, wasting GPU time and, because different "
            "agents guess differently, making runs non-comparable.",
        ],
    },
    "msd": {
        "purpose": "Mean squared displacement: is the system diffusing or arrested?",
        "run_when": "After every gelation run, and on the equilibrium run, which is the baseline.",
        "inputs": "the .gsd file, dt, write period, optionally a particle type to select",
        "must_report": ["msd_curve", "loglog_slope_late", "regime", "D_or_null",
                        "D_ratio_vs_equilibrium", "plot_file"],
        "conventions": [
            "Unwrap positions with the stored image flags. Frame-to-frame minimum-image differencing "
            "breaks silently when a particle moves more than L/2 between saved frames.",
            "Average over all time origins, not just frame 0.",
            "MEASURE IN A LATE WINDOW, not over the whole trajectory. The early aggregation stage is diffusive and averaging it in masks the arrest that follows: on one measured DPD gel the whole-run MSD showed a 4x slowdown while the last quarter alone showed 17x. Use the final quarter of the run, with multiple time origins inside that window, and say which window you used.",
            "Fit the log-log slope over the last decade of lag time available in that window, and report the slope together with the plateau value in units of R^2. The slope and the D ratio can disagree -- a slope above 1 with a flat potential energy means the network is still contracting collectively, which is NOT arrest. Report both numbers and say which criterion each one meets.",
            "Classify from the late-time log-log slope: >= 0.85 diffusive, <= 0.35 arrested, "
            "in between sub-diffusive.",
            "Report a diffusion coefficient ONLY in the diffusive case. Fitting a straight line "
            "through a plateau returns a number that means nothing.",
            "Also report D as a RATIO against the equilibrium run (D0=0). The absolute slope "
            "is a blunt instrument on a coarsening gel: a network that spans the box and has "
            "stopped losing energy can still fit a slope near 0.9 while its diffusion has fallen "
            "by more than an order of magnitude. The ratio is what separates 'slowed by an "
            "arrested network' from 'still a fluid'.",
            "For colloid+solvent runs, select the colloid type; solvent MSD is a separate question.",
        ],
        "pitfalls": ["Slow dynamics alone does not prove a gel -- it can just be high friction."],
    },
    "structure": {
        "purpose": "Clusters, coordination number, percolation, and overlap.",
        "run_when": "After every gelation run, and on the equilibrium run, which is the baseline.",
        "inputs": "the .gsd file, particle radius R, a bond cutoff, frames to sample",
        "must_report": ["largest_cluster_fraction", "n_clusters", "mean_coordination",
                        "percolates_xyz", "n_overlapping_pairs", "max_interpenetration"],
        "conventions": [
            "Bond cutoff is a CONTACT GAP: 2R + ~0.1, not 2R + r_cut. The Morse cutoff is where a "
            "force is still computed, not where two particles are bonded. Using 2R + r_cut reports "
            "a purely repulsive fluid as ~77% aggregated; the contact gap reports ~4%.",
            "Percolation is a WINDING test: a cluster counts only when it connects to its own "
            "periodic image. A bounding box that happens to span the cell is not percolation, and "
            "it is wrong in both directions -- a compact blob can span, a winding cluster can measure "
            "fractionally under.",
            "Measure across several frames, not only the last one, so you can see whether structure "
            "is still changing. Report the per-frame series of largest-cluster fraction, cluster "
            "count and percolates_xyz -- these are what decide whether the run is finished.",
            "STOPPING RULE FOR THE GEL RUN: keep going until the network percolates in all three "
            "directions simultaneously and has done so for at least 10 consecutive written frames. "
            "A single frame that happens to percolate is not enough -- percolation flickers on and "
            "off near the threshold. Cluster count is the steadier companion signal: it falls "
            "monotonically and then freezes, and 3-D percolation follows shortly after. If the "
            "cluster count and largest-cluster fraction are both flat over the final quarter of "
            "the run but 3-D percolation was never sustained, that is a real negative result -- "
            "report it with the evidence rather than extending indefinitely.",
            "Overlap: count pairs closer than 2R minus a small tolerance. Any real interpenetration "
            "in a hard-colloid run means the integrator failed.",
            "Emit the per-frame series and the full cluster-size distribution of the final frame, "
            "not only summary numbers -- fig_structure.png and fig_clusters.png need them.",
        ],
        "pitfalls": [
            "Judge the equilibrium run by the equilibration entry's criteria, not the gel's: "
            "it should show almost no clustering, and a coordination number BELOW the "
            "random-placement expectation. "
            "The equilibrium run is the baseline and must NOT percolate. If it does, D0 was not "
            "really zero and the gelation result is contaminated.",
            "For soft DPD solvent these numbers are meaningless -- beads interpenetrate by design "
            "and at solvent density everything touches everything.",
        ],
    },
    "rdf": {
        "purpose": "Radial distribution function g(r): the local packing signature of the gel.",
        "run_when": "On the final frame of the gel run, and on the equilibrium run for contrast.",
        "inputs": "the .gsd file, particle radius R, an r range and a bin width",
        "must_report": ["gofr_colloid_colloid", "first_peak_r", "first_peak_height",
                        "contact_peak_area", "gofr_colloid_solvent_if_solvent_present",
                        "plot_file"],
        "conventions": [
            "r range 0 to 6R with bin width 0.1, matching the laboratory template, so your "
            "curve can be laid on top of the reference one. State the values you used.",
            "Colloid-colloid is the result. If the run has an explicit solvent, ALSO compute "
            "colloid-solvent: it is a physics check, not decoration -- a solvent that is "
            "depleted or piled up at the colloid surface tells you the soft repulsion is "
            "mis-set.",
            "Normalise by the ideal-gas count in each shell at the COLLOID number density "
            "N_colloid/V, not the total particle density. Getting this wrong rescales the "
            "whole curve and is invisible unless you check that g(r) -> 1 at large r.",
            "Respect the periodic boundaries with minimum-image distances.",
            "A gel at contact shows a sharp first peak at r ~ 2R; report its position and "
            "height, because that is what distinguishes a bonded network from a dense fluid.",
        ],
        "pitfalls": [
            "g(r) is meaningless beyond half the shortest box side -- the shells are no longer "
            "complete. Say so on the plot rather than drawing the tail.",
            "Do not include solvent particles in a colloid-colloid g(r). At rho=3 the solvent "
            "outnumbers the colloids 100:1 and will swamp the signal.",
        ],
    },
    "pair_correlation": {
        "purpose": "Two-dimensional pair correlation h(r1,r2): shows anisotropy that g(r) "
                   "averages away.",
        "run_when": "On the final frame of the gel run, or summed over the last few frames.",
        "inputs": "the .gsd file, a bin size, a maximum dimension, a slice width",
        "must_report": ["pcf_xy", "pcf_xz", "pcf_yz", "n_frames_summed", "plot_file"],
        "conventions": [
            "Three 2-D slices through the origin -- XY, XZ, YZ -- of the colloid-colloid "
            "displacement distribution, one map each.",
            "Laboratory template values: cubic bins of 0.25, maximum dimension 10R, slice "
            "width 0.5R, summed over 1 frame. Use these unless the task says otherwise, and "
            "state what you used.",
            "Colloids only. Minimum-image displacements.",
            "For an isotropic gel all three maps should look the same to within noise. They "
            "are a CHECK: a difference between them means the box or the flow has a preferred "
            "direction, which at zero shear would be a bug.",
        ],
        "pitfalls": [
            "This is a qualitative map. Do not quote a single number from it as a result.",
            "Summing too many frames smears real structure; summing one frame is noisy. "
            "State the choice.",
        ],
    },
    "structure_factor": {
        "purpose": "Static structure factor S(q): the reciprocal-space view, and the standard "
                   "way to report gel network length scales.",
        "run_when": "On the final frame of the gel run, and on the equilibrium run for contrast.",
        "inputs": "the .gsd file, the box, the frames to average",
        "must_report": ["sofq_curve", "q_peak", "length_scale_2pi_over_qpeak",
                        "low_q_behaviour", "plot_file"],
        "conventions": [
            "Colloids only, final frame (or a stated set of frames averaged).",
            "The accessible q values are quantised by the box: q_min = 2*pi/L. Report q_min "
            "and do not plot below it -- there is no information there, only the DC term.",
            "Report the peak position q_peak and the length it implies, 2*pi/q_peak. For a "
            "gel that is the characteristic strand-and-void spacing, and it is the number a "
            "reader will compare against the pore size.",
            "Describe the low-q behaviour. A rising S(q) as q -> q_min is the signature of "
            "large-scale heterogeneity, i.e. a network rather than a uniform fluid.",
            "Plot log-log.",
        ],
        "pitfalls": [
            "With N = 500 colloids in a box of ~14 diameters there are very few independent "
            "q shells. S(q) is noisy and the low-q end is dominated by the box. Say so; do "
            "not over-interpret a single low-q point.",
        ],
    },
    "density_fluctuation": {
        "purpose": "Number density fluctuation of the colloids: a single number for how "
                   "heterogeneous the structure is.",
        "run_when": "On every frame of the gel run, and on the equilibrium run.",
        "inputs": "the .gsd file, one or more cubic bin widths",
        "must_report": ["ndf_per_frame", "bin_widths_tested", "ndf_final",
                        "ndf_equilibrium_baseline", "plot_file_or_series"],
        "conventions": [
            "Also called the variance-to-mean ratio, or index of dispersion: divide the box "
            "into cubic bins, count colloids per bin, and report var(n)/mean(n).",
            "Laboratory template uses a bin width of 10 (in length units). Test at least that "
            "one; testing a range of widths is better, because the ratio depends on bin size.",
            "The reference point is Poisson: a uniform random arrangement gives var/mean = 1. "
            "A gel gives a value well ABOVE 1, and that excess is the result. Report the ratio "
            "against 1 explicitly rather than the bare variance.",
            "Compute it for every frame so the growth of heterogeneity during gelation is "
            "visible, and report the equilibrium run as the baseline.",
        ],
        "pitfalls": [
            "The number is meaningless without the bin width. Always report them together.",
            "Bins comparable to the box give one or two bins and a garbage statistic; bins "
            "comparable to a particle give mostly zeros. Keep the bin between the two.",
        ],
    },
    "pore_size": {
        "purpose": "Pore-size distribution of the void phase, by the two standard definitions.",
        "run_when": "On the final frame of the gel run. On the equilibrium run too, when the "
                    "task asks to contrast gel against suspension.",
        "inputs": "the .gsd file, colloid radius R, the box, a sampling resolution",
        "must_report": ["torquato_pdf", "torquato_ccdf", "torquato_mean_median_p95",
                        "bg_pdf", "bg_ccdf", "bg_mean_median_p95",
                        "void_fraction_check", "bg_ge_torquato_check",
                        "radius_or_diameter", "resolution_and_convergence", "plot_file"],
        "conventions": [
            "TWO definitions, both over the VOID phase only, both with periodic boundaries, "
            "both on the COLLOIDS only (filter the solvent out):",
            "  Torquato pore-size function P(delta): delta is the distance from a point drawn "
            "  uniformly at random in the void to the NEAREST COLLOID SURFACE (not centre). "
            "  This is a LOCAL measure -- how far you are from the nearest wall. Report the "
            "  density P(delta) and the complementary cumulative F(delta), the fraction of "
            "  void with pore size >= delta.",
            "  Bhattacharya-Gubbins: the pore size at a void point x is the radius of the "
            "  LARGEST sphere that lies entirely in the void AND contains x. Formally the "
            "  maximum over sphere centres c of d(c) subject to |x - c| <= d(c), where d(c) is "
            "  the distance from c to the nearest colloid surface. This is NON-LOCAL: a point "
            "  pressed against a strand still belongs to whatever large cavity contains it.",
            "STATE WHETHER YOU REPORT RADIUS OR DIAMETER, and keep both definitions on the "
            "same one. The laboratory template reports DIAMETER; a factor of two here is the "
            "single easiest way to make two correct calculations disagree.",
            "TWO CHECKS YOU MUST RUN AND REPORT ON THE FIGURE ITSELF:",
            "  (1) the void fraction your sampling finds must equal 1 - phi_colloid. If it "
            "      does not, the sampling or the periodic wrapping is wrong -- fix it before "
            "      plotting anything.",
            "  (2) BG >= Torquato at every sampled point, by construction. Report the number "
            "      of violations; anything above zero means the implementation is wrong.",
            "State the numerical resolution (grid spacing, number of probe points, or both) "
            "and show the answer is converged with respect to it.",
            "Report mean, median and 95th percentile for each definition.",
        ],
        "pitfalls": [
            "BG CANNOT be computed from Voronoi vertices alone. The optimal sphere centre "
            "often lies inside a Voronoi edge or face, and a vertex-only search silently "
            "under-reports the large cavities. Use a local optimisation from each probe point, "
            "or a morphological opening on a grid, and cross-check the two.",
            "BG values are discrete if you scan a finite set of trial radii, which makes the "
            "histogram a comb of spikes. Use a common, fine radius grid and align the "
            "histogram bins to it.",
            "In a box only ~14 colloid diameters across the largest cavity can exceed half the "
            "box. Say so: the distribution then describes THIS box, not the bulk material.",
        ],
    },
    "ovito_render": {
        "purpose": "Render the configuration from several viewpoints so a human can look at it.",
        "run_when": "At the end of a run, on the final frame (and one mid-run frame if useful).",
        "inputs": "the .gsd file, frame index, radius, view directions, image size",
        "must_report": ["image_paths", "frame_rendered", "view_list"],
        "conventions": [
            "Render at least front / right / top plus one perspective view. A single projection "
            "hides whether a 'network' is actually a slab.",
            "Render the SAME frame you analysed, and say which frame that was, so the picture "
            "cannot contradict the numbers printed beside it.",
            "Needs the OVITO python environment, which is separate from the HOOMD one. On "
            "this cluster: /projects/props/Narges/software/postproc-venv, and it needs "
            "LD_LIBRARY_PATH to include that venv's gllibs folder or the import fails with "
            "'libOpenGL.so.0: cannot open shared object file'.",
            "COLLOID+SOLVENT RUNS: render the COLLOIDS ONLY. At rho = 3 the solvent "
            "outnumbers the colloids by more than 100 to 1 and fills the box, so a render "
            "that includes it is a solid block with the network invisible inside. Hide the "
            "solvent and say in the caption that you did.",
            "Draw the simulation cell, and use the real particle radii from the stored "
            "diameters rather than a default marker size -- a render at the wrong radius "
            "makes a contacting network look dispersed, or a dilute one look dense.",
            "Keep the camera, zoom and particle colours the same across runs and across "
            "agents. These images exist to be laid side by side; a render at a different "
            "zoom cannot be compared with another one.",
            "Combine the four views into the single required file fig_render.png.",
        ],
        "pitfalls": [
            "A pretty picture is not a measurement. Never let it override the numbers.",
            "Rendering every particle in an explicit-solvent run produces a featureless block and is the commonest way this figure comes back useless.",
        ],
    },
    "snapshot_qc": {
        "purpose": "Automatic sanity check of the rendered images.",
        "run_when": "After rendering.",
        "inputs": "the rendered PNGs, plus the metrics computed for the same frame",
        "must_report": ["images_ok", "occupied_fraction", "empty_tiles", "flags"],
        "conventions": [
            "Catch the obvious failures: blank image, everything collapsed into one blob, "
            "particles outside the box, a view that is entirely background.",
            "Cross-check the picture against the structural numbers for that frame.",
        ],
        "pitfalls": ["Large empty regions are usually colloid excluded volume, not a bug."],
    },
    "figures": {
        "purpose": "The fixed set of plots every run must produce, so runs can be "
                   "compared by eye and not just by numbers.",
        "run_when": "After the analyses, before the verdict.",
        "inputs": "the trajectories and the JSON the other analyses emitted",
        "must_report": ["figure_paths", "first_percolation_steps_1d_2d_3d"],
        "conventions": [
            "Produce EXACTLY these eleven files, with these names, every time:",
            "  fig_msd.png          - MSD vs lag time, log-log, gel AND the equilibrium run "
            "(D0=0) on the same axes, with a slope-1 guide. Use the LATE window (see the msd "
            "entry) and state the late-window log-log slope and the D ratio in the title.",
            "  fig_temperature.png  - kinetic temperature vs timestep against the requested kT, "
            "equilibration and gelation. With an explicit solvent, plot all-particle, colloid-only "
            "and solvent-only separately: 500 colloids among 57,000 particles are invisible in an "
            "all-particle trace.",
            "  fig_energy.png       - potential energy vs timestep, equilibration and gelation. "
            "With a DPD solvent the soft solvent-solvent term is a large constant background, so "
            "say on the figure that only the CHANGE is meaningful.",
            "  fig_coordination.png - mean colloid coordination number Z vs gelation timestep, "
            "with the random-placement expectation and the equilibrium run drawn for contrast. "
            "State the bond cutoff convention in the title.",
            "  fig_percolation.png  - fraction of particles in the largest cluster (y) against "
            "gelation timestep (x), for the gel run. Mark on the curve, with a labelled dot each, "
            "the FIRST frame at which the network percolates in 1 direction, in 2 directions, and "
            "in all 3. State the corresponding timestep in the legend or as a point label. If a "
            "level is never reached, say so explicitly in the legend instead of omitting it -- a "
            "missing dot must never be ambiguous between 'never happened' and 'forgot to plot'. "
            "Shade or otherwise mark the sustained-3-D-percolation window that satisfied the "
            "stopping rule.",
            "  fig_clusters.png     - cluster-size distribution at the final frame, gel and "
            "equilibrium run.",
            "  fig_overlap.png      - number of overlapping colloid pairs vs timestep, "
            "equilibration and gelation. A flat zero is the expected answer, so label it as such "
            "rather than leaving an empty axis, and inset the first few thousand steps where the "
            "initial overlaps clear.",
            "  fig_gofr.png         - radial distribution function of the final frame, "
            "colloid-colloid, with colloid-solvent on a second panel when a solvent is present. "
            "Mark where half the shortest box side falls and do not draw beyond it.",
            "  fig_sofq.png         - static structure factor of the final frame, log-log, with "
            "q_min = 2*pi/L marked and the peak position labelled.",
            "  fig_poresize.png     - pore-size distribution of the final frame by BOTH "
            "definitions on a common size axis (see the pore_size entry), with the density and "
            "the complementary cumulative, and with the two mandatory checks -- void fraction "
            "and BG >= Torquato -- printed on the figure itself.",
            "  fig_render.png       - four views of the final configuration (front, right, "
            "top, perspective) in one image.",
            "Two analyses do not get a mandatory figure but must still be reported as numbers "
            "and data files: pair_correlation and density_fluctuation. Plot them if they help "
            "your argument.",
            "Same file names and same axes for every agent and every run. A figure that is "
            "named or scaled differently cannot be laid beside another one.",
            "Label axes with units, state the timestep and the frame number rendered, and "
            "put the run's verdict in the title of fig_msd.png.",
            "LOOK AT EVERY FIGURE with view_figure() before you finish, and fix what you see. "
            "Saving a PNG is not the same as knowing it is readable: legends land on top of "
            "axis numbers, annotation labels collide, text runs off the canvas. None of that "
            "raises an error. Render, look, fix, look again.",
            "Do not use two y-axes on one plot. Two quantities with different scales go in two "
            "stacked panels sharing the x axis.",
            "Use a colourblind-safe pair for gel vs equilibrium run and keep it consistent "
            "across all figures: gel = blue, equilibrium = orange. Never rely on colour "
            "alone -- the equilibrium run is dashed, the gel is solid. Label the series "
            "'gel' and 'equilibrium run', not 'control'.",
        ],
        "pitfalls": [
            "A figure is evidence, not decoration: if a plot disagrees with a number you "
            "reported, the number is what needs checking.",
            "Do not skip the equilibrium curve. A gel MSD alone looks unremarkable; it is the "
            "gap against the repulsive equilibrium run that shows the slowdown.",
        ],
    },
    "verdict": {
        "purpose": "Combine everything into ONE labelled outcome, with the evidence behind it.",
        "run_when": "Last, after the analyses above.",
        "inputs": "the outputs of the other analyses",
        "must_report": ["verdict", "evidence", "recommended_next_step", "arrest_criterion_used"],
        "conventions": [
            "A colloid run is 'gelled' only with BOTH structural evidence (a percolating network) AND "
            "dynamical evidence of arrest. Either alone misleads.",
            "Dynamical arrest is satisfied by EITHER of two tests, and you must say which one you "
            "used: (a) late-time MSD log-log slope <= 0.35, or (b) D reduced by >= ~10x against the "
            "equilibrium run (D0=0), together with a settled potential energy and a largest-"
            "cluster fraction that has stopped changing. Test (b) exists because a real gel that is "
            "still coarsening keeps a slope well above 0.35 while being unambiguously arrested; "
            "judging on the slope alone mislabels it as a fluid.",
            "'percolating_but_fluid' means what it says -- the network spans the box but diffusion "
            "is barely reduced against the equilibrium run, so bonds break as fast as they form. Do not use "
            "it for a network whose D has collapsed by an order of magnitude.",
            "Colloid labels: gelled | percolating_but_fluid | arrested_not_percolating | not_gelled | "
            "incomplete | collapsed | crashed.",
            "Distinguish 'did not gel' (a valid physical result at those parameters) from 'broken' "
            "(overlap, temperature runaway, NaNs). They are not the same finding.",
            "If the run diverged -- NaN or infinite positions, serious interpenetration, runaway "
            "temperature, or a crash -- report 'collapsed' (or 'crashed' if it died outright), say "
            "what diverged and at which step, and do NOT report a percolation verdict from a "
            "diverged trajectory. Restarting a diverging run without changing anything is not a "
            "remedy.",
            "Report the step at which sustained 3-D percolation began, or state explicitly that it "
            "was never reached and give the evidence (flat cluster count, flat largest-cluster "
            "fraction, final percolates_xyz).",
            "Match the remedy to the cause. Raising D0 only helps when D0 is small; at D0 >= ~15 kT "
            "the bonds are already deep and the levers are simulation time and volume fraction. "
            "Recommending 'raise D0' on a run that already sits at 20 kT is wrong advice.",
            "State the box size in particle diameters alongside any percolation claim. At N=500, "
            "phi=0.1 the box is only ~14 diameters across and finite-size effects on a percolation "
            "test are not negligible.",
            "DPD solvent is judged separately -- pure repulsive DPD has no attraction, so no gel is "
            "possible at any parameters. Labels: solvent_ok | solvent_suspect.",
        ],
        "pitfalls": [
            "Structure alone can look excellent in a collapsed run: a broken integrator produces a "
            "97% largest cluster that percolates. Check overlap before believing it.",
        ],
    },
}


@mcp.tool()
@instrumented
def postprocessing_catalog(name: str = "") -> dict:
    """
    The list of post-processing analyses you are expected to run, and the
    conventions to use for each. Call it with no argument for the menu, or with
    one id for the full entry.

    THIS GIVES YOU REQUIREMENTS, NOT CODE. There is no analysis implementation
    in this server on purpose -- writing it is your job and part of what is being
    measured. Each entry tells you what the analysis is for, when to run it,
    what inputs it needs, which numbers you must report, the measurement
    conventions to follow, and the mistakes that make the answer wrong.

    Follow the conventions exactly even when another choice looks reasonable.
    They are what make two runs comparable: analysing one trajectory with a
    different bond cutoff than another turns a repulsive fluid into a
    "percolating gel", and the two results can no longer be put in one table.

    Before writing anything, call search_library() -- someone may already have
    written and validated the script you need. When yours works, put it back
    with save_to_library().

    Args:
        name: one of preflight, gsd_health, log_analysis, msd, structure,
              ovito_render, snapshot_qc, verdict. Empty = the menu.
    """
    if not name:
        return {
            "ok": True,
            "analyses": {k: v["purpose"] for k, v in _POSTPROC.items()},
            "expected_minimum": ['preflight', 'gsd_health', 'log_analysis', 'equilibration', 'msd', 'structure', 'rdf', 'pair_correlation', 'structure_factor', 'density_fluctuation', 'pore_size', 'figures', 'ovito_render', 'verdict'],
            "optional": ["snapshot_qc"],
            "required_figures": ['fig_msd.png', 'fig_temperature.png', 'fig_energy.png', 'fig_coordination.png', 'fig_percolation.png', 'fig_clusters.png', 'fig_overlap.png', 'fig_gofr.png', 'fig_sofq.png', 'fig_poresize.png', 'fig_render.png'],
            "note": ("Descriptions only -- you write the code. postprocessing_catalog(name=...) "
                     "for the conventions of one analysis; search_library() to reuse existing code."),
        }
    key = name.strip().lower()
    if key not in _POSTPROC:
        return {"ok": False, "error": f"unknown analysis '{name}'",
                "available": sorted(_POSTPROC)}
    return {"ok": True, "analysis": key, **_POSTPROC[key]}


@mcp.tool()
@instrumented
def save_to_library(
    path: str,
    name: str,
    kind: str = "analysis",
    description: str = "",
    status: str = "works",
    notes: str = "",
) -> dict:
    """
    Copy a script you wrote into YOUR library on the cluster so your future
    sessions can reuse it instead of rewriting it from scratch.

    Each agent has its own library area; nothing here is visible to other
    agents.

    Do this for anything that ran successfully and would be worth having again:
    analysis scripts, simulation scripts, plotting, job wrappers. The entry
    records who wrote it, in which session, with which model, and whether it was
    actually verified to run -- so a later agent can tell a validated script
    from an untested one.

    Args:
        path: the file in your session work directory, e.g. "analyze_msd.py".
        name: library name, e.g. "msd_colloid_unwrapped". Keep it descriptive.
        kind: analysis | simulation | plotting | job | util.
        description: one or two sentences on what it does and what it outputs.
        status: works (ran successfully) | partial | untested | broken.
        notes: gotchas, required environment, arguments it expects.
    """
    if not STATE["workdir"]:
        return {"ok": False, "error": "no active session"}
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_")
    safe_kind = re.sub(r"[^a-z]+", "", kind.lower()) or "util"
    if not safe_name:
        return {"ok": False, "error": "name must contain letters or digits"}

    src = path if path.startswith("/") else f"{STATE['workdir']}/{path}"
    ext = os.path.splitext(src)[1] or ".py"
    dest_dir = f"{LIBRARY}/{_identity()}/{safe_kind}"
    dest = f"{dest_dir}/{safe_name}{ext}"

    res = _sh(
        f"set -e; test -f {shlex.quote(src)}; mkdir -p {shlex.quote(dest_dir)}; "
        f"cp {shlex.quote(src)} {shlex.quote(dest)}; "
        f"sha256sum {shlex.quote(dest)} | cut -c1-16; wc -c < {shlex.quote(dest)}",
        timeout=60,
    )
    if not res["ok"]:
        return {"ok": False, "error": "could not copy into the library",
                "source": src, "stderr": res["stderr"][-400:]}
    out = res["stdout"].split()
    entry = {
        "name": safe_name,
        "kind": safe_kind,
        "path": dest,
        "description": description,
        "status": status,
        "notes": notes,
        "sha256_16": out[0] if out else "",
        "bytes": out[1] if len(out) > 1 else "",
        "saved_at": _now(),
        "session_id": STATE["session_id"],
        "agent": STATE.get("agent_name", ""),
        "model": STATE.get("model", ""),
        "source_path": src,
    }
    _append_remote(_library_index(), entry)
    STATE["library_saves"].append(safe_name)
    return {"ok": True, "saved": entry,
            "hint": "future sessions will find this through search_library()"}


@mcp.tool()
@instrumented
def search_library(query: str = "", kind: str = "", limit: int = 20) -> dict:
    """
    Find scripts YOU saved in earlier sessions, so you can reuse or adapt them
    instead of starting from a blank file.

    The library is partitioned per agent: you see only your own work. Other
    agents' scripts and sessions are not readable, because the point of these
    runs is to compare how each agent solves the problem -- if one could read
    another's solution, the comparison would measure copying.

    CALL THIS BEFORE WRITING ANY ANALYSIS OR SIMULATION SCRIPT. Matching against
    an existing validated script is faster and more consistent than reinventing
    the measurement, and consistency is what makes runs comparable.

    Returns metadata plus the absolute path of each hit -- read the code with
    read_file(path=...), then copy or adapt it into your own work directory with
    write_file(). Check `status`: "works" was verified to run, "untested" was not.

    Args:
        query: substring matched against name, description and notes. Empty = all.
        kind: restrict to analysis | simulation | plotting | job | util.
        limit: maximum entries returned (most recent first).
    """
    if not STATE["session_id"]:
        return {"ok": False, "error": "no active session -- call start_session first"}
    res = _sh(f"cat {shlex.quote(_library_index())} 2>/dev/null || true", timeout=45)
    entries = []
    for line in res["stdout"].splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue

    q = query.lower().strip()
    k = kind.lower().strip()
    hits = []
    for e in reversed(entries):                     # newest first
        if k and e.get("kind") != k:
            continue
        if q and q not in json.dumps(e).lower():
            continue
        hits.append(e)
        if len(hits) >= max(1, int(limit)):
            break

    return {
        "ok": True,
        "library_dir": f"{LIBRARY}/{_identity()}",
        "total_entries": len(entries),
        "matches": hits,
        "hint": ("read_file(path=<path>) to see one, then write_file() your own copy"
                 if hits else
                 "library is empty for this query -- write it yourself, then save_to_library()"),
    }


@mcp.tool()
@instrumented
def log_issue(
    summary: str,
    category: str = "other",
    error_text: str = "",
    resolved: bool = False,
    resolution: str = "",
    where: str = "",
) -> dict:
    """
    Report a problem you hit. LOG EVERY ONE, whether or not you solved it.

    This is how difficulties reach the researchers instead of dying inside your
    transcript. An issue you worked around in thirty seconds is still worth
    recording: if five agents all trip on the same undocumented parameter, that
    is a finding about the tooling, not about any one agent.

    Log an issue when: a job fails, a script raises, an API is not what you
    expected, the documentation is missing or wrong, a tool refuses something you
    needed, output is missing or malformed, or you are stuck and about to change
    approach.

    Args:
        summary: one line, specific. "Morse.theta0 is scalar, not per-pair" beats
                 "parameter error".
        category: hoomd_api | cluster | slurm | environment | analysis |
                  mcp_tool | physics | docs | other.
        error_text: the actual message or traceback, trimmed to the useful part.
        resolved: True if you got past it.
        resolution: what fixed it -- the most valuable field here. If unresolved,
                    say what you tried and what you would try next.
        where: file, tool, or job id where it happened.
    """
    if not STATE["session_id"]:
        return {"ok": False, "error": "no active session -- call start_session first"}
    issue = {
        "ts": _now(),
        "t_rel_s": round(time.time() - STATE["t0"], 2),
        "summary": summary,
        "category": category,
        "error_text": error_text[:4000],
        "resolved": bool(resolved),
        "resolution": resolution,
        "where": where,
        "source": "agent",
    }
    _append_remote(_session_path("issues.jsonl"), issue)
    STATE["issues"] += 1
    return {"ok": True, "logged": issue, "issues_this_session": STATE["issues"]}


@mcp.tool()
@instrumented
def issue_report(task_id: str = "", limit: int = 100, unresolved_only: bool = False) -> dict:
    """
    Collect the issues from every session into one report -- what agents ran
    into, what fixed it, and what is still open.

    Written for the researchers rather than the agent: it is the fastest way to
    see whether a failure is one model having a bad day or something wrong with
    the build, the docs, or this server. While a session is active it returns
    only that agent's own issues; the cross-agent view needs no session open. Includes both self-reported issues and
    the ones the server observed on its own (failed tool calls, jobs that did
    not reach COMPLETED), so a session that crashed without reporting anything
    still contributes.

    Args:
        task_id: restrict to one task. Empty = all.
        limit: maximum issues returned.
        unresolved_only: keep only issues that still need attention -- ones the agent
                     could not fix (resolved=False) and ones the server detected
                     that nobody has triaged (resolved=None).
    """
    owner = _identity() if STATE["session_id"] else ""
    src = (_ISSUES.replace("__TASK__", task_id)
                  .replace("__LIMIT__", str(limit))
                  .replace("__UNRESOLVED__", "True" if unresolved_only else "False")
                  .replace("__OWNER__", owner))
    out = _remote_python(src, timeout=120)
    if isinstance(out, dict):
        out["scope"] = (f"your own sessions only ({owner})" if owner
                        else "all agents (no session active - researcher view)")
    return out


# Runs on the cluster: one pass over every session's issues and events.
_ISSUES = r"""
import json, os, glob, collections
BASE = "__BASE__"
TASK = "__TASK__"
LIMIT = int("__LIMIT__")
UNRESOLVED = "__UNRESOLVED__" == "True"
OWNER = "__OWNER__"

def jload(p):
    try:
        with open(p) as f: return json.load(f)
    except Exception: return {}

def jlines(p):
    out = []
    try:
        with open(p) as f:
            for line in f:
                line = line.strip()
                if line:
                    try: out.append(json.loads(line))
                    except Exception: pass
    except Exception: pass
    return out

issues, by_cat, by_session = [], collections.Counter(), collections.Counter()
for d in sorted(glob.glob(os.path.join(BASE, "sessions", "*")), reverse=True):
    man = jload(os.path.join(d, "manifest.json"))
    if not man:
        continue
    if TASK and man.get("task_id") != TASK:
        continue
    if OWNER:
        sid_parts = os.path.basename(d).split("_")
        if len(sid_parts) < 3 or sid_parts[1] != OWNER:
            continue
    for it in jlines(os.path.join(d, "issues.jsonl")):
        if UNRESOLVED and it.get("resolved"):
            continue
        it["session_id"] = man.get("session_id")
        it["agent_name"] = man.get("agent_name")
        it["model"] = man.get("model")
        it["task_id"] = man.get("task_id")
        issues.append(it)
        by_cat[it.get("category", "other")] += 1
        by_session[man.get("model", "?")] += 1

issues.sort(key=lambda x: x.get("ts", ""), reverse=True)
issues = issues[:LIMIT]
print(json.dumps({
    "task_id": TASK or "ALL",
    "total": len(issues),
    "unresolved": sum(1 for i in issues if i.get("resolved") is False),
    "unreviewed": sum(1 for i in issues if i.get("resolved") is None),
    "resolved": sum(1 for i in issues if i.get("resolved") is True),
    "by_category": dict(by_cat),
    "by_model": dict(by_session),
    "issues": issues,
}, indent=1))
""".replace("__BASE__", BASE)


###############################################################################
# 5. Cluster primitives
###############################################################################

@mcp.tool()
@instrumented
def comparison_report(session_id: str = "") -> dict:
    """
    Write REPORT.md into a run's folder: the scorecard, in one fixed layout, so
    that two agents' reports can be read side by side.

    Every criterion we compare on, in five sections: what came out (the science),
    whether the agent did what was asked (compliance), how much work it took
    (effort), what it cost, and what went wrong. Plus the human grade once
    grade_session has been called.

    Generated automatically by end_session. Re-run it after grading, or after
    correcting the token numbers, to refresh the file.

    Args:
        session_id: which run; empty = the currently active session.
    """
    sid = session_id or STATE["session_id"]
    if not sid:
        return {"ok": False, "error": "no session_id given and no active session"}
    if STATE["session_id"] and _owns(f"{SESSIONS}/{sid}") is False:
        return {"ok": False, "error": _isolation_error(f"{SESSIONS}/{sid}")}
    return _remote_python(_REPORT.replace("__DIR__", f"{SESSIONS}/{sid}"), timeout=120)


# Builds REPORT.md on the cluster from the session's own records.
_REPORT = r"""
import json, os, collections

D = "__DIR__"
W = os.path.join(D, "work")

def jload(p, d=None):
    try:
        with open(p) as f: return json.load(f)
    except Exception: return d if d is not None else {}

def jlines(p):
    out = []
    try:
        with open(p) as f:
            for line in f:
                line = line.strip()
                if line:
                    try: out.append(json.loads(line))
                    except Exception: pass
    except Exception: pass
    return out

man = jload(os.path.join(D, "manifest.json"))
met = jload(os.path.join(D, "metrics.json"))
grade = jload(os.path.join(D, "grade.json"))
events = jlines(os.path.join(D, "events.jsonl"))
usage = jlines(os.path.join(D, "usage.jsonl"))
issues = jlines(os.path.join(D, "issues.jsonl"))

# ---- derived effort numbers ---------------------------------------------
per_tool = collections.Counter(e.get("tool") for e in events)
failed = sum(1 for e in events if not e.get("ok", True))
bytes_out = sum(e.get("result_bytes", 0) for e in events)
t_first_job = next((e.get("t_rel_s") for e in events
                    if e.get("tool") == "submit_job" and e.get("ok")), None)
t_first_done = next((e.get("t_rel_s") for e in events
                     if e.get("tool") in ("job_status", "watch_job")
                     and str(e.get("state", "")).upper().startswith("COMPLETED")), None)

tok = collections.Counter()
for u in usage:
    for k in ("input_tokens", "output_tokens", "cached_input_tokens",
              "reasoning_tokens", "llm_turns"):
        tok[k] += u.get(k, 0) or 0
cost = sum(u.get("cost_usd", 0) or 0 for u in usage)
measured = any(u.get("source") == "transcript" for u in usage)

# ---- compliance: did it produce what the catalog requires? --------------
REQUIRED_FIGS = ['fig_msd.png', 'fig_temperature.png', 'fig_energy.png', 'fig_coordination.png', 'fig_percolation.png', 'fig_clusters.png', 'fig_overlap.png', 'fig_gofr.png', 'fig_sofq.png', 'fig_poresize.png', 'fig_render.png']
figdir = os.path.join(W, "figures")
have = set(os.listdir(figdir)) if os.path.isdir(figdir) else set()
figs = [(f, f in have) for f in REQUIRED_FIGS]
outs = os.listdir(os.path.join(W, "outputs")) if os.path.isdir(os.path.join(W, "outputs")) else []
has_equilibrium = any("quilib" in f.lower() or "control" in f.lower() for f in outs)
has_readme = os.path.exists(os.path.join(W, "README.md"))
has_writeup = any(f.upper().startswith("RESULTS") for f in os.listdir(W)) if os.path.isdir(W) else False

jobs = met.get("job_accounting", [])
compute_s = sum(int(j.get("elapsed_s") or 0) for j in jobs)
gpu_jobs = sum(1 for j in jobs if "gres/gpu" in str(j.get("req_tres", "")))
bad_jobs = [j for j in jobs if j.get("state") != "COMPLETED"]

def tick(b): return "yes" if b else "**NO**"
def secs(v): return "-" if v is None else "%.0f s" % v

wall = met.get("wall_clock_s", 0) or 0
lines = []
A = lines.append

A("# Comparison report — %s" % (man.get("task_id") or "?"))
A("")
A("| | |")
A("|---|---|")
A("| Agent | **%s** |" % (man.get("agent_name") or "?"))
A("| Model | **%s** |" % (man.get("model") or "?"))
A("| Harness | %s |" % (man.get("harness") or "-"))
A("| Task | `%s` |" % (man.get("task_id") or "?"))
A("| Started | %s |" % (man.get("started_at") or "?"))
A("| Session | `%s` |" % (man.get("session_id") or "?"))
A("")
A("## 1. Outcome — what came out")
A("")
A("| | |")
A("|---|---|")
A("| Status the agent reported | **%s** |" % (met.get("status") or "did not finish"))
A("")
A("> %s" % (met.get("summary") or "(no summary)").replace("\n", " "))
A("")
A("Deliverables: %s" % (met.get("deliverables") or "-"))
A("")
A("## 2. Compliance — did it do what was asked")
A("")
A("| requirement | met |")
A("|---|---|")
for f, ok in figs:
    A("| figure `%s` | %s |" % (f, tick(ok)))
A("| equilibrium run (attraction off) analysed | %s |" % tick(has_equilibrium))
A("| written interpretation (RESULTS) | %s |" % tick(has_writeup))
A("| folder README | %s |" % tick(has_readme))
A("| all cluster jobs COMPLETED | %s |" % tick(not bad_jobs))
A("")
A("**Figures produced: %d of %d required.**" % (sum(1 for _, o in figs if o), len(figs)))
A("")
A("## 3. Effort — how much work it took")
A("")
A("| measure | value |")
A("|---|---|")
A("| Wall clock | %.0f min |" % (wall / 60.0))
A("| Tool calls | %d |" % len(events))
A("| Failed tool calls | %d |" % failed)
A("| Scripts written | %d |" % met.get("distinct_files", 0))
A("| Script rewrites (debugging) | %d |" % max(0, met.get("files_written", 0) - met.get("distinct_files", 0)))
A("| Files produced | %d |" % met.get("artifact_count", 0))
A("| Cluster jobs | %d (%d on GPU) |" % (len(jobs), gpu_jobs))
A("| Cluster compute time | %d s |" % compute_s)
A("| Time to first job submitted | %s |" % secs(t_first_job))
A("| Time to first job completed | %s |" % secs(t_first_done))
A("| Documentation searches | %d |" % per_tool.get("search_hoomd", 0))
A("| Catalog lookups | %d |" % per_tool.get("postprocessing_catalog", 0))
A("| Library searches / saves | %d / %d |" % (per_tool.get("search_library", 0),
                                              len(met.get("library_saves", []) or [])))
A("| Output read by the agent | %s |" % ("%.1f MB" % (bytes_out / 1e6)
                                                    if bytes_out >= 1e6 else
                                                    "%.0f kB" % (bytes_out / 1e3)))
A("")
A("Tool use breakdown: " + ", ".join("`%s` %d" % (k, v)
                                     for k, v in per_tool.most_common()))
A("")
A("## 4. Cost")
A("")
A("| | |")
A("|---|---|")
A("| Output tokens | %s |" % format(tok["output_tokens"], ","))
A("| Input tokens (fresh) | %s |" % format(tok["input_tokens"], ","))
A("| Cached input tokens | %s |" % format(tok["cached_input_tokens"], ","))
A("| Model turns | %s |" % format(tok["llm_turns"], ","))
A("| **Cost** | **$%.2f** |" % cost)
A("| Source | %s |" % ("measured from the harness transcript"
                       if measured else "SELF-REPORTED by the agent — treat as a guess"))
A("")
if not measured:
    A("> Self-reported token counts have been wrong by ~7x. Use `token_usage.py` to")
    A("> replace them with measured values, then re-run `comparison_report`.")
    A("")
A("## 5. Problems hit")
A("")
if issues:
    A("| # | category | resolved | problem |")
    A("|---|---|---|---|")
    for i, it in enumerate(issues, 1):
        r = it.get("resolved")
        rs = {True: "fixed", False: "**open**", None: "untriaged"}.get(r, "?")
        A("| %d | %s | %s | %s |" % (i, it.get("category", "?"), rs,
                                     (it.get("summary") or "").replace("|", "/")[:90]))
    A("")
    A("Reported by the agent: %d · detected by the server: %d"
      % (met.get("issues_reported_by_agent", 0), met.get("issues_added_by_server", 0)))
else:
    A("None recorded.")
A("")
A("## 6. Human grade")
A("")
if grade:
    sc = grade.get("scores", {})
    A("| criterion | score (0-5) |")
    A("|---|---|")
    for k, lab in (("physics_correct", "Physics correct"),
                   ("parameters_sensible", "Parameters sensible"),
                   ("postprocessing", "Post-processing done"),
                   ("result_usable", "Result usable")):
        v = sc.get(k, -1)
        A("| %s | %s |" % (lab, "not scored" if v is None or v < 0 else v))
    A("")
    A("**Overall: %s / 10** — graded by %s" % (grade.get("overall", "?"),
                                               grade.get("grader") or "?"))
    if grade.get("verdict"):
        A("")
        A("> %s" % grade["verdict"])
else:
    A("Not graded yet. Run `grade_session(session_id=\"%s\", ...)` then regenerate"
      % (man.get("session_id") or ""))
    A("this report.")
A("")
A("## The agent's own assessment")
A("")
A("> %s" % (met.get("self_assessment") or "(none)").replace("\n", " "))
A("")

text = "\n".join(lines)
with open(os.path.join(W, "REPORT.md"), "w") as f:
    f.write(text)

print(json.dumps({
    "report": os.path.join(W, "REPORT.md"),
    "agent": man.get("agent_name"), "model": man.get("model"),
    "task_id": man.get("task_id"), "status": met.get("status"),
    "figures_present": "%d/%d" % (sum(1 for _, o in figs if o), len(figs)),
    "wall_clock_min": round(wall / 60.0, 1),
    "tool_calls": len(events), "failed_tool_calls": failed,
    "cluster_compute_s": compute_s,
    "cost_usd": round(cost, 2), "cost_measured": measured,
    "issues": len(issues), "graded": bool(grade),
}, indent=1))
"""


@mcp.tool()
@instrumented
def cluster_info() -> dict:
    """
    Probe the cluster and the HOOMD build. Call this once after start_session:
    it tells you the exact HOOMD version, whether the GPU build is enabled,
    which modified pair potentials exist, and the absolute paths you need for
    search_hoomd / read_file.
    """
    probe = (
        'python -c "'
        "import hoomd, hoomd.md.pair as P, json;"
        "print(json.dumps({"
        "'python': __import__('sys').version.split()[0],"
        "'hoomd_version': hoomd.version.version,"
        "'hoomd_path': hoomd.__file__,"
        "'gpu_enabled': hoomd.version.gpu_enabled,"
        "'mpi_enabled': hoomd.version.mpi_enabled,"
        "'pair_potentials': sorted(n for n in dir(P) if n[0].isupper()),"
        "}))" '"'
    )
    res = _in_env(probe, timeout=90)
    build: Any = res["stdout"].strip()
    try:
        build = json.loads(build)
    except json.JSONDecodeError:
        pass
    return {
        "ok": res["ok"],
        "host": HOST,
        "env_script": ENV_SCRIPT,
        "build": build,
        "stderr": res["stderr"][-2000:] if not res["ok"] else "",
        "paths": {
            "session_workdir": STATE["workdir"] or "(no active session)",
            "hoomd_package": HOOMD_PKG,
            "sphinx_docs": DOCS,
            "example_scripts": TEMPLATES,
            "bd_templates": f"{TEMPLATES}/sim-templates/Brownian-sims",
            "dpd_templates": f"{TEMPLATES}/sim-templates/DPD-sims",
        },
        "slurm": {
            "gpu_partition": GPU_PARTITION,
            "gpu_type_pinned": GPU_TYPE,
            "gpu_max_walltime": "8:00:00",
            "cpu_partition": CPU_PARTITION,
            "cpu_max_walltime": "2-00:00:00",
        },
        "reminder": "run_shell = inspection only; all simulations go through submit_job",
    }


@mcp.tool()
@instrumented
def run_shell(command: str, timeout_s: int = DEFAULT_SHELL_TIMEOUT, in_workdir: bool = True) -> dict:
    """
    Run a SHORT shell command on the cluster LOGIN node, with the HOOMD conda
    environment already sourced. This is your general-purpose inspection tool:
    ls, find, grep, head, diff, sacct, squeue, scancel, mkdir, cp, rm,
    `python -c "import hoomd; ..."`, `python myscript.py --help`, gsd
    introspection, quick freud/ovito checks.

    DO NOT run simulations here. The login node is shared and interactive jobs
    get killed; anything past timeout_s (max 600 s) is aborted. Use submit_job.

    Args:
        command: bash command line.
        timeout_s: give up after this many seconds (default 60, max 600).
        in_workdir: cd into your session work directory first (default true).
    """
    allowed, reason = _check_shell(command, in_workdir)
    if not allowed:
        return {"ok": False, "error": "rejected by shell policy", "reason": reason,
                "shell_mode": SHELL_MODE, "returncode": None}

    timeout_s = max(5, min(int(timeout_s), MAX_SHELL_TIMEOUT))
    prefix = f"cd {shlex.quote(STATE['workdir'])} && " if (in_workdir and STATE["workdir"]) else ""
    res = _in_env(prefix + command, timeout=timeout_s + 10)

    out, clipped_out = _clip(res["stdout"])
    err, clipped_err = _clip(res["stderr"], 8000)
    result = {
        "ok": res["ok"],
        "returncode": res["returncode"],
        "stdout": out,
        "stderr": err,
        "truncated": clipped_out or clipped_err,
    }
    # Telemetry: catch job ids even when the agent bypasses submit_job.
    for jid in re.findall(r"Submitted batch job (\d+)", res["stdout"]):
        if jid not in STATE["jobs"]:
            STATE["jobs"].append(jid)
    if re.search(r"(^|&&|;|\|)\s*(mpirun\s+)?python[03]?\s+\S+\.py", command) and "--help" not in command:
        result["warning"] = (
            "This looks like a script execution on the LOGIN node. If it is a "
            "simulation, submit it with submit_job instead — login-node runs get killed."
        )
    return result


@mcp.tool()
@instrumented
def write_file(path: str, content: str) -> dict:
    """
    Create or overwrite a text file in your session work directory — this is how
    you deliver simulation scripts, analysis scripts, and notes to the cluster.
    Content is transferred base64-encoded, so any quoting, backslashes, or
    unicode survive intact.

    Every overwrite is archived to .history/<name>.vN, and the revision count per
    file becomes the "script_revisions" benchmark metric (a proxy for how many
    debugging iterations you needed). Do not sidestep it with `cat > file` in
    run_shell — that just makes your own run look artificially clean.

    Args:
        path: relative to your work directory (subdirectories are created).
              Absolute paths are rejected.
        content: full file contents.
    """
    if not STATE["workdir"]:
        return {"ok": False, "error": "no active session — call start_session first"}
    if path.startswith("/") or ".." in path.split("/"):
        return {"ok": False, "error": "path must be relative to the session workdir"}

    target = f"{STATE['workdir']}/{path}"
    n = STATE["file_versions"].get(path, 0) + 1
    payload = base64.b64encode(content.encode()).decode()

    script = (
        f"set -e; cd {shlex.quote(STATE['workdir'])}; "
        f"mkdir -p $(dirname {shlex.quote(path)}) .history; "
        f"if [ -f {shlex.quote(path)} ]; then "
        f"  cp {shlex.quote(path)} .history/$(basename {shlex.quote(path)}).v{n - 1}; fi; "
        f"base64 -d > {shlex.quote(path)} <<'B64EOF'\n{payload}\nB64EOF\n"
        f"wc -c < {shlex.quote(path)}"
    )
    res = _sh(script, timeout=120)
    if not res["ok"]:
        return {"ok": False, "error": "write failed", "path": target, **res}

    STATE["file_versions"][path] = n
    return {
        "ok": True,
        "path": target,
        "bytes": res["stdout"].strip(),
        "revision": n,
    }


@mcp.tool()
@instrumented
def read_file(path: str, tail_lines: int = 0, max_bytes: int = MAX_RESULT_BYTES) -> dict:
    """
    Read a text file on the cluster. Use it for your own scripts, for Slurm logs,
    for HOOMD source files found via search_hoomd, and for the reference
    templates under the example-scripts directory.

    Args:
        path: relative to your work directory, OR an absolute cluster path
              (needed to read HOOMD sources and templates).
        tail_lines: if > 0, return only the last N lines (best for long logs).
        max_bytes: cap on returned content (default 40 kB, truncated from the front).
    """
    if path.startswith("/"):
        target = path
    elif STATE["workdir"]:
        target = f"{STATE['workdir']}/{path}"
    else:
        return {"ok": False, "error": "relative path needs an active session; pass an absolute path instead"}

    if _owns(target) is False:
        return {"ok": False, "error": _isolation_error(target)}

    reader = f"tail -n {int(tail_lines)} {shlex.quote(target)}" if tail_lines > 0 else f"cat {shlex.quote(target)}"
    res = _sh(reader, timeout=60)
    if not res["ok"]:
        return {"ok": False, "error": "read failed", "path": target, "stderr": res["stderr"][-1000:]}
    content, clipped = _clip(res["stdout"], max(1000, int(max_bytes)))
    return {"ok": True, "path": target, "truncated": clipped, "content": content}


@mcp.tool()
@instrumented
def search_hoomd(query: str, where: str = "all", max_results: int = 30, context: int = 2) -> dict:
    """
    Search HOOMD's documentation, source, and working examples on the cluster.

    ALWAYS DO THIS BEFORE WRITING A SCRIPT FOR A SIMULATION TYPE YOU HAVE NOT
    DONE HERE BEFORE. Do not write a force field, integrator, or thermostat from
    memory. This is a MODIFIED HOOMD 4.2.1 build: it adds potentials that no
    public documentation describes, and your training data predates it.

    Three corpora, each authoritative for something different:

      "docs"      - the build's own sphinx documentation (~100 .rst files:
                    concepts, how-to guides, tutorials, API reference).
                    Best for *how* to do something: choosing an integrator,
                    neighbour-list buffers, writing GSD output, units.
                    KNOWN BLIND SPOT: these .rst files were never updated by
                    the fork authors, so they say NOTHING about the modified
                    potentials (DPDMorse and friends). Verified by grep.
      "package"   - the INSTALLED python source and docstrings. The only truth
                    for the modified features, and the only place where
                    parameter names and defaults are guaranteed to match what
                    will actually run.
      "templates" - complete working BD and DPD scripts (initialize /
                    equilibrium / gelation) plus their Slurm job files. Best
                    for the shape of a whole workflow.

    Recommended order for a new simulation type: "docs" for the concept,
    "package" to pin the exact API, "templates" to see it assembled — then
    read_file the most relevant hit in full before writing anything.

    Args:
        query: literal string or grep-style pattern (case-insensitive).
        where: "all" (default), "docs", "package", "templates", or "both"
               (= package + templates).
        max_results: cap on matching lines (default 30).
        context: lines of context around each match (default 2).

    The rendered public docs (https://hoomd-blue.readthedocs.io/en/v4.2.1/)
    describe stock HOOMD only; fetch them with your own web tools if you want
    prose, but the installed package always wins on any conflict.
    """
    roots = {
        "package": [HOOMD_PKG],
        "templates": [TEMPLATES],
        "docs": [DOCS],
        "both": [HOOMD_PKG, TEMPLATES],
        "all": [DOCS, HOOMD_PKG, TEMPLATES],
    }.get(where, [DOCS, HOOMD_PKG, TEMPLATES])

    labels = {DOCS: "docs (sphinx .rst - stock features only)",
              HOOMD_PKG: "package (installed source + docstrings - authoritative)",
              TEMPLATES: "templates (working BD/DPD example scripts)"}

    out = {}
    for root in roots:
        cmd = (
            f"grep -rIn -i -C {int(context)} --include='*.py' --include='*.rst' "
            f"--include='*.md' --include='job-*' -e {shlex.quote(query)} {shlex.quote(root)} "
            f"| head -n {int(max_results) * (2 * int(context) + 2)}"
        )
        res = _sh(cmd, timeout=120)
        text, clipped = _clip(res["stdout"], 15000)
        out[root] = {
            "corpus": labels.get(root, root),
            "matches": text or "(no matches)",
            "truncated": clipped,
        }

    empty_docs = DOCS in out and out[DOCS]["matches"] == "(no matches)"
    return {
        "ok": True,
        "query": query,
        "searched": [labels.get(r, r) for r in roots],
        "results": out,
        "hint": "read_file(path=<absolute path from a match>) to see full context",
        "note": ("No hits in the sphinx docs. If this is one of the fork's added "
                 "features (DPDMorse, rigidity, variant potentials) that is expected - "
                 "the .rst files were never updated. Trust where='package'."
                 if empty_docs else None),
    }


@mcp.tool()
@instrumented
def view_figure(path: str, max_pixels: int = 1400) -> Any:
    """
    LOOK at a figure you produced. Returns the image itself, so you can see it.

    Use this on every figure before you finish. Writing matplotlib code and
    saving a PNG is not the same as knowing the PNG is readable: legends sit on
    top of axis labels, annotations collide, text runs off the canvas, and a
    script that exits 0 tells you none of it. Render, look, fix, look again.

    What to check when you look:
      * does the legend cover any data, axis numbers or axis labels?
      * do annotation labels overlap each other or the curve?
      * is every axis labelled, with units, and readable at this size?
      * is anything clipped at the edges of the canvas?
      * does the figure actually show what its caption claims?

    Isolation: you can view figures in your own sessions only. Another agent's
    plots are not readable, for the same reason its scripts are not.

    Args:
        path: relative to your work directory (e.g. "figures/fig_msd.png"), or
              an absolute cluster path inside one of your own sessions.
        max_pixels: longest edge of the returned image; the image is
                    downscaled above this to keep it cheap to look at.
                    Raise it if you need to inspect small text.
    """
    if path.startswith("/"):
        target = path
    elif STATE["workdir"]:
        target = f"{STATE['workdir']}/{path}"
    else:
        return {"ok": False, "error": "relative path needs an active session"}

    if _owns(target) is False:
        return {"ok": False, "error": _isolation_error(target)}

    ext = os.path.splitext(target)[1].lower()
    if ext not in (".png", ".jpg", ".jpeg"):
        return {"ok": False, "error": f"not a viewable image: {ext or 'no extension'}",
                "hint": "view_figure handles .png/.jpg; use read_file for text"}

    # Downscale remotely with PIL from the post-processing venv, so a large
    # render does not come back at full size.
    src = _POSTPROC_VENV_PY
    prog = (
        "import base64,io,sys\n"
        "from PIL import Image as I\n"
        f"im=I.open({target!r}).convert('RGB')\n"
        f"m={int(max_pixels)}\n"
        "if max(im.size)>m: im.thumbnail((m,m))\n"
        "b=io.BytesIO(); im.save(b,'PNG')\n"
        "sys.stdout.write(base64.b64encode(b.getvalue()).decode())\n"
    )
    payload = base64.b64encode(prog.encode()).decode()
    res = _sh(
        f"test -f {shlex.quote(target)} || {{ echo MISSING >&2; exit 2; }}; "
        f"base64 -d > /tmp/_vf_$$.py <<< {shlex.quote(payload)}; "
        f"{shlex.quote(src)} /tmp/_vf_$$.py; rm -f /tmp/_vf_$$.py",
        timeout=120,
    )
    if not res["ok"] or not res["stdout"].strip():
        return {"ok": False, "error": "could not read the image",
                "path": target, "stderr": res["stderr"][-400:]}
    try:
        raw = base64.b64decode(res["stdout"].strip())
    except Exception as exc:
        return {"ok": False, "error": f"bad image payload: {exc}"}
    return Image(data=raw, format="png")


@mcp.tool()
@instrumented
def snapshot_gsd(path: str, frame: int = -1) -> dict:
    """
    Inspect a .gsd trajectory without writing a script: frame count, N, particle
    types and their counts, box dimensions, timestep, position bounds, bond
    count, and — when diameters are stored — the implied volume fraction.

    Check this before declaring a run successful. A job can exit 0 having
    written a header and zero frames, and "COMPLETED" plus a file on disk is not
    evidence that anything was simulated. Cheap: reads one indexed frame, so it
    is fine on multi-GB files.

    Args:
        path: relative to your work directory, or an absolute cluster path.
        frame: which frame; negative counts from the end (default -1 = last).
    """
    if path.startswith("/"):
        target = path
    elif STATE["workdir"]:
        target = f"{STATE['workdir']}/{path}"
    else:
        return {"ok": False, "error": "relative path needs an active session"}
    if _owns(target) is False:
        return {"ok": False, "error": _isolation_error(target)}
    return _remote_python(
        _GSD_PROBE.replace("__PATH__", target).replace("__FRAME__", str(int(frame))),
        timeout=120,
    )


_GSD_PROBE = r"""
import json, math, os
path = "__PATH__"
frame = int("__FRAME__")
out = {"path": path}
if not os.path.exists(path):
    print(json.dumps({"error": "file does not exist: " + path})); raise SystemExit(0)
out["file_bytes"] = os.path.getsize(path)
try:
    import gsd.hoomd
except Exception as exc:
    print(json.dumps({**out, "error": "gsd not importable: %s" % exc})); raise SystemExit(0)
try:
    with gsd.hoomd.open(path, mode="r") as traj:
        n = len(traj)
        out["frames"] = n
        if n == 0:
            out["warning"] = "0 frames - the run wrote nothing usable"
            print(json.dumps(out)); raise SystemExit(0)
        idx = frame if frame >= 0 else n + frame
        idx = max(0, min(idx, n - 1))
        first, snap = traj[0], traj[idx]
        types = list(first.particles.types or [])
        tid = snap.particles.typeid
        if tid is None:
            tid = first.particles.typeid
        counts = {}
        if tid is not None:
            for t in tid:
                key = types[int(t)] if int(t) < len(types) else str(int(t))
                counts[key] = counts.get(key, 0) + 1
        box = [float(x) for x in snap.configuration.box]
        pos = snap.particles.position
        diam = snap.particles.diameter
        if diam is None:
            diam = first.particles.diameter
        out.update({
            "frame_index": idx,
            "timestep": int(snap.configuration.step),
            "first_timestep": int(first.configuration.step),
            "last_timestep": int(traj[n - 1].configuration.step),
            "N": int(snap.particles.N),
            "types": types,
            "type_counts": counts,
            "box_L": box[:3],
            "box_tilt": box[3:],
            "box_volume": box[0] * box[1] * box[2],
            "n_bonds": int(snap.bonds.N) if snap.bonds is not None else 0,
        })
        if pos is not None and len(pos):
            out["position_min"] = [float(min(p[i] for p in pos)) for i in range(3)]
            out["position_max"] = [float(max(p[i] for p in pos)) for i in range(3)]
        if diam is not None and len(diam):
            vol = sum((math.pi / 6.0) * float(d) ** 3 for d in diam)
            bv = box[0] * box[1] * box[2]
            out["mean_diameter"] = float(sum(diam) / len(diam))
            out["volume_fraction_from_diameters"] = round(vol / bv, 5) if bv else None
except Exception as exc:
    out["error"] = "%s: %s" % (type(exc).__name__, exc)
print(json.dumps(out))
"""


###############################################################################
# 6. Slurm job tools
###############################################################################

@mcp.tool()
@instrumented
def submit_job(
    command: str,
    job_name: str = "hoomd-agent",
    gpu: bool = True,
    gpu_type: str = "",
    cpus: int = 1,
    time_limit: str = "",
    partition: str = "",
    extra_sbatch: str = "",
) -> dict:
    """
    Submit work to a compute node. THE ONLY correct way to run a simulation.

    The server writes an sbatch wrapper into your work directory that purges
    modules, sources the HOOMD conda environment, prints the node/GPU/HOOMD
    version for the record, then runs your command from the work directory.
    Nothing about your command is inspected or rewritten.

    Args:
        command: exactly what to run, e.g.
                 "python sim-init-BD.py --N 500 --phi 0.10 --out init.gsd"
                 Chain stages with "&&" to keep them in one allocation.
        job_name: Slurm job name.
        gpu: request a GPU (default true). False -> CPU partition.
        gpu_type: GPU model to pin, default "v100-sxm2". Pinning matters: an
                  unpinned request can land on a t4 and run ~7-10x slower,
                  which distorts both your walltime and the benchmark.
                  Available: v100-sxm2, v100-pcie, a100, h200, t4.
        cpus: cpus-per-task.
        time_limit: "HH:MM:SS" (GPU partition max 8:00:00; CPU max 2-00:00:00).
                    Default 8:00:00 on GPU, 24:00:00 on CPU.
        extra_sbatch: raw extra #SBATCH lines, newline-separated, e.g.
                      "#SBATCH --mem=64G".

    Returns the job_id. It does NOT wait — poll with job_status and read
    job_output. Nothing here retries or repairs a failed job; that is your job.
    """
    if not STATE["workdir"]:
        return {"ok": False, "error": "no active session — call start_session first"}

    part = partition or (GPU_PARTITION if gpu else CPU_PARTITION)
    tlim = time_limit or ("8:00:00" if gpu else "24:00:00")
    gres = f"#SBATCH --gres=gpu:{gpu_type or GPU_TYPE}:1" if gpu else ""

    script = f"""#!/bin/bash
#SBATCH -J {job_name}
#SBATCH --partition={part}
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task={int(cpus)}
{gres}
#SBATCH -t {tlim}
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err
{extra_sbatch}

echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source {ENV_SCRIPT}
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd {STATE['workdir']}

echo "[mcp] command: {command}"
start=$(date +%s)
{command}
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
"""

    payload = base64.b64encode(script.encode()).decode()
    name = f"job-{int(time.time())}.sbatch"
    res = _sh(
        f"set -e; cd {shlex.quote(STATE['workdir'])}; "
        f"base64 -d > {name} <<'B64EOF'\n{payload}\nB64EOF\n"
        f"sbatch {name}",
        timeout=90,
    )
    if not res["ok"]:
        return {"ok": False, "error": "sbatch failed", "script_file": name, **res}

    m = re.search(r"Submitted batch job (\d+)", res["stdout"])
    if not m:
        return {"ok": False, "error": "could not parse job id", **res}

    jid = m.group(1)
    STATE["jobs"].append(jid)
    return {
        "ok": True,
        "job_id": jid,
        "job_script": f"{STATE['workdir']}/{name}",
        "stdout_file": f"slurm-{jid}.out",
        "stderr_file": f"slurm-{jid}.err",
        "partition": part,
        "gres": gres or "none",
        "time_limit": tlim,
        "next": "poll job_status(job_id); then job_output(job_id)",
    }


def _query_job(job_id: str) -> dict:
    """squeue first, sacct second. Shared by job_status and watch_job."""
    jid = re.sub(r"[^0-9_.]", "", job_id)
    if not jid:
        return {"ok": False, "error": "invalid job id"}

    live = _sh(f"squeue -j {jid} -h -o '%T|%M|%L|%R|%b' 2>/dev/null", timeout=45)
    if live["stdout"].strip():
        f = live["stdout"].strip().split("|")
        return {
            "ok": True, "job_id": jid, "source": "squeue", "state": f[0],
            "elapsed": f[1] if len(f) > 1 else "", "time_left": f[2] if len(f) > 2 else "",
            "reason_or_node": f[3] if len(f) > 3 else "", "gres": f[4] if len(f) > 4 else "",
            "finished": False,
        }

    acct = _sh(
        f"sacct -j {jid} -X -P -n --format=State,Elapsed,ElapsedRaw,TotalCPU,MaxRSS,ReqTRES,NodeList,ExitCode",
        timeout=60,
    )
    line = acct["stdout"].strip().splitlines()
    if not line:
        return {"ok": False, "job_id": jid, "error": "job unknown to squeue and sacct"}
    f = line[0].split("|")
    return {
        "ok": True, "job_id": jid, "source": "sacct", "state": f[0],
        "elapsed": f[1] if len(f) > 1 else "", "elapsed_s": f[2] if len(f) > 2 else "",
        "total_cpu": f[3] if len(f) > 3 else "", "max_rss": f[4] if len(f) > 4 else "",
        "req_tres": f[5] if len(f) > 5 else "", "node": f[6] if len(f) > 6 else "",
        "exit_code": f[7] if len(f) > 7 else "", "finished": True,
    }


@mcp.tool()
@instrumented
def job_status(job_id: str) -> dict:
    """
    Status of one job. Checks the live queue first, then Slurm accounting, so it
    still works after the job has finished (plain `squeue` returns nothing for a
    completed job, which is why you should use this instead).

    States you care about: PENDING, RUNNING, COMPLETED, FAILED, TIMEOUT,
    OUT_OF_MEMORY, CANCELLED. Poll at a sensible interval — a gel run takes
    minutes to hours, so polling every few seconds only burns your own tokens.
    Use watch_job if you want the server to do the waiting.
    """
    return _query_job(job_id)


@mcp.tool()
@instrumented
def job_output(job_id: str, tail_lines: int = 120, stream: str = "both") -> dict:
    """
    Read a job's Slurm stdout/stderr from your work directory. Tail-limited by
    default because HOOMD logs get large — raise tail_lines when you need more,
    or read_file the slurm-<id>.out path directly.

    Interpreting the output is entirely up to you: this tool does no error
    classification and will not suggest fixes.

    Args:
        job_id: numeric job id.
        tail_lines: lines from the end of each stream (default 120).
        stream: "out" | "err" | "both".
    """
    if not STATE["workdir"]:
        return {"ok": False, "error": "no active session"}
    jid = re.sub(r"[^0-9_.]", "", job_id)
    n = max(1, int(tail_lines))

    parts = []
    if stream in ("out", "both"):
        parts.append(f"echo '===== slurm-{jid}.out ====='; tail -n {n} slurm-{jid}.out 2>&1")
    if stream in ("err", "both"):
        parts.append(f"echo '===== slurm-{jid}.err ====='; tail -n {n} slurm-{jid}.err 2>&1")

    res = _sh(f"cd {shlex.quote(STATE['workdir'])} && " + " ; ".join(parts), timeout=60)
    text, clipped = _clip(res["stdout"])
    return {"ok": True, "job_id": jid, "truncated": clipped, "output": text}


@mcp.tool()
@instrumented
def watch_job(job_id: str, until: str = "finished", max_wait_s: int = 90, poll_s: int = 15) -> dict:
    """
    Wait for a job, with a hard bound. Returns as soon as the target state is
    reached, or when max_wait_s expires — whichever comes first.

    This exists so you do not spend 30 conversational turns calling job_status
    on a PENDING job. It is deliberately NOT the old unbounded 8-hour poll: for
    a long gelation run, call this once, get "timed_out", and go do something
    else (or come back later).

    Hard-capped at HOOMD_MCP_MAX_WATCH_S (default 90 s) because MCP clients cut
    off a single tool call before that: Claude Code stops at 120 s and moves the
    call to the background, so a larger wait silently loses you the result. A
    value above the cap is clamped, not rejected, and the reply says so.

    Args:
        job_id: numeric job id.
        until: "finished" (default) or "running" (returns once it leaves PENDING).
        max_wait_s: 10 to MAX_WATCH_S (default 90); larger values are clamped.
        poll_s: 5-60, default 15.
    """
    requested_wait = int(max_wait_s)
    max_wait_s = max(10, min(requested_wait, MAX_WATCH_S))
    poll_s = max(5, min(int(poll_s), 60))
    started = time.time()
    terminal = {"COMPLETED", "FAILED", "TIMEOUT", "CANCELLED", "OUT_OF_MEMORY",
                "NODE_FAIL", "PREEMPTED", "BOOT_FAIL", "DEADLINE"}

    status = _query_job(job_id)
    while True:
        if not status.get("ok"):
            return {"ok": False, "job_id": job_id, "status": status,
                    "waited_s": round(time.time() - started, 1)}
        state = str(status.get("state", "")).upper()
        done = status.get("finished") or state in terminal
        if done or (until == "running" and state == "RUNNING"):
            return {"ok": True, "job_id": job_id, "state": state, "timed_out": False,
                    "waited_s": round(time.time() - started, 1), "status": status}
        if time.time() - started + poll_s > max_wait_s:
            out = {"ok": True, "job_id": job_id, "state": state, "timed_out": True,
                   "waited_s": round(time.time() - started, 1), "status": status,
                   "hint": "still not there; check back later with job_status"}
            if requested_wait > MAX_WATCH_S:
                out["clamped"] = (f"max_wait_s={requested_wait} was clamped to {MAX_WATCH_S}; "
                                  "longer single calls exceed the MCP client timeout")
            return out
        time.sleep(poll_s)
        status = _query_job(job_id)


###############################################################################

if __name__ == "__main__":
    mcp.run(transport="stdio")
