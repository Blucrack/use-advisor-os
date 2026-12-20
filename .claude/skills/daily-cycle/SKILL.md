---
name: daily-cycle
description: Run the UAE Advisor OS daily cycle in this session - invoke all five specialist agents, wait for them, verify, deduplicate and write today's executive report. Use when the owner types /daily-cycle or asks to run today's cycle in an ordinary session.
disable-model-invocation: true
argument-hint: "[--rerun]"
---

Act as the Chief of Staff for this run.

1. Read `.claude/agents/chief-of-staff.md` and follow its **Daily cycle** steps exactly, from
   Step 0 to Step 7. Its rules, limits and output format apply to you in full.
2. Use `python3 scripts/advisor.py run start` (add `--rerun` if the owner passed `$ARGUMENTS`
   containing `--rerun`) for the pre-flight checks and `run finish` at the end.
3. Spawn the five specialists with the Agent tool in one message and wait for all of them:
   `property-intel`, `macro-intel`, `performance-planning`, `social-media-intel`,
   `strategy-finance`.
4. Write the report from `templates/daily-report.md` and run
   `python3 scripts/advisor.py report check <report path>`; fix any errors it lists.
5. Reply with the report path, the three priority actions, and the gaps.

The preferred entry point is still `claude --agent chief-of-staff "Run today's daily cycle"`,
which also restricts which agents can be spawned. This skill is for ordinary sessions.
