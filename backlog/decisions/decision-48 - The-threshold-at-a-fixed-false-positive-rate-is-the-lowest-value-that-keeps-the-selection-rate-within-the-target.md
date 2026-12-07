---
updated_date: '2026-12-07T10:32:31Z'
title: >-
  The threshold at a fixed false-positive rate is the lowest value that keeps
  the selection rate within the target
id: decision-48
date: '2026-12-07T10:07:36Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-44 returned the smallest flagged maximum. The code reviewer showed that every threshold between that value and the next-lower maximum flags the same selection negatives, so "the lowest threshold" was not what it returned. On test data the choice matters: a lower threshold in that range catches more positives and more negatives. Yai chose 2026-12-07.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
threshold_at_fpr returns the lowest threshold whose rate on the selection negatives is within max_fpr: math.nextafter of the highest maximum that would push the rate past the target. If every scored negative fits, it returns the lowest maximum itself (bounded, rather than -inf). Ties are taken whole; the rate is compared as n_flagged / n_negatives <= max_fpr in floating point; OperatingPoint records max_fpr, and fpr is derived from the counts. A +inf maximum that must be excluded raises. The selection negatives are ones the detector was not built from, never test: for Sentinel, validation, since its index is built from train (TASK-11).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The most permissive threshold at the stated selection budget, so the most catches for that budget. The test false-positive rate can exceed the selection rate when test negatives score inside the gap; results report the test rate. The threshold is not itself an observed score.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
The smallest flagged maximum (decision-44): more conservative on held-out data, but not the lowest. The midpoint of the gap (the ROC convention): depends on the gap size and is undefined next to infinite scores.
<!-- SECTION:ALTERNATIVES:END -->

