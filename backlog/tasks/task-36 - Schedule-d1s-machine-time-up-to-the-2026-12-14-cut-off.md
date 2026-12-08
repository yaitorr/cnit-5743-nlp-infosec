---
id: TASK-36
title: Schedule d1's machine time up to the 2026-12-14 cut-off
status: To Do
assignee: []
created_date: '2026-12-08T15:09:27Z'
labels:
  - d1
  - track-both
milestone: m-1
dependencies:
  - TASK-35
priority: high
ordinal: 30000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
d1 runs on one Apple-silicon machine (MPS float16, decision-20) and every d1 job competes for it. TASK-35 measured that TASK-13's run on the shared evaluation subset, capped at 50 messages, takes several days on its own, and nothing else has been costed: d1 on CONDA for TASK-15, the question-wording check on validation (TASK-12) and the alert-alone check (TASK-25). decision-59 left open whether TASK-15, TASK-24 and TASK-28 may report Sentinel alone if TASK-13 is late. Without a schedule, whichever job starts first takes the machine, and the report may lack a result it needs. Raised by TASK-35's alignment review on 2026-12-08.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Every planned d1 job (TASK-13 validation and test subset, TASK-15 on CONDA, and the checks from TASK-12 and TASK-25) is listed with its cost in machine-hours, computed from TASK-35's measured per-conversation cost or measured the same way
- [ ] #2 A run order and calendar up to 2026-12-14 ranks the jobs by what the report needs (decision-59) and states which job each later one waits for
- [ ] #3 What is dropped or reported with Sentinel alone if a job slips is decided by the team, David included, and recorded as a decision
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->
