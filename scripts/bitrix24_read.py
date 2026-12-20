#!/usr/bin/env python3
"""Read-only Bitrix24 CRM client for UAE Advisor OS (standard library only).

Setup (owner, once): in Bitrix24 create an inbound webhook with the `crm` (and optionally
`user`, `calendar`, `task`) scope, then put its URL in `.env` (git-ignored):
    BITRIX24_WEBHOOK_URL=https://<portal>.bitrix24.<tld>/rest/<user_id>/<secret>/

A Bitrix24 webhook carries its user's full rights, so read-only is enforced HERE: only the
methods in ALLOWED can be called. Anything else is refused before a request is sent.

Usage:
    python3 scripts/bitrix24_read.py test                      # connectivity + counts, no client data printed
    python3 scripts/bitrix24_read.py call crm.deal.list '{"select":["ID","TITLE","STAGE_ID","OPPORTUNITY","DATE_MODIFY"]}'
    python3 scripts/bitrix24_read.py export crm.lead.list data/inputs/crm/leads-YYYY-MM-DD.json
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ALLOWED = {
    "profile", "user.current", "scope", "methods",
    "crm.lead.list", "crm.lead.get", "crm.lead.fields",
    "crm.deal.list", "crm.deal.get", "crm.deal.fields", "crm.deal.category.list",
    "crm.contact.list", "crm.contact.get", "crm.contact.fields",
    "crm.company.list", "crm.company.get",
    "crm.activity.list", "crm.activity.get", "crm.activity.fields",
    "crm.status.list", "crm.dealcategory.stage.list",
    "crm.timeline.comment.list",
    "calendar.event.get", "tasks.task.list", "tasks.task.get",
}
MAX_PAGES = 20          # 50 records per page -> at most 1,000 records per export
RETRIES = 2


def webhook():
    url = os.environ.get("BITRIX24_WEBHOOK_URL")
    if not url:
        env = os.path.join(ROOT, ".env")
        if os.path.exists(env):
            for line in open(env, encoding="utf-8"):
                if line.startswith("BITRIX24_WEBHOOK_URL="):
                    url = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not url:
        sys.exit("BITRIX24_WEBHOOK_URL is not set (environment or .env)")
    return url.rstrip("/") + "/"


def call(method, params=None):
    if method not in ALLOWED:
        sys.exit(f"REFUSED: {method} is not on the read-only allowlist")
    data = json.dumps(params or {}).encode()
    req = urllib.request.Request(webhook() + method + ".json", data=data,
                                 headers={"Content-Type": "application/json"})
    for attempt in range(RETRIES + 1):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as exc:
            body = exc.read().decode(errors="replace")[:300]
            if exc.code in (429, 503) and attempt < RETRIES:
                time.sleep(2 * (attempt + 1))
                continue
            sys.exit(f"HTTP {exc.code} from Bitrix24 on {method}: {body}")
        except urllib.error.URLError as exc:
            if attempt < RETRIES:
                time.sleep(2)
                continue
            sys.exit(f"Network error on {method}: {exc.reason}")


def list_all(method, params=None):
    params = dict(params or {})
    rows, start = [], 0
    for _ in range(MAX_PAGES):
        params["start"] = start
        out = call(method, params)
        rows.extend(out.get("result", []))
        if "next" not in out:
            break
        start = out["next"]
        time.sleep(0.5)     # stay under Bitrix24's 2 requests/second guidance
    return rows


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cmd = sys.argv[1]
    if cmd == "test":
        scopes = call("scope").get("result")
        counts = {}
        for m in ("crm.lead.list", "crm.deal.list", "crm.contact.list", "crm.activity.list"):
            counts[m] = call(m, {"select": ["ID"]}).get("total")
        print(json.dumps({"ok": True, "scopes": scopes, "record_counts": counts}, indent=1))
    elif cmd == "call":
        params = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
        print(json.dumps(call(sys.argv[2], params), ensure_ascii=False, indent=1))
    elif cmd == "export":
        method, dest = sys.argv[2], sys.argv[3]
        if not os.path.abspath(dest).startswith(os.path.join(ROOT, "data", "inputs")):
            sys.exit("Exports must go under data/inputs/ (git-ignored)")
        rows = list_all(method, json.loads(sys.argv[4]) if len(sys.argv) > 4 else {})
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        json.dump(rows, open(dest, "w", encoding="utf-8"), ensure_ascii=False)
        print(json.dumps({"ok": True, "method": method, "records": len(rows), "file": dest}))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
