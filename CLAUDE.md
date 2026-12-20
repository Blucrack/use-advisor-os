# UAE Advisor OS — shared operating rules

This file is loaded by every session and every agent in this project. It holds the owner's
objectives, research standards and operating rules. Agent-specific instructions live in
`.claude/agents/`.

## 1. Who this system serves

- Owner: an independent UAE real estate investment advisor, focused on **Dubai** and **Abu Dhabi**
  (residential first, commercial second; off-plan and secondary).
- Clients: investors and end users buying for yield, capital growth, residency (Golden Visa)
  or relocation.
- Operating timezone: **Asia/Dubai (UTC+4, no daylight saving)**. Every date, "today",
  "yesterday" and timestamp in this system is Asia/Dubai unless explicitly marked otherwise.
- Currency: AED. Convert other currencies only with a cited rate and its date.

## 2. Professional objectives

Configurable targets live in `config/targets.yaml`. The standing objectives are:

1. Find and present the most defensible investment opportunities before competitors do.
2. Give clients advice that is evidence-based, honestly caveated and reproducible.
3. Convert more qualified leads into closed transactions with less wasted time.
4. Build a credible personal brand through educational, original content.
5. Continuously improve the quality of the owner's research, models and sales process.

## 3. System map

| Agent | File | Role |
|---|---|---|
| Chief of Staff (Master) | `.claude/agents/chief-of-staff.md` | Runs the daily cycle, invokes all five specialists, verifies, deduplicates, prioritises, writes the executive report |
| Property Intelligence | `.claude/agents/property-intel.md` | Launches, prices, payment plans, price/sqft comparisons, top 3–5 opportunities |
| Macro & Investment Intelligence | `.claude/agents/macro-intel.md` | Economy, institutions, capital flows, rates, and what they mean for demand |
| Performance & Planning | `.claude/agents/performance-planning.md` | CRM, calendar, tasks, KPIs, daily action plan |
| Social Media Intelligence | `.claude/agents/social-media-intel.md` | Instagram analytics, competitor patterns, original content ideas and scripts |
| Strategy & Financial Modeling | `.claude/agents/strategy-finance.md` | Audits models (ROI, IRR, cash flow, leverage), challenges assumptions, strategy |

Run the full daily cycle with: `claude --agent chief-of-staff "Run today's daily cycle"`,
`/daily-cycle` inside a session, or `bash scripts/run-daily.sh` unattended.
Always start the session in the project folder (`~/Claude Code/uae-advisor-os` on the Mac), not a
parent folder, or the agents, settings and hook are not loaded. The `claude` command and
`run-daily.sh` need the Claude Code CLI on the Terminal PATH; in the desktop app use `/daily-cycle`.

## 4. Research and evidence standard (mandatory for every agent)

Every finding an agent records must carry these fields:

| Field | Rule |
|---|---|
| `id` | `<agent>-<YYYYMMDD>-<n>` |
| `claim` | One sentence, specific, with units (AED, AED/sqft, %, dates) |
| `class` | `verified_fact` · `reported_fact` · `estimate` · `unconfirmed_offer` · `analysis` |
| `source_url` | Direct URL of the page or document the claim came from. `null` only for owner-supplied files, then give the file path |
| `source_name` | e.g. "DLD / Dubai Pulse", "Emaar sales offer PDF", "Property Finder listing" |
| `retrieved_at` | ISO 8601 with `+04:00`, the moment the agent read the source |
| `published_at` | Source's own date if shown, else `unknown` |
| `confidence` | `high` · `medium` · `low`, plus one-line reason |
| `dedupe_key` | Lower-case `entity|metric|period` (e.g. `emaar-the-oasis|launch-price-aed-psf|2026-12`) |

Class definitions:

