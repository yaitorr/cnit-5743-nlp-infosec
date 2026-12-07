---
id: TASK-17
title: Calibration and review-threshold analysis
status: To Do
assignee: []
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-07T10:57:03Z'
labels:
  - experiment
  - track-both
milestone: m-2
dependencies:
  - TASK-11
  - TASK-13
  - TASK-22
type: task
ordinal: 17000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Calibration results tell a platform what a review threshold costs: how many conversations humans must review and how many positives slip through. This is the bridge between the technical results and the policy analysis.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Calibration measured for d1 probabilities and, where meaningful, Sentinel scores
- [ ] #2 For several thresholds: reviews per N conversations and missed positives, with caveats about PAN-2012 class balance
- [ ] #3 Presented in a form the policy lead can use directly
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
2026-12-07 (from TASK-10's alignment review, agreed with Yai): the validation carve-out helper that decision-2 gave this task is now built in TASK-11 (decision-58, which supersedes decision-2); reuse it rather than building another. 'Reviews per N conversations' counts PAN-2012 segments, which are cut at 25-minute gaps and nominally capped at 150 messages, not whole chats, so a platform's per-chat review load differs; say so when presenting to the policy lead. Report on the full split and on the flagged slice (decision-56).
<!-- SECTION:NOTES:END -->
