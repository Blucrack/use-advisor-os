# Phase 5 — Independent agent tests (2026-12-20)

Each specialist was run once on its own with real, accessible data (run ID `test-20261220`).
Outputs are in `data/research/<agent>/2026-12-20.md` and `findings.jsonl`. Every findings file
passes `python3 scripts/advisor.py finding validate` with 0 problems.

| Agent | Where tested | Result | Findings | Main limitation |
|---|---|---|---|---|
| Property Intelligence | Cloud session | Works, partial data | 6 | No AED/sqft without GenieMap or DLD, so no scored top-5; watch list only |
| Macro & Investment | Cloud session | Works | 8 | CBUAE, WAM, DXBinteract need a browser; several facts are single-source (reported_fact) |
| Social Media | Cloud session (Metricool connector) | Works | 7 | Account has 0 reels/feed/stories since Metricool data starts (2026-12-07); no audit possible, ideas only |
| Strategy & Financial Modeling | Cloud session (read-only clone of `uae-real-estate-research`) | Works | 10 | Registered Al Maryah prices/leases need the owner's UAE Pass; JGE2 study skipped (Property Monitor data) |
| Performance & Planning | Mac (Bitrix24 via `scripts/bitrix24_read.py`) | **Pending** | 0 | Needs the Mac: the cloud and the Mac sandbox cannot reach bitrix24.com |

## What each test showed

### Property Intelligence
- Reached Bayut new-projects (asking from-prices and payment plans, no sizes), The National, Khaleej Times.
- Property Finder returned an empty page; WAM returned metadata only; WebFetch serves stored copies (dated 2026-12-19).
- Correctly refused to score or call anything undervalued without AED/sqft or transaction comps.
- Fixes applied: GenieMap is now the primary AED/sqft source; projects without AED/sqft go to a
  watch list, not the ranking; portal payment-plan splits are marked unverified; the summary gives
  total scores only (breakdowns stay in the file).

### Macro & Investment
- Key items: CBUAE base rate reported raised to 4.15% on 2026-12-10 (third hike since September);
  rising cash-buyer share; ADGM Q3 growth (workforce > 50,000); DIFC China/Africa clusters.
- Gave a transmission channel and an owner implication for each item, and flagged conflicting
  November totals between outlets instead of picking one.

### Social Media
- Metricool brand `avazbekdxb` (brandId 8646416): followers 367–371; 0 content in the last 30 days.
- Correctly did not invent a best/worst Reel. Produced 3 original content ideas plus one Reel script
  draft (saved to `data/decisions/pending/`, not published).
- Fixes applied: brandId added to the agent file and `config/watchlists.yaml`; the agent now checks
  every content format (reels, feed, stories, total IGEV37) before concluding there is no content.

### Strategy & Financial Modeling
- Audited `uae_re_models` (9/9 tests pass) and the Al Maryah Vista 1 1BR study.
- Material bugs found in the owner's package (read-only, not changed):
  1. loan not capped at the unpaid balance on off-plan plans;
  2. interest-only mortgage with no fees (overstates the Vista levered IRR by about 1 pp: 8.89% vs 7.87%);
  3. minor rate-conversion error.
- CBUAE investor-home LTV is 60%, the workbook uses 65%/55%.
- Vista 1BR unlevered 7-year IRR 6.32% base (2.7% bear, 9.0% bull), inputs are asking prices.
- Proposed fix in `data/research/strategy/2026-12-20_calc/cashflow_v2_proposal.py`.
- Fix applied: the agent file names the research repo and marks the JGE2-vs-Oasis study off-limits.

### Performance & Planning
Pending the Mac run. It will read Bitrix24 lead stages and sources, export leads and activities to
`data/inputs/crm/` (git-ignored), and build the pipeline from lead stages because the owner records
everything as leads (0 deals, 0 contacts).

## Cross-cutting fixes
- `CLAUDE.md` §4 rule 7: when a fetch returns a stored copy, keep `retrieved_at` as the read time and
  put the copy's date in `confidence_reason`.
- `config/connectors.yaml`: Property Finder marked unreliable (empty page); prior research repo tested.

## Owner actions that would raise data quality
1. Run the property agent on the Mac so it can use GenieMap in the desktop browser.
2. Request Dubai Pulse (DLD) API access for transaction comps.
3. Add competitor Instagram handles to `config/watchlists.yaml`.
4. Fill targets in `config/targets.yaml` (commission, calls, meetings) so KPIs can be tracked.
