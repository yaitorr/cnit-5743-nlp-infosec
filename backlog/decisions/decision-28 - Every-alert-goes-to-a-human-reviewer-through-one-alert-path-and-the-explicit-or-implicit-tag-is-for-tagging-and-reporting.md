---
id: decision-28
title: >-
  Every alert goes to a human reviewer through one alert path, and the explicit
  or implicit tag is for tagging and reporting
date: '2026-12-05T12:25:38Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The first draft said explicit violations could be routed directly to enforcement queues, and proposed a separate path for them. TASK-17 and TASK-22 set the thresholds and the review-capacity budget that a separate path would skip.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
No automatic punishment: every alert, explicit or implicit, goes to a human reviewer and counts against the review-capacity budget. The explicit or implicit tag is used to tag d1 questions and to report results, not as a second alert path. A rule-based keyword baseline for the explicit forms would be a separate task.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
PAN-2012 has no strategy labels, so the analysis can show which questions separate positives from negatives, not how accurately each strategy is detected.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
A separate enforcement path for explicit forms: rejected because it skips calibration and thresholds, and because explicit wording is not always harmful (peers ask for phone numbers and plan meet-ups).
<!-- SECTION:ALTERNATIVES:END -->

