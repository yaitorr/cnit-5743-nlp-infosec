---
id: decision-79
title: >-
  Score transforms are element-wise, a sweep over a slice missing a class
  raises, and the full/subset dimension enters the sweep format once TASK-13 has
  realized its ids
date: '2026-12-08T19:53:36Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-11 layer-2 quality review (2026-12-08) found three points its contracts left open: whether sentinel_run.scored applies a score transform once per conversation or once per prefix; what sweep does when a slice of validation or test has no positives or no negatives (detection_curve raises then); and when the evaluation-set dimension that decisions 77 and 78 require enters SweepRow.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. A ScoreTransform is applied once to a conversation's per-message log ratios and must be element-wise (a message's score depends on its own log ratio only), so no later message reaches an earlier prefix. Both TASK-11 transforms, clip_like_sentinel and the identity, are. 2. sweep raises ValueError when a slice it is asked for has no positives or no negatives in test, rather than dropping the row or the curve. 3. TASK-11's sweep format stays full-split only until TASK-13 has run; the full/subset label, the threshold source and the realized sampling fraction are added when d1's realized ids exist (decisions 77 and 78).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Transforms that are not element-wise (for example, centring on the conversation's mean) are out of contract and would need per-prefix application. A slice with an empty class stops a sweep loudly; on PAN-2012 both slices hold both classes, and a sweep reruns from the private cache in minutes. TASK-15's smaller slices decide their own handling. The subset rows' fields are designed with the data that fills them, not ahead of it.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Per-prefix transform application: safe for any transform, but quadratic in conversation length for no current use. Omitting curves or rows for empty classes: keeps a run going but hides a likely wrong input. Adding the subset fields now: they could not be filled or tested before TASK-13's run, and decision-78's threshold rule was still open.
<!-- SECTION:ALTERNATIVES:END -->

