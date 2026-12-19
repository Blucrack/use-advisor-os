# Architecture

```
                    owner
                      │  approves drafts / decisions
                      ▼
            ┌───────────────────┐
            │  chief-of-staff   │  main session: claude --agent chief-of-staff
            │  (Master, Opus)   │  verify · dedupe · connect · prioritise · report
            └─────────┬─────────┘
       spawns in parallel and waits (Agent tool, depth 1)
  ┌──────────┬────────┴───┬──────────────┬───────────────┐
  ▼          ▼            ▼              ▼               ▼
property-  macro-     performance-   social-media-   strategy-
intel      intel      planning       intel           finance
(Sonnet)   (Sonnet)   (Sonnet)       (Sonnet)        (Opus)
  │          │            │              │               │
  └──────────┴──── data/research/<agent>/ (md + findings.jsonl) ───┘
                              │
                 data/reports/daily/YYYY-MM-DD.md
```

## Layers

| Layer | Where | Purpose |
|---|---|---|
| Rules | `CLAUDE.md` | Objectives, evidence standard, hard limits, storage conventions |
| Agents | `.claude/agents/` | One file per agent: role, sources, procedure, outputs, prohibitions |
| Guardrails | `.claude/settings.json`, `.claude/hooks/guard.py` | Permission allow/deny, approval prompts for outbound tools, tool-call budget, audit log |
| Connectors | `config/connectors.yaml` | Registry of sources and their tested status; MCP, API, browser or file |
| Configuration | `config/*.yaml` | Targets, watchlists, usage limits |
| Storage | `data/` | Research, findings ledgers, reports, decisions, logs, knowledge, owner inputs |

## Connector model

Each source is reached in one of four ways, in this order of preference:
1. **MCP connector** (claude.ai connectors or project `.mcp.json`), read tools only.
2. **Official API** with a key from the environment (`.env`, never committed).
3. **Authorised browser access** through the owner's own signed-in session, read-only.
4. **File drop**: owner exports into `data/inputs/<source>/`.

## Cost controls

Sonnet for the four collection agents, Opus only for strategy and the Master; `maxTurns` per
agent; one retry max; nesting disabled; tool-call budget enforced by the hook; specialists return
short summaries so the Master's context stays small.

## Open design items for Phase 3

Report template file, findings JSON schema validator and dedupe script, `/daily-cycle` skill as
an alternative entry point, knowledge-base seeding, log rotation.