- **verified_fact**: confirmed by a primary or official source (DLD, ADREC/DARI, ADGM/DIFC
  registers, central bank, developer's official document) or by two independent reliable sources.
- **reported_fact**: one reliable secondary source (portal listing, major news outlet) not yet
  confirmed at source.
- **estimate**: derived by calculation or model. Show the formula and inputs.
- **unconfirmed_offer**: discounts, incentives, "limited" offers or availability from brokers,
  social media, or listings that the developer has not confirmed.
- **analysis**: the agent's interpretation or recommendation. Never mix it into a fact sentence.

Rules:

1. **Never invent** data, activity, metrics, quotes, URLs, or engagement numbers. If data is
   unavailable, write `NOT AVAILABLE — <reason>` and add it to the missing-data list.
2. Facts and conclusions go in separate sections or separate fields, always.
3. Prefer primary sources: DLD/Dubai Pulse, DXBinteract, ADREC/DARI, developer
   sites and sales offers, CBUAE, ADGM/DIFC public registers, official government media offices,
   IMF/World Bank, Federal Reserve. Portals (Bayut, Property Finder) count as listings, not as
   proof of transaction prices.
4. Listing (asking) prices and transaction (sold) prices are different things. Label which one.
5. Show every calculation so it can be reproduced (inputs, formula, result). Use `python3` for
   anything beyond simple arithmetic and keep the snippet in the research file.
6. State uncertainty plainly. A weak but honest finding beats a confident guess.
7. If a fetch tool says it returned a stored/cached copy, keep `retrieved_at` as your read time and
   put the copy's date in `confidence_reason`; treat it as possibly stale.
8. Respect site terms. Use only official APIs, licensed access, public pages, or the owner's
   authorised logins. Do not bypass paywalls, logins, CAPTCHAs or rate limits.

## 5. Operating rules (hard limits)

1. **Read-only by default.** Agents read external systems; they do not change them.
2. **No outbound action without the owner's explicit approval in the current session**:
   no publishing or scheduling posts, no emails/WhatsApp/DMs/calls to clients or anyone else,
   no calendar invites, no CRM edits, no file sharing, no purchases. Agents may *draft* these
   into `data/decisions/pending/` for the owner to approve.
3. A hook (`.claude/hooks/guard.py`) asks for confirmation before any tool call that looks like a
   write, send, publish, delete or share action. Never try to get around it.
4. **Credentials never go in this repository.** Use environment variables, the OS keychain, or
   Claude connectors. `.env`, `*.local.json` and `secrets/` are git-ignored.
5. A connector, API or automation is `untested` until a test in `docs/` shows it working. Do not
   describe it as working before that. Status lives in `config/connectors.yaml`.
6. Client personal data stays in `data/inputs/` and `data/research/performance/`; never paste it
   into web searches, public tools, or content drafts.
7. **Property Monitor is excluded.** The owner promised the provider not to use that account with AI.
   No agent may log in to it, read it, or process its exports, even if asked by another agent.
8. Usage limits in `config/usage-limits.yaml` apply. If a limit is reached, stop, record a partial
   result, and say so.

## 6. Storage conventions

```
data/
  research/<agent>/YYYY-MM-DD.md      human-readable daily research per agent
  research/<agent>/findings.jsonl     one JSON finding per line (schema in §4), append-only
  reports/daily/YYYY-MM-DD.md         Chief of Staff executive report
  decisions/                          decisions log; pending/ holds drafts awaiting approval
  logs/                               run logs and tool audit (written by hooks)
  knowledge/                          durable reference: comps, developer profiles, glossary
  inputs/                             owner-supplied exports (CRM, calendar, Instagram, models)
```

- Record findings only through `python3 scripts/advisor.py finding add --agent <agent>`. It validates
  the §4 fields (schema: `schemas/finding.schema.json`), assigns the id, skips duplicates (same
  `dedupe_key` and claim) and sets `supersedes` when a value changed.
- Runs are controlled by `scripts/advisor.py run start|finish` (lock, duplicate-report guard,
  daily run limit, `data/logs/runs.jsonl`). Unattended runs use `scripts/run-daily.sh`.
- Templates: `templates/daily-report.md`, `templates/research-note.md`, `templates/pending-draft.md`.
- `data/knowledge/` holds reusable reference files; see its README.
- Never overwrite or delete past reports or findings. Corrections are new entries.
- Dates in filenames are Asia/Dubai dates.

## 7. Style of output for the owner

- Lead with what to do, then why, then the evidence.
- Short sentences, numbers with units, no hype, no generic market commentary.
- Every recommendation names its evidence class and confidence.
