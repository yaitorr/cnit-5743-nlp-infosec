---
id: decision-48
title: >-
  The threshold at a fixed false-positive rate is the lowest value that keeps
  the train rate within the target
date: '2026-12-07T10:07:36Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-44 returned the smallest flagged maximum. The code reviewer showed that every threshold between that value and the next-lower maximum flags the same train negatives, so "the lowest threshold" was not what it returned. On held-out data the choice matters: a lower threshold in that range catches more positives and more negatives. Yai chose 2026-12-07.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
threshold_at_fpr returns the lowest threshold whose train rate is within max_fpr: math.nextafter of the highest maximum that would push the rate past the target. If every scored negative fits, it returns the lowest maximum itself (bounded, rather than -inf). Ties are taken whole; the rate is compared as n_flagged / n_negatives <= max_fpr in floating point; OperatingPoint records max_fpr, and fpr is derived from the counts. A +inf maximum that must be excluded raises.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The most permissive threshold at the stated train budget, so the most catches for that budget. The held-out false-positive rate can exceed the train rate when held-out negatives score inside the gap; results report the held-out rate. The threshold is not itself an observed score.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
The smallest flagged maximum (decision-44): more conservative on held-out data, but not the lowest. The midpoint of the gap (the ROC convention): depends on the gap size and is undefined next to infinite scores.
<!-- SECTION:ALTERNATIVES:END -->

