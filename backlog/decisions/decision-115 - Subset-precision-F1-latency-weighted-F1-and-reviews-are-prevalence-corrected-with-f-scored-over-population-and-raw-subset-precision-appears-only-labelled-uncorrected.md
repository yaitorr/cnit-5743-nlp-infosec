---
id: decision-115
title: >-
  Subset precision, F1, latency-weighted F1 and reviews are prevalence-corrected
  with f = scored over population, and raw subset precision appears only
  labelled uncorrected
date: '2026-12-10T03:14:59Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-77 requires precision-type numbers on the subset to be corrected for prevalence with each group's realized sampling fraction; docs/evaluation-subset.md defined f = realized / population. Decisions 110 and 111 (on the TASK-13 branch) leave unreadable and failed conversations out of both detectors' comparison rows, so realized and scored differ by at most about 6 plus the failed ones per group. TASK-13 Track B asked which goes in f. report.py's precision and review helpers compute from a row's counts, which on a subset row would be raw. Chosen by Yai on 2026-12-10, before any subset result.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. f = scored / population, per label, in the row's slice. Corrected precision is then R·N_pos / (R·N_pos + FPR·N_neg), the prevalence correction applied to the row's own recall and false-positive rate at the population counts. The estimand is the whole population, assuming excluded conversations would be flagged at the rate of scored ones in their group. That is not random for unreadable ones (they are long), and is bounded by their count.
2. On every row, precision, f1 and f_latency are population estimates: corrected on subset rows, unchanged on full rows (f = 1). F1 uses the corrected precision and the unweighted recall; speed uses true positives only and needs no weight. Raw subset precision is available only under a name that says uncorrected, and is not stored.
3. Reviews per 1,000 count first and second reviews (decision-92), each corrected: first = TP/f_pos + FP/f_neg, second = TP/f_pos, per 1,000 population conversations.
4. report.py's count-based helpers (precision, first_reviews, second_reviews, reviews_per_thousand) refuse a subset row and name the corrected function.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- docs/evaluation-subset.md changes: f = scored / population, and reviews per 1,000 include second reviews.
- On a subset row, precision is not tp / (tp + fp); docs/sweep-format.md says so, for readers outside Python.
- Corrected precision has no k-of-n form, so no Wilson interval; no task yet gives it one.
- The results page cannot show a subset row through the existing helpers until a later task adds the corrected display.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- f = realized / population: assumes every excluded conversation went unflagged, inconsistent with the row's own false-positive rate.
- Raw values in precision, f1 and f_latency with corrected_* fields beside them: two numbers per metric, and the unlabelled one is wrong on subset rows.
- Correct report.py's helpers now: precision is no longer k of n, so Rate and its interval do not fit.
<!-- SECTION:ALTERNATIVES:END -->

