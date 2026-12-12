---
id: decision-134
title: >-
  check-sample writes its sweep and report even when step 1 fails, and exits 1;
  a failing check is never committed
date: '2026-12-11T10:50:41Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-39's check-sample step could either write nothing when step 1 fails or write the step-1 sweep and the check document anyway. d1's gate refuses a failing check either way, since it requires the document to say it passed (decisions 118 and 130).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Write the sweep, then the check document, and exit 1. Yai chose this at TASK-39's checkpoint 4. A failing check document or sweep is never committed: that is a review rule, not code.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
A failure leaves its record (which settings differed, which reported cells fell outside their intervals, both sides' counts) for the explanation decision-124 asks for. A failing run overwrites the previous files in results/; git keeps the last committed ones. --provisional still writes nothing (decision-128).
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Write nothing on failure: keeps the last passing files in place, but leaves only a one-line verdict to explain the failure from.
<!-- SECTION:ALTERNATIVES:END -->

