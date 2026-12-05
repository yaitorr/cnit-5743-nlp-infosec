---
id: TASK-7
title: Measure Sentinel noise floor in environment A
status: To Do
assignee: []
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-04T14:40:19Z'
labels:
  - sentinel
  - boilerplate
  - track-tech
milestone: m-0
dependencies:
  - TASK-5
documentation:
  - docs/spike-b-tolerances.md
type: task
ordinal: 7000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Spike B tolerances are defined as multiples of the numerical noise floor, so it must be measured first and recorded before any A-versus-B comparison.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 A fixed set of synthetic or benign texts is committed or generated deterministically
- [ ] #2 The same index scores those texts at batch size 1 and 32; the maximum absolute score difference is recorded as noise_floor in docs/spike-b-tolerances.md
- [ ] #3 Result and date added to the decision log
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
2026-12-04 (agent, at Yai's direction, from TASK-6): an observation about d1, not Sentinel, that bears on this method. Batched and single-call answers of d1 differ by up to 6.5e-3 (probability) on MPS float16 over 24 texts, and by 7e-6 on CPU float32. So a batch-size noise floor can depend heavily on the device and dtype. Record the device and dtype Sentinel runs on when measuring the 1 vs 32 batch-size difference, and expect the number not to transfer to another device. Sentinel itself has not been measured this way yet.
<!-- SECTION:NOTES:END -->
