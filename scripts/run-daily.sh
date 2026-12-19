#!/bin/bash
# Unattended daily cycle runner (used by schedulers in Phase 7; safe to run by hand).
#   bash scripts/run-daily.sh            normal run (skips if today's report exists)
#   bash scripts/run-daily.sh --rerun    write a new version of today's report
# Controls: one retry at most, wall-clock timeout, turn and spend caps from config/usage-limits.yaml.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2
export TZ=Asia/Dubai
DATE=$(date +%F)
LOG="data/logs/scheduler-$DATE.log"
mkdir -p data/logs
log(){ echo "$(date +%FT%T%z) $*" | tee -a "$LOG"; }
limit(){ sed -nE "s/^[[:space:]]*$1:[[:space:]]*([0-9.]+).*/\1/p" config/usage-limits.yaml | head -1; }

command -v claude  >/dev/null || { log "ERROR claude CLI not found on PATH"; exit 2; }
command -v python3 >/dev/null || { log "ERROR python3 not found on PATH"; exit 2; }

TIMEOUT=$(limit run_timeout_minutes); TIMEOUT=${TIMEOUT:-90}
TURNS=$(limit max_turns_per_run);      TURNS=${TURNS:-120}
BUDGET=$(limit max_budget_usd_per_run); BUDGET=${BUDGET:-10}
RETRIES=$(limit max_retries_per_run);   RETRIES=${RETRIES:-1}
RERUN_FLAG=""; [ "${1:-}" = "--rerun" ] && RERUN_FLAG="(owner asked for a re-run: use --rerun)"

if [ -z "$RERUN_FLAG" ] && [ -f "data/reports/daily/$DATE.md" ]; then
  log "SKIP report for $DATE already exists"; exit 0
fi

PROMPT="Run today's daily cycle $RERUN_FLAG. This is an unattended scheduled run: do not ask questions and do not wait for approval; put anything that needs the owner into data/decisions/pending/ and section 9 of the report."

attempt=0
while :; do
  attempt=$((attempt+1))
  log "START attempt $attempt (timeout ${TIMEOUT}m, max turns $TURNS, budget \$$BUDGET)"
  # macOS has no 'timeout'; perl alarm gives the same wall-clock limit.
  perl -e 'alarm shift; exec @ARGV' $((TIMEOUT*60)) \
    claude -p --agent chief-of-staff --max-turns "$TURNS" --max-budget-usd "$BUDGET" \
      --output-format json "$PROMPT" > "data/logs/cli-$DATE-a$attempt.json" 2>>"$LOG"
  code=$?
  REPORT=$(ls -t data/reports/daily/"$DATE"*.md 2>/dev/null | head -1)
  if [ $code -eq 0 ] && [ -n "$REPORT" ]; then
    python3 scripts/advisor.py report check "$REPORT" >>"$LOG" 2>&1 \
      && log "OK $REPORT passed checks" || log "WARN $REPORT written but failed report check"
    exit 0
  fi
  log "FAIL attempt $attempt exit=$code report='${REPORT:-none}'"
  # Release a lock left by a killed run so the retry is not blocked.
  if [ -f data/logs/run.lock ]; then
    RID=$(cat data/logs/run.lock)
    python3 scripts/advisor.py run finish --run-id "$RID" --status failed --note "runner exit $code" >>"$LOG" 2>&1
  fi
  [ $attempt -gt "$RETRIES" ] && { log "GIVE UP after $attempt attempts"; exit 1; }
  sleep 60
done
