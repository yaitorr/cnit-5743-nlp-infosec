---
id: decision-139
title: >-
  TASK-38 says recall holds without harmful-only overlap only when, in every
  band skewness can flag with positives of both kinds, each rate lies inside the
  other's Wilson 95% interval
date: '2026-12-12T14:50:03Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
AC #2 asks whether Sentinel's recall holds on positives with no verbatim harmful-only line. Chats without such a line are shorter, so the comparison is made within length bands (decision-138). The criterion had to be fixed before the run, so a gap seen afterwards could not choose it. The plan's first wording (the gap inside both intervals) was ambiguous.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
In each band skewness can flag (10-49, 50+) that holds positives with and without a harmful-only line, compare recall without and with. Holds is true when each rate lies inside the other's Wilson 95% interval, in every such band; false when any band fails; null when no band has both groups. Benign or both-sides overlap counts as without (decision-135). Written on the page as yes / no / –.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
On the committed run, holds is false at all three analysed points. The rule is conservative: a band with a small group has a wide interval and passes easily, so a pass is weak evidence and a fail is strong. The interval method is TASK-37's; if it changes, rerun the breakdown. Intervals treat conversations as independent although an author's chats are flagged together, so they are somewhat too narrow.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
A test of the difference (two-proportion z-test): one more method to defend, and it answers a different question (is there any difference), not whether recall holds. Pooling bands: confounded by length. Calling it from the point estimates alone: no account of sample size.
<!-- SECTION:ALTERNATIVES:END -->

