---
id: decision-51
title: >-
  An empty positive counts as a miss, a curve refuses an empty class, and flag
  positions must be integers
date: '2026-12-07T10:32:31Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Three TASK-10 rules were in the code and the doc but in no decision; the alignment review found the doc citing decision-43, which covers only speed and zero denominators. Yai accepted them as they are, 2026-12-07.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. A positive conversation with no non-empty messages can never be flagged and counts as a false negative.
2. detection_curve raises if the positive or the negative group is empty; latency_f1 instead returns 0.0 for an empty denominator, with the four counts showing it. flag_rate_by_k covers the one-group case (benign-only chat).
3. A flag position is an int of at least 1, or None; bools and floats raise. A label is read by its truth value, so NumPy booleans and 0/1 work.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Recall is not inflated by dropping unflaggable positives. A sweep over a slice with no positives stops at detection_curve rather than drawing a curve over nobody, so TASK-11 must skip or report such cells explicitly. True can no longer read as message 1.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Drop empty positives: inflates recall. Return empty rates from detection_curve: a sweep never stops, but a wrong split or filter passes silently. Accept any number as a position: True and 2.0 slip through, and a float never matches a message count in the curve.
<!-- SECTION:ALTERNATIVES:END -->

