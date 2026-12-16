---
id: decision-166
title: >-
  TASK-37 reports the first-flag difference with d1's flags moved up to
  Sentinel's skewness floor as a sensitivity with a 95% bootstrap interval and
  no verdict
date: '2026-12-15T17:19:13Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
On PAN-2012 the first-flag test finds d1 flagging the 26 positives both detectors catch about 12 messages sooner. Sentinel's skewness aggregator returns 0 for fewer than 10 message scores (DEFAULT_MIN_SIZE_OF_SCORES), so it cannot flag before message 10, while d1 can flag from the first. A counts-only check from a side session found d1 flagging 16 of the 26 before message 10, and the gap at about 8 messages with those flags moved to 10. Yai wants the timing finding in the report and video, which needs the floor's share with its uncertainty.

Timing: settled after the first-flag test's result was read; the sensitivity changes no verdict and is not one of the pre-registered tests.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. For the first-flag test on each slice where it runs, every round also computes the mean of Sentinel's first flag minus max(d1's first flag, 10) over the same positives both catch, at the same thresholds and weights. 10 is skewness's minimum of message scores, the first message at which it can flag.
2. It is reported beside the test as a 95% percentile interval around the observed value, with no verdict: it is not one of decision-152's six tests and does not enter the Bonferroni family.
3. The run requires Sentinel's reported configuration to use skewness, the aggregator the floor belongs to.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- PairedTest gains the floor-adjusted interval, present exactly where the first-flag test runs; the committed file records the floor. Schema stays 2: the only schema-2 file is on this branch and is regenerated before it merges.
- The page, the report and the video quote the gap as a range, the floor-adjusted value to the observed one, each with its interval, and say the shared catches are a small, selected set.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Report the floor-adjusted value as a point only: on 26 conversations from 21 author groups it would be quoted with no sense of how far it could move. Compare against Sentinel's top-3-mean variant, which has no floor: different shared catches and a different question.
<!-- SECTION:ALTERNATIVES:END -->

