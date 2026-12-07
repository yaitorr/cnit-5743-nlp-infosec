---
id: decision-54
title: >-
  Evaluate false-positive rates of 2.5%, 5% (preferred) and 10%, fixed on train,
  with 1% for comparison only
date: '2026-12-07T10:22:29Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
d1 has not been run, so these are thresholds worth testing, not results. At the testing stage a false positive only sends a chat to a human reviewer.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
TASK-15 reports FPR at 2.5%, 5% and 10%. TASK-17 reports reviews per 1,000 and missed positives at each, plus the probability threshold of about 0.02 from B. TASK-10 draws its curve at 5%, with 1% alongside. Chosen by David (policy lead) on 2026-12-05; recorded from docs/review-burden.md, drafted by Claude Code at David's direction.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Settings above 2.5% assume more reviewer capacity than A's budget, which is accepted for testing only. On a live platform A's budget and B's privacy limits apply again.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
1% and 5% only (the task's example), rejected: 1% is stricter than the budget needs and risks more misses.
<!-- SECTION:ALTERNATIVES:END -->

