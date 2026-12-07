---
updated_date: '2026-12-07T12:53:16Z'
title: >-
  Evaluate false-positive rates of 2.5%, 5% (preferred) and 10%, fixed on
  held-out data, with 1% for comparison only
id: decision-54
date: '2026-12-07T10:22:29Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
d1 has not been run, so these are thresholds worth testing, not results. At the testing stage a false positive only sends a chat to a human reviewer.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
TASK-15 reports FPR at 2.5%, 5% and 10%. TASK-17 reports reviews per 1,000 and missed positives at each, plus the probability threshold of about 0.02 from decision-52. The detection-rate curve (TASK-10's metric, drawn from TASK-11 and TASK-13 runs) is drawn at 5%, with 1% alongside. Each threshold is fixed on negatives the detector was not built from and never on test: for both Sentinel and d1, a validation carve-out of train (TASK-11), since Sentinel's index is built from train and d1 follows the same protocol (decision-58). Chosen by David (policy lead) on 2026-12-05; recorded from docs/review-burden.md, drafted by Claude Code at David's direction. Wording updated 2026-12-07 at Yai's direction: "fixed on train" became "fixed on held-out data", the validation carve-out for both detectors; the rates are unchanged.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Section 1's budget (decision-57) describes a live small platform. The current testing stage is an offline evaluation on PAN-2012 where nobody reviews anything, so the rates above 2.5% are measured to show what more capacity would buy; a live platform would be held to that budget and to the privacy limits behind decision-52. For the cascade (TASK-18), 2.5%, 5% and 10% are its final alert rates; each stage also reports its own rate, and the Sentinel screen's value is TASK-18's call. Clarified by David on 2026-12-07 after Yai's review.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
1% and 5% only (the task's example), rejected: 1% is stricter than the budget needs and risks more misses.
<!-- SECTION:ALTERNATIVES:END -->

