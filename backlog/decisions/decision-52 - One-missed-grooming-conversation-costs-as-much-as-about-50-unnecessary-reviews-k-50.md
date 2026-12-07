---
updated_date: '2026-12-07T11:44:43Z'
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
k = 50. With calibrated probabilities this implies flagging above 1/(1 + k), about 0.02. Chosen by David (policy lead) on 2026-12-05; recorded from docs/review-burden.md, drafted by Claude Code at David's direction.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Catching grooming dominates, so the review budget (decision-57) is likely the binding limit; TASK-17 will show whether it is.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
k = 100, rejected as too heavy on privacy and reviewer workload. k = 10, rejected because it gives up too many children to save reviewer time.
<!-- SECTION:ALTERNATIVES:END -->

