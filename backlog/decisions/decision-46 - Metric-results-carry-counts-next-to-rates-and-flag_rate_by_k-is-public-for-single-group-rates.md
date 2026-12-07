---
id: decision-46
title: >-
  Metric results carry counts next to rates, and flag_rate_by_k is public for
  single-group rates
date: '2026-12-07T09:58:19Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Planning TASK-10 against the project brief (decision-38) showed what later tasks reuse: the review-burden analysis (TASK-17, TASK-22) needs reviews per N conversations, and the benign-chat analysis (TASK-15) needs false-positive rates on groups with no positives, such as CONDA. Agent's recommendation, accepted by Yai 2026-12-06.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
OperatingPoint and FlagRates carry n_flagged and n_total (n_negatives) next to the rates. flag_rate_by_k(flagged_at, max_messages) is public; detection_curve is two calls to it.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
"Reviews per N" and "positives missed" are direct readings, and ties show as counts (38 of 40,000) as well as rates. TASK-15 uses the same >= rule without copying code.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Rates only, and a private helper: less surface, but TASK-15 and TASK-17 would recompute counts or duplicate the cumulative logic.
<!-- SECTION:ALTERNATIVES:END -->

