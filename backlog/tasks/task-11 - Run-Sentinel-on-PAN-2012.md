---
id: TASK-11
title: Run Sentinel on PAN-2012
status: To Do
assignee: []
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-08T15:05:42Z'
labels:
  - sentinel
  - experiment
  - track-tech
milestone: m-1
dependencies:
  - TASK-5
  - TASK-9
  - TASK-10
  - TASK-22
documentation:
  - >-
    backlog/decisions/decision-39 -
    The-results-notebook-is-one-static-page-of-experiment-results-read-from-committed-aggregates-and-the-report-carries-the-narrative.md
priority: high
type: task
ordinal: 11000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
First early-detection results for index matching. The default aggregator has a 10-message floor, so a floor-free sensitivity run keeps a latency gap against d1 from being blamed on that artifact.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Index built from the train split minus the validation carve-out (decision-58), with no test conversation or near-duplicate in it
- [ ] #2 Default skewness run and top_k_mean (k=3) sensitivity run reported separately
- [ ] #3 Operating threshold set at a fixed low false-positive rate on validation negatives (a carve-out of train re-tagged Split.VALIDATION and left out of the index, decision-58), never on indexed train conversations or on test; the run asserts the split of every conversation it chooses the threshold on
- [ ] #4 Aggregate results committed under results/; per-conversation scores only under results/private/
- [ ] #5 Sweep grid (parameters and values) recorded in the task notes before the first run, with values fixed in advance rather than taken from observed scores, including the max_fpr values and p from TASK-22's recommendations (Vogt's default p alongside for comparison, decision-41), detection_curve's max_messages (decision-49), and the slice
- [ ] #6 Aggregate metrics over that grid committed under results/, each with its n (denominator) and numerator, on the full test split (single-author conversations included) and on the flagged slice (decision-56), in a file format documented for TASK-13 and TASK-18 to reuse
- [ ] #7 Default and top_k_mean results, read from the committed sweep, shown in notebooks/overview.py, with values over fewer than 10 conversations greyed out and labelled, and test-set exploration kept visibly apart from the reported operating point
- [ ] #8 Validation carve-out helper (decision-58): re-tags a share of train chosen by a stable hash of the conversation id as Split.VALIDATION, tested to be deterministic and disjoint from the conversations the index is built from, for TASK-13, TASK-17 and TASK-18 to reuse; its share and whether it is stratified recorded as a decision before the first run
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

2026-12-07 (from TASK-10, agreed with Yai): TASK-10's metrics take plain values (decision-42), so this task, as the first run, owns the glue from ScoredConversation records to them, for TASK-13, 15, 17 and 18 to reuse: labels and first-flag positions at a threshold (first_flag), the negatives' score sequences from a held-out split for threshold_at_fpr (train or validation, never test), and the flagged slice (at least 6 non-empty messages, at least two authors). Fix detection_curve's max_messages in the sweep grid (decision-49). Sweep rows can take every n and numerator from LatencyF1 (tp, fp, fn, tn), OperatingPoint (n_flagged, n_negatives, max_fpr) and FlagRates (n_flagged, n_total); rates are properties, so dataclasses.asdict keeps only the counts.

2026-12-07, clarification to the note above: only OperatingPoint.fpr and FlagRates.rate are properties; LatencyF1 stores precision, recall, f1, speed and f_latency as fields, so asdict keeps them.

2026-12-07 (from TASK-10's alignment review, agreed with Yai): the threshold now comes from validation, not train (acceptance criterion #3, decision-58), so 'train or validation' in the 2026-12-07 note above reads as validation for Sentinel. The validation carve-out helper moved here from TASK-17 (#8). Each sweep row should carry OperatingPoint.max_fpr, so the grid value travels with its result; fpr and FlagRates.rate are properties, so write them explicitly if the file should carry rates, while LatencyF1's values are fields and asdict keeps them. 'Reviews per N' (TASK-17) counts PAN-2012 segments, not whole chats.

2026-12-08 (agent, at Yai's direction, from TASK-35): TASK-35 fixes a shared evaluation subset of test (every positive, negatives in a stable hash order, prefixes capped at 50 messages) that d1 is scored on. For the paired comparison, the sweep adds an evaluation-set dimension: full (as now) and subset, where subset rows read the cached per-conversation Sentinel scores, ignore flags after message 50, and take the threshold from the same validation-negative sample d1 uses. Full-split rows keep the threshold from the whole carve-out. TASK-35's doc describes the dimension; this note asks for nothing to change in the full-split run.
<!-- SECTION:NOTES:END -->
