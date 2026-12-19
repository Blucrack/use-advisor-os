# Phase 1 — Environment audit

Audit time: 2026-12-19 15:25 Asia/Dubai. Performed from a Claude Code cloud session linked to the
owner's MacBook Air. Nothing below has been functionally tested unless the "Tested" column says so.

## Runtime

| Item | Finding | Tested |
|---|---|---|
| Claude Code (cloud session) | v2.1.353, Linux, Node 22, Python 3.13 | Yes (version command) |
| Owner's computer | MacBook Air (Apple silicon, macOS), Claude desktop app 19.39161.4 | Yes (device info) |
| Claude Code CLI on the Mac | Not checked: no shell on the Mac yet | No |
| Python 3 on the Mac | Not checked; required by the guard hook | No |
| Local MCP servers on the Mac | None reported by the desktop app | Yes (device info) |
| Project repository | None attached before this work; new private repo chosen by owner | — |
| Existing research repos | Blucrack/uae-real-estate-research, Blucrack/uae-real-estate-investment-research (private) | Listed only |
| Mac folders of note | `~/Claude Code` (granted), `~/Bitrix24` (suggests Bitrix24 CRM; not confirmed) | Listed only |

## Claude Code features relied on (from current official docs)

- Project subagents in `.claude/agents/*.md` with frontmatter `name`, `description`, `tools`,
  `disallowedTools`, `model`, `effort`, `maxTurns`, `color`.
- Master agent as the main session: `claude --agent chief-of-staff`; its `tools` field
  `Agent(property-intel, ...)` limits which subagents it may spawn.
- Waiting for subagents: `CLAUDE_CODE_FORK_SUBAGENT=0` in `.claude/settings.json`.
- Nesting off: `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1` (specialists cannot spawn agents).
- Hooks: PreToolUse / PostToolUse / SubagentStop running `.claude/hooks/guard.py`.
- Docs: https://code.claude.com/docs/en/sub-agents

## Connectors on the owner's claude.ai account

| Connector | State on 2026-12-19 | Relevant to | Tested |
|---|---|---|---|
| Google Calendar | connected | Agent 3 | No |
| Gmail | connected | Agent 3 | No |
| Google Drive / Sheets / Docs / Slides | connected | Agents 3, 5 | No |
| Notion | connected | Agent 3 (tasks/notes), storage option | No |
| Metricool | connected | Agent 4 (analytics if Instagram linked there) | No |
| Canva, Adobe | connected | Agent 4 (visuals, later) | No |
| BigQuery, Snowflake, Supabase | connected | Possible structured storage later | No |
| Amplitude, Atlassian, ElevenLabs | connected | Not needed now | No |
| Slack | connection incomplete | Report delivery option | — |
| Zoho Mail | connection incomplete | Possibly Agent 3 | — |
| GitHub (MCP) | connection incomplete | — | — |
| Hex, definite | needs reconnect | Not needed now | — |

## Plugins enabled

Instagram (DMs/comments/posts, needs Instagram sign-in), HasData (web search/scrape; needs an API
key; real-estate endpoints are US portals only), Small Business, Data, Market Researcher, Obsidian,
Headroom, Task Observer, Claude Code Setup, GitHub.

## Not available / not found

- Property Monitor: EXCLUDED by owner decision (promise to the provider).
- No connector or API for GenieMap (access granted, route untested), DXBinteract, Bayut, Property Finder,
  DLD, ADREC/DARI. Public pages only until the owner provides licensed access.
- CRM is Bitrix24 (owner confirmed). No connector yet.
- Instagram analytics: Metricool (owner confirmed), untested.
- GitHub repository creation from this session was refused by the platform; the owner creates
  the empty repo once (see README).
