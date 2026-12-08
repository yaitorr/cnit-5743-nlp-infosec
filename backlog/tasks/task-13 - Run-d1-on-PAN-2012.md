---
id: TASK-13
title: Run d1 on PAN-2012
status: To Do
assignee: []
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-07T13:27:14Z'
labels:
  - d1
  - experiment
  - track-tech
milestone: m-1
dependencies:
  - TASK-9
  - TASK-10
  - TASK-12
  - TASK-25
  - TASK-22
priority: high
type: task
ordinal: 13000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
First early-detection results for the typed-question decision model, on the same splits and thresholding protocol as Sentinel so the comparison is fair.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Per-question probabilities saved for every evaluated prefix (private results only)
- [ ] #2 The alert rule from TASK-25 is applied unchanged, and it was fixed before any test result was seen
- [ ] #3 Same split and threshold-setting protocol as Sentinel; aggregate results committed under results/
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
2026-12-06 (agent, at Yai's direction): report aggregate results in the sweep file format TASK-11 sets, so notebooks/overview.py can compare detectors on the same grid (decision-39).

2026-12-07 (from TASK-10's alignment review, agreed with Yai): 'same threshold-setting protocol as Sentinel' (#3) means d1's operating threshold is chosen on the same validation carve-out of train (decision-58), never on train or test, even though d1 is not built from train; reuse TASK-11's helper. Take p and the max_fpr values from TASK-22, and report on the full split and on the flagged slice (decision-56).

2026-12-07, from TASK-12 (David's choice, written by Claude Code): save grooming_eval.questions.load().version with each run's results, so every result traces to the exact question wording and tags. Each version is pinned to a content hash (decision-64); version 2 is current.
<!-- SECTION:NOTES:END -->
