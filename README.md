# UAE Advisor OS

A Claude Code multi-agent system for a UAE (Dubai / Abu Dhabi) real estate investment advisor:
five specialist agents and a Chief of Staff that writes a daily executive report.

Status: **Phases 1–3 done** (environment audit; agents and rules; storage, templates and
orchestration).
No connector, API or automation has been tested yet. See `docs/phase-1-environment-audit.md`.

## Layout

```
CLAUDE.md                      shared objectives, research standard, operating rules
.claude/agents/                chief-of-staff + 5 specialists
.claude/settings.json          permissions, env (Asia/Dubai, wait-for-subagents), hooks
.claude/hooks/guard.py         approval prompts for outbound actions, budget, audit log
config/                        connectors registry, targets, watchlists, usage limits
data/                          research, reports, decisions, logs, knowledge, inputs
docs/                          audit and architecture
scripts/advisor.py             findings ledger (validate, dedupe, supersede), run lock/log, report check
scripts/run-daily.sh           unattended runner: timeout, turn/spend caps, one retry
templates/                     daily report, research note, pending draft
schemas/finding.schema.json    finding record schema
.claude/skills/daily-cycle/    /daily-cycle entry point for ordinary sessions
tests/                         python3 -m unittest discover -s tests
```

## Run (after Phase 3–5)

```bash
cd ~/"Claude Code/uae-advisor-os"
claude --agent chief-of-staff "Run today's daily cycle"
# a single specialist:
claude "Use the macro-intel agent for today's briefing"
```

## Requirements on the Mac

- Claude Code CLI (`claude --version`), signed in.
- `python3` on PATH (used by the guard hook).
- Accept the workspace-trust prompt on first run so hooks and settings load.

## Security

Credentials live in `.env` (git-ignored), the macOS keychain, or claude.ai connectors. Client data
in `data/inputs/`, performance research and logs is git-ignored and stays on the Mac.
