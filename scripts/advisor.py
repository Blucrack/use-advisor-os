#!/usr/bin/env python3
"""UAE Advisor OS storage and run-control tool (Python standard library only).

Agents call this instead of editing ledgers by hand, so every record is validated,
deduplicated and timestamped the same way.

  python3 scripts/advisor.py today
  python3 scripts/advisor.py finding add --agent property < finding.json   (one JSON object or JSONL)
  python3 scripts/advisor.py finding validate [--agent property]
  python3 scripts/advisor.py finding recent --agent property [--days 7]
  python3 scripts/advisor.py finding keys [--days 3]                          (recently reported dedupe keys, all agents)
  python3 scripts/advisor.py run start [--rerun]
  python3 scripts/advisor.py run finish --run-id ID --status complete|partial|failed
                                       [--agents-completed N] [--retries N] [--report PATH] [--note TEXT]
  python3 scripts/advisor.py report check PATH
  python3 scripts/advisor.py decision add --text TEXT [--by owner|system] [--status open]

Exit codes: 0 ok, 1 validation error, 2 usage error, 3 blocked by a guard (duplicate run,
daily run limit, active lock).
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

DUBAI = timezone(timedelta(hours=4))
ROOT = os.path.abspath(os.environ.get("ADVISOR_ROOT") or os.path.join(os.path.dirname(__file__), ".."))
DATA = os.path.join(ROOT, "data")
AGENTS = ("property", "macro", "performance", "social", "strategy")
CLASSES = ("verified_fact", "reported_fact", "estimate", "unconfirmed_offer", "analysis")
CONFIDENCE = ("high", "medium", "low")
REQUIRED = ("claim", "class", "source_name", "retrieved_at", "published_at",
            "confidence", "confidence_reason", "dedupe_key")
KEY_RE = re.compile(r"^[a-z0-9.-]+\|[a-z0-9.-]+\|[a-z0-9.-]+$")
ISO_DUBAI_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?\+04:00$")
REPORT_SECTIONS = (
    "Executive summary",
    "Most important market developments",
    "Top property opportunities",
    "Macro and institutional investment intelligence",
    "Priority clients and tasks",
    "Social media opportunities",
    "Strategic and financial recommendations",
    "Three highest-priority actions for today",
    "Missing data, uncertainties and risks",
    "Reliable source references",
)
LOCK_STALE_HOURS = 3


# ---------- helpers ----------
def now():
    return datetime.now(DUBAI)


def today():
    return now().strftime("%Y-%m-%d")


def ledger_path(agent):
    return os.path.join(DATA, "research", agent, "findings.jsonl")


def read_jsonl(path):
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise SystemExit(f"{path}:{n}: invalid JSON ({exc})")
    return rows


def append_jsonl(path, record):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def load_limit(key, default):
    try:
        with open(os.path.join(ROOT, "config", "usage-limits.yaml"), encoding="utf-8") as fh:
            for line in fh:
                m = re.match(rf"\s*{re.escape(key)}\s*:\s*(\d+)", line)
                if m:
                    return int(m.group(1))
    except OSError:
        pass
    return default


def norm(text):
    return re.sub(r"[^a-z0-9.%]+", " ", str(text).lower()).strip()


def emit(obj, code=0):
    print(json.dumps(obj, ensure_ascii=False, indent=1))
    sys.exit(code)


# ---------- findings ----------
def validate_finding(f, agent=None):
    errors = []
    for k in REQUIRED:
        if f.get(k) in (None, ""):
            errors.append(f"missing {k}")
    if agent and f.get("agent") not in (None, agent):
        errors.append(f"agent is {f.get('agent')!r}, expected {agent!r}")
    if f.get("class") and f["class"] not in CLASSES:
        errors.append(f"class must be one of {CLASSES}")
    if f.get("confidence") and f["confidence"] not in CONFIDENCE:
        errors.append(f"confidence must be one of {CONFIDENCE}")
    if f.get("dedupe_key") and not KEY_RE.match(f["dedupe_key"]):
        errors.append("dedupe_key must look like entity|metric|period (lower-case, a-z0-9.-)")
    if f.get("retrieved_at") and not ISO_DUBAI_RE.match(f["retrieved_at"]):
        errors.append("retrieved_at must be ISO 8601 with +04:00")
    url = f.get("source_url")
    if url:
        if not re.match(r"^https?://", url):
            errors.append("source_url must start with http(s)://")
    elif not f.get("source_file") and f.get("class") != "analysis":
        errors.append("source_url or source_file is required (only analysis may omit both)")
    if f.get("class") == "estimate" and not f.get("calc"):
        errors.append("estimate needs calc (formula and inputs)")
    if len(str(f.get("claim", ""))) < 10:
        errors.append("claim too short")
    return errors


def next_id(agent, rows):
    stamp = now().strftime("%Y%m%d")
    prefix = f"{agent}-{stamp}-"
    n = max([int(r["id"].rsplit("-", 1)[1]) for r in rows if str(r.get("id", "")).startswith(prefix)] or [0])
    return f"{prefix}{n + 1}"


def add_findings(agent, payload):
    payload = payload.strip()
    if not payload:
        emit({"error": "no input"}, 2)
    try:
        items = [json.loads(payload)] if payload.startswith("{") and "\n{" not in payload else \
            [json.loads(l) for l in payload.splitlines() if l.strip()]
    except json.JSONDecodeError as exc:
        emit({"error": f"invalid JSON: {exc}"}, 1)
    path = ledger_path(agent)
    rows = read_jsonl(path)
    results, failed = [], False
    for f in items:
        f.setdefault("agent", agent)
        f.setdefault("published_at", "unknown")
        errs = validate_finding(f, agent)
        if errs:
            failed = True
            results.append({"status": "rejected", "claim": f.get("claim", "")[:80], "errors": errs})
            continue
        same_key = [r for r in rows if r.get("dedupe_key") == f["dedupe_key"]]
        latest = same_key[-1] if same_key else None
        if latest and norm(latest.get("claim")) == norm(f["claim"]) and latest.get("value") == f.get("value"):
            results.append({"status": "duplicate", "existing_id": latest["id"], "dedupe_key": f["dedupe_key"]})
            continue
        f["id"] = next_id(agent, rows)
        if latest:
            f["supersedes"] = latest["id"]
        f["recorded_at"] = now().isoformat(timespec="seconds")
        append_jsonl(path, f)
        rows.append(f)
        results.append({"status": "superseded" if latest else "added", "id": f["id"],
                        "supersedes": f.get("supersedes"), "dedupe_key": f["dedupe_key"]})
    emit({"agent": agent, "results": results}, 1 if failed else 0)


def validate_ledgers(agents):
    report, bad = {}, 0
    for a in agents:
        rows = read_jsonl(ledger_path(a))
        ids, problems = set(), []
        for r in rows:
            errs = validate_finding(r, a)
            if r.get("id") in ids:
                errs.append("duplicate id")
            ids.add(r.get("id"))
            if r.get("supersedes") and r["supersedes"] not in ids:
                errs.append(f"supersedes unknown id {r['supersedes']}")
            if errs:
                problems.append({"id": r.get("id"), "errors": errs})
        bad += len(problems)
        report[a] = {"records": len(rows), "problems": problems}
    emit(report, 1 if bad else 0)


def recent(agent, days):
    cutoff = (now() - timedelta(days=days)).isoformat()
    rows = [r for r in read_jsonl(ledger_path(agent)) if r.get("recorded_at", r.get("retrieved_at", "")) >= cutoff]
    emit({"agent": agent, "days": days, "findings": rows})


def recent_keys(days):
    cutoff = (now() - timedelta(days=days)).isoformat()
    out = {}
    for a in AGENTS:
        latest = {}
        for r in read_jsonl(ledger_path(a)):
            if r.get("recorded_at", r.get("retrieved_at", "")) >= cutoff:
                latest[r["dedupe_key"]] = {"id": r["id"], "claim": r["claim"][:140]}
        out[a] = latest
    emit({"days": days, "keys": out})


# ---------- runs ----------
def runs_path():
    return os.path.join(DATA, "logs", "runs.jsonl")


def lock_path():
    return os.path.join(DATA, "logs", "run.lock")


def run_start(rerun):
    d = today()
    report = os.path.join(DATA, "reports", "daily", f"{d}.md")
    lock = lock_path()
    if os.path.exists(lock):
        age_h = (now().timestamp() - os.path.getmtime(lock)) / 3600
        if age_h < LOCK_STALE_HOURS:
            emit({"blocked": "another run is in progress", "lock": open(lock).read().strip(),
                  "age_hours": round(age_h, 2)}, 3)
    starts_today = [r for r in read_jsonl(runs_path())
                    if r.get("status") == "started" and str(r.get("run_id", "")).startswith(d)]
    limit = load_limit("max_runs_per_day", 2)
    if len(starts_today) >= limit:
        emit({"blocked": f"daily run limit {limit} reached", "runs_today": len(starts_today)}, 3)
    if os.path.exists(report):
        if not rerun:
            emit({"blocked": "report for today already exists; pass --rerun to write a new version",
                  "report": os.path.relpath(report, ROOT)}, 3)
        v = 2
        while os.path.exists(os.path.join(DATA, "reports", "daily", f"{d}-r{v}.md")):
            v += 1
        report = os.path.join(DATA, "reports", "daily", f"{d}-r{v}.md")
    run_id = f"{d}-{now():%H%M%S}"
    os.makedirs(os.path.dirname(lock), exist_ok=True)
    with open(lock, "w") as fh:
        fh.write(run_id)
    rec = {"run_id": run_id, "status": "started", "started_at": now().isoformat(timespec="seconds"),
           "report": os.path.relpath(report, ROOT)}
    append_jsonl(runs_path(), rec)
    prev = sorted(f for f in os.listdir(os.path.join(DATA, "reports", "daily")) if f.endswith(".md") and f[:10] < d)
    rec["previous_reports"] = [os.path.join("data/reports/daily", f) for f in prev[-3:]]
    emit(rec)


def run_finish(a):
    rec = {"run_id": a.run_id, "status": a.status, "finished_at": now().isoformat(timespec="seconds"),
           "agents_completed": a.agents_completed, "retries": a.retries, "report": a.report, "note": a.note}
    append_jsonl(runs_path(), rec)
    lock = lock_path()
    if os.path.exists(lock) and open(lock).read().strip() == a.run_id:
        os.remove(lock)
    emit(rec)


# ---------- reports ----------
def report_check(path):
    if not os.path.exists(path):
        emit({"ok": False, "errors": [f"{path} not found"]}, 1)
    text = open(path, encoding="utf-8").read()
    errors, headings = [], re.findall(r"^##\s+(?:\d+\.\s*)?(.+?)\s*$", text, re.M)
    for i, sec in enumerate(REPORT_SECTIONS, 1):
        if not any(h.lower().startswith(sec.lower()) for h in headings):
            errors.append(f"missing section {i}: {sec}")
    for field in ("Date", "Run ID", "Agents completed"):
        if not re.search(rf"\*\*{field}\*\*", text):
            errors.append(f"missing header field {field}")
    if "{{" in text:
        errors.append("unfilled template placeholders remain")
    refs = text.split("Reliable source references", 1)[-1]
    if not re.search(r"https?://", refs):
        errors.append("no source URLs in section 10")
    labels = len(re.findall(r"\[(FACT|EST|UNCONFIRMED|ANALYSIS)\]", text))
    if labels == 0:
        errors.append("no [FACT]/[EST]/[UNCONFIRMED]/[ANALYSIS] labels found")
    emit({"ok": not errors, "errors": errors, "evidence_labels": labels}, 1 if errors else 0)


# ---------- decisions ----------
def decision_add(text, by, status):
    path = os.path.join(DATA, "decisions", "decisions.md")
    line = f"{today()} | {text.replace('|', '/')} | {by} | - | {status}\n"
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(line)
    emit({"added": line.strip()})


def main():
    p = argparse.ArgumentParser(description="UAE Advisor OS storage and run control")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("today")

    f = sub.add_parser("finding").add_subparsers(dest="action", required=True)
    fa = f.add_parser("add"); fa.add_argument("--agent", required=True, choices=AGENTS); fa.add_argument("--file")
    fv = f.add_parser("validate"); fv.add_argument("--agent", choices=AGENTS)
    fr = f.add_parser("recent"); fr.add_argument("--agent", required=True, choices=AGENTS); fr.add_argument("--days", type=int, default=7)
    fk = f.add_parser("keys"); fk.add_argument("--days", type=int, default=3)

    r = sub.add_parser("run").add_subparsers(dest="action", required=True)
    rs = r.add_parser("start"); rs.add_argument("--rerun", action="store_true")
    rf = r.add_parser("finish")
    rf.add_argument("--run-id", required=True)
    rf.add_argument("--status", required=True, choices=("complete", "partial", "failed"))
    rf.add_argument("--agents-completed", type=int, default=0)
    rf.add_argument("--retries", type=int, default=0)
    rf.add_argument("--report", default="")
    rf.add_argument("--note", default="")

    rc = sub.add_parser("report").add_subparsers(dest="action", required=True)
    rcc = rc.add_parser("check"); rcc.add_argument("path")

    d = sub.add_parser("decision").add_subparsers(dest="action", required=True)
    da = d.add_parser("add"); da.add_argument("--text", required=True)
    da.add_argument("--by", default="system"); da.add_argument("--status", default="open")

    a = p.parse_args()
    if a.cmd == "today":
        emit({"date": today(), "time": now().strftime("%H:%M"), "iso": now().isoformat(timespec="seconds"),
              "weekday": now().strftime("%A")})
    if a.cmd == "finding":
        if a.action == "add":
            payload = open(a.file, encoding="utf-8").read() if a.file else sys.stdin.read()
            add_findings(a.agent, payload)
        if a.action == "validate":
            validate_ledgers([a.agent] if a.agent else AGENTS)
        if a.action == "recent":
            recent(a.agent, a.days)
        if a.action == "keys":
            recent_keys(a.days)
    if a.cmd == "run":
        run_start(a.rerun) if a.action == "start" else run_finish(a)
    if a.cmd == "report":
        report_check(a.path)
    if a.cmd == "decision":
        decision_add(a.text, a.by, a.status)


if __name__ == "__main__":
    main()
