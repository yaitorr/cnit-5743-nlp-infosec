---
superseded_by: decision-113
updated_date: '2026-12-10T03:00:31Z'
id: decision-66
title: >-
  The alert rule's weights are set by hand from the taxonomy roles before any
  result: explicit 1.0, weighted 0.3, meeting and app switch 0.1, direct age and
  location asks 0
date: '2026-12-07T13:44:29Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
PAN-2012 has no strategy labels (decision-28), so per-strategy weights cannot be fitted, and its positives are stings with adult decoys, so a fit on conversation labels would learn the benchmark. Fitting on train would also overlap the validation carve-out that sets thresholds (decision-58).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
David chose on 2026-12-07: q06, q09, q14 (explicit sexualization, secrecy, coercion) weigh 1.0; q03, q04, q05, q07, q10, q11, q13, q15 weigh 0.3; q08 and q12 (media progression, meeting) weigh 0.1; q02 (GS-01 explicit, context-only) weighs 0; age (q01) enters only through the discount c = 0.6 (decision-65). Two ablations are reported: q02 at 0.3, and no age booster (c = 1).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
One explicit signal weighs as much as three ordinary ones, and meeting and app switches count mainly alongside other signals. The values are judgement, not measured; the two ablations are the only sensitivity checks, and no task yet does a wider sensitivity analysis.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Fit a logistic model on train against conversation labels (rejected: learns the stings, overlaps the threshold set, and would be a second rule to fix before test). A stronger age effect, c = 0.4 (rejected for now: keeps less of adult-only explicit talk visible to reviewers).
<!-- SECTION:ALTERNATIVES:END -->

