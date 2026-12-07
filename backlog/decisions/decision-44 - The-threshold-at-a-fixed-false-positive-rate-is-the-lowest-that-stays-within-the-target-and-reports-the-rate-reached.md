---
superseded_by: decision-48
updated_date: '2026-12-07T10:07:36Z'
id: decision-44
title: >-
  The threshold at a fixed false-positive rate is the lowest that stays within
  the target, and reports the rate reached
date: '2026-12-07T09:58:18Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-10 AC2 fixes the threshold at a low false-positive rate on train. Many negatives tie at 0.0 (Sentinel clips; skewness is 0.0 below 10 messages), so the rate reachable just above a tied value can jump, and the target is often not hit exactly. Settled with Yai 2026-12-06.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
threshold_at_fpr returns the lowest threshold at which at most max_fpr of the negatives are ever flagged, under first_flag's >= rule on each negative's maximum score. Ties are taken whole. It returns the rate actually reached, with n_flagged and n_negatives. If even the top tie overshoots, the threshold is just above the top score; a +inf top score that must be excluded raises.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The stated operating point is never exceeded on train, and a jump below the target is visible. Two detectors may run at different reached rates, so comparisons report both.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Closest rate to the target, possibly above it: nearer on average, but can quietly report a higher false-positive rate than stated. Interpolating between thresholds: not possible with deterministic flags.
<!-- SECTION:ALTERNATIVES:END -->

