---
superseded_by: decision-176
updated_date: '2026-12-16T00:51:34Z'
id: decision-175
title: >-
  TASK-28 leaves positives past the 50-message cap out as beyond reach and
  reports Wilson intervals with distinct predators, not a test against chance
date: '2026-12-16T00:24:40Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Two reporting questions were left open in TASK-28's plan after its alignment review.
Q1: on the shared subset prefixes are capped at 50, so a true positive whose first labelled suspicious message s is past message 50 can only be flagged before it, and the baseline formula of decision-174 gives zero or less there. Sentinel on the full test split has no cap, so it measures conversations the subset evaluations cannot.
Q2: a z test against the uniform baseline would assume conversations are independent, but PAN-2012's test split has about 15 conversations per predator, and TASK-37 measured variance inflation up to about 4.4 times (decision-152). Its null is the baseline, which decision-173 says is not a test of whether flags follow content, and d1 has about 11 measured catches at the 5% target.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Under a prefix cap, a true positive with s > n is counted as beyond reach and left out of the share and the baseline, never counted as flagged before.
2. Sentinel on the full test split is also reported restricted to true positives with s <= 50, so the three evaluations can be read on one definition.
3. Each share carries a Wilson interval, labelled as assuming the conversations are independent, and the number of distinct predators among its measured true positives. No significance test against the baseline is run.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- The committed TASK-28 file gains a beyond-reach count per capped evaluation, the restricted full-split row, and a distinct-predator count; all are aggregates.
- The metric carries no variance field.
- The report says the interval is too narrow wherever one predator contributes many conversations, and points to the distinct-predator count.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- Count beyond-reach positives as flagged before: penalises a detector for the cap, and drags the baseline toward 0 with the share.
- A z test (normal approximation to the Poisson-binomial) against the baseline: wrong independence assumption, a null that does not test content, and too few d1 catches.
- A predator-group bootstrap reusing TASK-37's groups: those groups cover only the subset, and the time left does not allow extending them.
<!-- SECTION:ALTERNATIVES:END -->

