#!/usr/bin/env python3
"""Safety, audit and usage-control hook for UAE Advisor OS.

Modes (first CLI argument):
  pre            PreToolUse: ask before write/send/publish-style MCP calls, protect
                 secrets, and enforce the per-session tool-call budget.
  post           PostToolUse: append a one-line audit record (no tool output stored).
  subagent_stop  SubagentStop: log which specialist finished.

Uses only the Python standard library. Any internal error fails open for logging
but never silently allows a blocked action: blocking decisions are made before
anything that can fail.
"""
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

DUBAI = timezone(timedelta(hours=4))
PROJECT = os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd())
LOG_DIR = os.path.join(PROJECT, "data", "logs")
LIMITS_FILE = os.path.join(PROJECT, "config", "usage-limits.yaml")

# MCP tool-name fragments that indicate an outbound or state-changing action.
WRITE_VERBS = re.compile(
    r"(send|reply|forward|draft|create|update|edit|delete|trash|remove|publish|post|"
    r"schedule|share|upload|invite|respond|apply|merge|deploy|label|mark|move|copy|"
    r"append|insert|clear|write|rename|restore|resolve|comment|refund|pay|outbound|"
    r"execute_sql$|batch_call|transition)",
    re.IGNORECASE,
)
READ_ONLY_HINTS = re.compile(r"(readonly|read_only|_get|get_|list|search|fetch|read|query|describe)", re.I)
SECRET_PATHS = re.compile(r"(^|/)(\.env(\..*)?|secrets/|.*\.pem$|.*credentials.*\.json$)")


def now():
    return datetime.now(DUBAI)


def load_limit(key, default):
    try:
        with open(LIMITS_FILE, encoding="utf-8") as fh:
            for line in fh:
                m = re.match(rf"\s*{re.escape(key)}\s*:\s*(\d+)", line)
                if m:
                    return int(m.group(1))
    except OSError:
        pass
    return default


def log(name, record):
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        path = os.path.join(LOG_DIR, f"{name}-{now():%Y-%m-%d}.jsonl")
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError:
        pass


def decide(decision, reason):
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": reason,
        }
    }))
    sys.exit(0)


def is_outbound_mcp(tool):
    if not tool.startswith("mcp__"):
        return False
    action = tool.split("__")[-1]
    if READ_ONLY_HINTS.search(action) and not WRITE_VERBS.search(action):
        return False
    return bool(WRITE_VERBS.search(action))


def pre(event):
    tool = event.get("tool_name", "")
    tin = event.get("tool_input", {}) or {}
    session = event.get("session_id", "unknown")

    # 1. Secrets: never write credentials into the project.
    path = str(tin.get("file_path", ""))
    if tool in ("Write", "Edit") and SECRET_PATHS.search(path):
        decide("deny", "Credentials must not be stored in project files (CLAUDE.md §5.4).")

    # 2. Outbound / state-changing connector calls need the owner's approval.
    if is_outbound_mcp(tool):
        log("tool-audit", {"ts": now().isoformat(), "session": session, "event": "approval_requested", "tool": tool})
        decide("ask", f"{tool} may change an external system or contact someone. "
                      "Owner approval is required (CLAUDE.md §5.2).")

    # 3. Usage control: per-session tool-call budget.
    limit = load_limit("max_tool_calls_per_session", 400)
    counter = os.path.join(LOG_DIR, f".calls-{session}")
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        count = int(open(counter).read() or 0) if os.path.exists(counter) else 0
        count += 1
        with open(counter, "w") as fh:
            fh.write(str(count))
    except (OSError, ValueError):
        count = 0
    if count > limit:
        decide("deny", f"Session tool-call budget of {limit} reached (config/usage-limits.yaml). "
                       "Stop, save a partial result and report it.")
    sys.exit(0)


def post(event):
    tin = event.get("tool_input", {}) or {}
    summary = {k: (str(v)[:160]) for k, v in tin.items() if k in ("file_path", "url", "query", "command", "subagent_type", "description")}
    log("tool-audit", {
        "ts": now().isoformat(),
        "session": event.get("session_id", "unknown"),
        "event": "tool_used",
        "tool": event.get("tool_name", ""),
        "input": summary,
    })
    sys.exit(0)


def subagent_stop(event):
    log("tool-audit", {
        "ts": now().isoformat(),
        "session": event.get("session_id", "unknown"),
        "event": "subagent_stop",
        "agent_type": event.get("agent_type", ""),
    })
    sys.exit(0)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "pre"
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        sys.exit(0)
    {"pre": pre, "post": post, "subagent_stop": subagent_stop}.get(mode, pre)(event)


if __name__ == "__main__":
    main()
