---
id: TASK-11
title: Run Sentinel on PAN-2012
status: To Do
assignee: []
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-07T10:07:50Z'
labels:
  - sentinel
  - experiment
  - track-tech
milestone: m-1
dependencies:
  - TASK-9
  - TASK-10
  - TASK-5
documentation:
  - >-
    backlog/decisions/decision-39 -
    The-results-notebook-is-one-static-page-of-experiment-results-read-from-committed-aggregates-and-the-report-carries-the-narrative.md
type: task
ordinal: 11000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
First early-detection results for index matching. The default aggregator has a 10-message floor, so a floor-free sensitivity run keeps a latency gap against d1 from being blamed on that artifact.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Index built from the train split only, with no test conversation or near-duplicate in it
- [ ] #2 Default skewness run and top_k_mean (k=3) sensitivity run reported separately
- [ ] #3 Operating threshold set at a fixed low false-positive rate using train or validation data only
- [ ] #4 Aggregate results committed under results/; per-conversation scores only under results/private/
- [ ] #5 Sweep grid (parameters and values) recorded in the task notes before the first run, with values fixed in advance rather than taken from observed scores
- [ ] #6 Aggregate metrics over that grid committed under results/, each with its n (denominator) and numerator, in a file format documented for TASK-13 and TASK-18 to reuse
- [ ] #7 Default and top_k_mean results, read from the committed sweep, shown in notebooks/overview.py, with values over fewer than 10 conversations greyed out and labelled, and test-set exploration kept visibly apart from the reported operating point
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-05 (agent, at Yai's direction, from TASK-7): choose the operating threshold on Sentinel's unclamped scores (min_score_to_consider=-inf). Sentinel zeroes every score below 0.1, so a threshold below 0.1 cannot be expressed on the returned scores, and Spike B gates 1a, 1b, 2 and 3 are defined on unclamped scores (decision-22, docs/spike-b-tolerances.md).

2026-12-06 (agent, at Yai's direction): acceptance criteria #5 to #7 added to carry out decision-39 (the results notebook reads committed sweeps; static export).

2026-12-07 (from TASK-10, agreed with Yai): TASK-10's metrics take plain values (decision-42), so this task, as the first run, owns the glue from ScoredConversation records to them, for TASK-13, 15, 17 and 18 to reuse: labels and first-flag positions at a threshold (first_flag), the negatives' score sequences from a held-out split for threshold_at_fpr (train or validation, never test), and the flagged slice (at least 6 non-empty messages, two authors). Fix detection_curve's max_messages in the sweep grid (decision-49). Sweep rows can take every n and numerator from LatencyF1 (tp, fp, fn, tn), OperatingPoint (n_flagged, n_negatives, max_fpr) and FlagRates (n_flagged, n_total); rates are properties, so dataclasses.asdict keeps only the counts.

Clarification to the note above: only OperatingPoint.fpr and FlagRates.rate are properties; LatencyF1 stores precision, recall, f1, speed and f_latency as fields, so asdict keeps them.
<!-- SECTION:NOTES:END -->
