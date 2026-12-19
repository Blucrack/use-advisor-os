# Phase 4: Integration audit (read-only tests)

Test date: 2026-12-19, about 23:20 Asia/Dubai. All tests were **read-only**. Nothing was sent, edited or
created in any external system. Property Monitor was **not** touched (excluded, CLAUDE.md §5.7).

Tests ran from the Claude cloud session linked to the owner's Mac (connectors) and from the Claude
desktop app's built-in browser on the Mac (GenieMap). **Claude Code CLI runs on the Mac have not been
tested yet.** That is the first step of Phase 5 (see "Owner actions").

## Results

| Source | Agent | Test performed | Result | Status |
|---|---|---|---|---|
| Google Calendar | 3 | List calendars; list events 12–19 Dec | Works. Primary calendar (timezone Asia/Dubai) plus a holidays calendar. **No events in the last 7 days.** | tested |
| Gmail | 3 | Search threads from the last 7 days (IDs only) | Works. About 201 threads. No content was read. | tested |
| Google Drive | 3, 5 | Search spreadsheets | Works. Found the shared sheet `avazbek_leads` (owner: another account, read-only for you) and two old personal sheets. No investment models found yet. | tested |
| Google Sheets | 3, 5 | Read header row of `avazbek_leads` | Works. Tab "Ellington EP", columns: Contact Name, Phone Number, 3 comment columns. Lead data, not a CRM export. | tested |
| Notion | 3 | Get workspace and user | Works. Workspace "avazbekyunus's Space". Content not yet mapped. | tested |
| Metricool | 4 | Brand settings; Instagram reels and evolution metrics for the last 90 days | Works. Brand `avazbekdxb` (Instagram). Followers 367 → 371 (9–17 Dec). **Data starts 2026-12-07**, when Metricool was connected. **0 reels and 0 content** recorded in the period. | tested |
| Bitrix24 CRM | 3 | Registry search; ~/Bitrix24 folder | **No connector exists.** The official Bitrix24 MCP server serves API docs only and has no CRM data access ([source](https://apidocs.bitrix24.com/ai-tools/mcp.html)). ~/Bitrix24 is empty. Added `scripts/bitrix24_read.py`, a read-only client limited to an allowlist of list/get methods. Its refusal of write methods was tested. | not_configured |
| GenieMap | 1 | Opened geniemap.net in the Mac's built-in browser | Works **in the Claude desktop browser**, signed in as "A1 Properties". 2,788 projects listed, each card showing price-from and handover. It is not reachable from Claude Code CLI unless GenieMap is also signed in through Claude in Chrome. | tested (desktop browser only) |
| DLD website | 1 | Fetch dubailand.gov.ae | Page loads (news, services). The transactions widget shows no figures in the static page. | tested |
| Dubai Pulse DLD transactions | 1 | Fetch dataset page | Daily CSV and an API. **Access needs a request, approved within about 14 days**. The API key and secret arrive by email. | not_configured |
| DXBinteract | 1 | Fetch home page | Data loads by JavaScript, so a simple fetch gets no figures. Needs a browser. | blocked (fetch) |
| Bayut new projects | 1 | Fetch listing page | Works. Project names, launch prices, plans and handover visible. Asking prices only. | tested |
| Property Finder new projects | 1 | Fetch listing page | Works, but the copy returned was cached from 2026-11-17. The live read is not confirmed. | tested (stale cache) |
| Emaar (developer site) | 1 | Fetch communities page | Works. | tested |
| ADREC (Abu Dhabi) | 1 | Fetch adrec.gov.ae | Returned an empty CMS placeholder. Needs a browser or another ADREC/DARI URL. | blocked (fetch) |
| ADGM announcements | 2 | Fetch announcements | Works. Shows relative dates only ("2 days ago"). | tested |
| DIFC news | 2 | Fetch news | Works, with dated headlines. | tested |
| CBUAE | 2 | Fetch centralbank.ae | **Failed** (site refused the request). Needs a browser, or news coverage as a fallback. | blocked (fetch) |
| WAM | 2 | Fetch wam.ae | Only metadata returned (JavaScript site). Needs a browser. | blocked (fetch) |
| Property Monitor | — | Not tested | **Excluded** by owner decision | excluded |

## What this means per agent

- **Agent 1 (property)**: Bayut, Property Finder and developer sites work today. GenieMap works only through a browser session. DLD transaction data needs the Dubai Pulse request, or DXBinteract through a browser.
- **Agent 2 (macro)**: DIFC and ADGM work. CBUAE and WAM need a browser, or Reuters/The National coverage as a fallback.
- **Agent 3 (performance)**: Calendar, Gmail, Drive/Sheets and Notion work, but the calendar has no recent events and there is **no CRM access** yet. The agent would currently report "NOT RECORDED" for almost every metric.
- **Agent 4 (social)**: Metricool works, but there are only 12 days of history and no content in the last 90 days. Historical reel performance needs an Instagram Insights export or the Instagram plugin.
- **Agent 5 (strategy)**: Drive/Sheets work, but no investment models were found. The two prior research repos are not yet attached to the project.

## Owner actions needed before Phase 5

1. **Bitrix24 webhook** (required for Agent 3). In Bitrix24 go to Developer resources → Other → Inbound webhook, tick `crm` (and `user`, `task` if you use tasks), save, and copy the URL. Put it on the Mac in `~/Claude Code/uae-advisor-os/.env` as `BITRIX24_WEBHOOK_URL=...`. Never paste it in chat. Then run `python3 scripts/bitrix24_read.py test`. It prints only scopes and record counts.
2. **Check connectors in Claude Code on the Mac**: run `claude mcp list` inside the project folder. Calendar, Gmail, Drive, Sheets, Notion and Metricool should appear as claude.ai connectors.
3. **Investment models**: tell us where your spreadsheets live (a Drive folder, or files in `data/inputs/models/`).
4. **Optional, better data**:
   - request Dubai Pulse access to DLD transactions (free; about 14 days)
   - export Instagram Insights history, or connect the Instagram plugin
   - decide whether to attach the two prior research repos to this project.
5. **GenieMap for scheduled runs** (decide in Phase 7). Either sign in to GenieMap in Chrome with the Claude in Chrome extension, or run the daily cycle from the Claude desktop app, where the built-in browser is already signed in. Please also confirm that GenieMap's terms allow assisted browsing for your own research.
