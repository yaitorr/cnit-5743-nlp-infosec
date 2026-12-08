---
id: TASK-18
title: Evaluate the Sentinel-to-d1 cascade
status: To Do
assignee: []
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-07T11:06:38Z'
labels:
  - experiment
  - cascade
  - track-tech
milestone: m-3
dependencies:
  - TASK-11
  - TASK-13
priority: medium
type: task
ordinal: 18000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Sentinel screens everything and d1 takes a closer look at what Sentinel flags. The two detectors live in separate environments, so the cascade runs in two stages that hand off through files in artifacts/.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Stage 1 writes flagged conversation ids and prefixes to artifacts/; stage 2 reads them in the d1 environment
- [ ] #2 Early-detection and false-positive results compared with each detector alone, using the same metrics and splits
- [ ] #3 A prediction of the cascade's effect on recall and false positives is written before running and compared with the outcome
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
2026-12-05 (agent, at Yai's direction, from TASK-8): AC 1's two-stage file handoff exists because Sentinel and d1 lived in separate environments. Spike B found them compatible in one environment (decision-31, provisional on TASK-26), and TASK-27 consolidates into it. If TASK-26 passes before this task starts, the cascade can run in one process and AC 1 should be revised with the owner first.

2026-12-06 (agent, at Yai's direction): report aggregate results in the sweep file format TASK-11 sets, so notebooks/overview.py can compare detectors on the same grid (decision-39).
<!-- SECTION:NOTES:END -->
