---
id: decision-121
title: >-
  For TASK-30, q01 answers yes in a conversation when its P(yes) at the last
  prefix up to message 50 is at least 0.5
date: '2026-12-10T03:46:53Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-30 asks for the share of positive and negative conversations where q01 (age evidence) answers yes, to explain the no-booster ablation. d1 reads the whole prefix, so the last prefix holds all the age evidence up to the cap. Chosen by Yai on 2026-12-09 (Track B plan, choice 6).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Per group (test positives, test negatives, validation negatives), scored conversations only: the share whose q01 P(yes) at the last prefix up to message 50 is at least 0.5, with counts, and a decile histogram of that P(yes). Test groups are read only through the test-read gate.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
One number per group with its numerator and denominator, committed as an aggregate. A noisy yes on one middle prefix that the last prefix does not repeat does not count.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Any prefix at or above 0.5: counts single noisy answers. Mean P(yes): not a yes/no share.
<!-- SECTION:ALTERNATIVES:END -->

