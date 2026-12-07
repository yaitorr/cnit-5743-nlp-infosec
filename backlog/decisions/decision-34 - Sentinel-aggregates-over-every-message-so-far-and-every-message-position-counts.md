---
id: decision-34
title: >-
  Sentinel aggregates over every message so far, and every message position
  counts
date: '2026-12-05T20:07:50Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Sentinel scores each message against its index, then aggregates the batch (default skewness, which returns 0.0 below 10 scores). Its calculate_rare_class_affinity keys per-message scores by text, so repeated messages in a batch collapse to one score. Sentinel is built to score a user's recent batch, not to measure latency, so this looks like a side effect of the data structure rather than a design choice.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The Sentinel wrapper aggregates over messages 1..n, the same prefix d1 reads. It scores each distinct text once, maps the score back to every position the text occurs at, and calls Sentinel's own aggregator on the per-position list, so n means messages seen.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The two detectors see the same context, so a latency gap cannot come from different windows. The 10-message skewness floor applies at the 10th message, not later because of repeats. The wrapper reimplements the aggregation call outside calculate_rare_class_affinity; a test checks its per-text scores equal Sentinel's own. A sliding window, closer to Sentinel's live use, is not evaluated.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Sliding last-W window: closer to live use, but adds a parameter and gives the detectors different context. Keeping Sentinel's dedup: closer to the library as shipped, but n stops meaning messages seen.
<!-- SECTION:ALTERNATIVES:END -->

