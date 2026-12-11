---
id: TASK-26
title: 'Spike B: evaluate gates 2 and 3 for the single environment'
status: To Do
assignee: []
created_date: '2026-12-05T12:42:14Z'
updated_date: '2026-12-11T23:46:38Z'
labels:
  - sentinel
  - d1
  - track-tech
  - pickup-ready
milestone: m-1
dependencies:
  - TASK-8
  - TASK-11
documentation:
  - docs/spike-b-tolerances.md
priority: low
type: spike
ordinal: 25000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Split out of TASK-8 at Yai's direction (2026-12-05). Gates 2 and 3 of docs/spike-b-tolerances.md compare flag decisions, so they need the operating threshold chosen on environment A and a full scoring of the PAN-2012 test set, both of which TASK-11 produces. Only needed if TASK-8 found gates 1a and 1b passing: all gates must pass, so if either failed, the single environment is already rejected and this task is archived instead of done. Environment B is the separate uv project in envs/spike-b/ (TASK-8).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Which score the operating threshold is defined on (returned score or log ratio) is settled with the owner and recorded in docs/spike-b-tolerances.md before either gate is evaluated
- [ ] #2 Gate 2 evaluated: agreement of flag decisions, A vs B, at the operating threshold from TASK-11, recorded against its 99.5% limit
- [ ] #3 Gate 3 evaluated on the PAN-2012 test set: flipped per-conversation flags and flipped first-flagging-message indices, A vs B, recorded against the zero-flip limit (counts only, conversations by id)
- [ ] #4 TASK-8 provisional decision confirmed or reversed in the decision log, with reasoning
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->
