---
updated_date: '2026-12-07T11:53:36Z'
id: decision-52
title: >-
  One missed grooming conversation costs as much as about 50 unnecessary reviews
  (k = 50)
date: '2026-12-07T10:22:28Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Thresholds trade misses for reviews. A miss risks a child and lets the chat move off-platform. An unnecessary review costs reviewer time, a harmless child's privacy, and alert fatigue.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
k = 50. If the combined score the reviewer sees (TASK-25's output) is a calibrated probability, this implies flagging above 1/(1 + k), about 0.02; that calibration is at PAN-2012's prevalence and must be rescaled for a real platform. Chosen by David (policy lead) on 2026-12-05; recorded from docs/review-burden.md, drafted by Claude Code at David's direction. Clarified 2026-12-07 at David's direction after Yai's review: the cut applies to the combined score, with the prevalence caveat.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Catching grooming dominates. Whether the review budget (decision-57) or k binds first depends on the ROC slope and prevalence (k is a marginal rate, the budget a total); TASK-17 measures it. The budget is probably the practical limit.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
k = 100, rejected as too heavy on privacy and reviewer workload. k = 10, rejected because it gives up too many children to save reviewer time.
<!-- SECTION:ALTERNATIVES:END -->

