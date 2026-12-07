---
id: TASK-24
title: 'Write the privacy comparison: index matching vs d1'
status: To Do
assignee: []
created_date: '2026-11-24T10:36:00Z'
updated_date: '2026-12-07T11:10:10Z'
labels:
  - track-policy
  - privacy
milestone: m-2
dependencies:
  - TASK-29
  - TASK-11
  - TASK-13
documentation:
  - >-
    backlog/decisions/decision-59 -
    Open-tasks-carry-a-priority-for-the-final-week-and-a-task-never-ranks-above-a-task-it-depends-on.md
priority: high
type: task
ordinal: 24000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
TASK-29 verifies what Sentinel's index keeps and states what each design keeps and needs as input; TASK-16 measures whether stored embeddings can be inverted. This task is the policy argument built on them: what each design costs in privacy, weighed against the Sentinel and d1 detection results, and what that means for a platform choosing between them.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Argument states what each design retains, what it needs as input, and the privacy risk that follows, citing TASK-29's findings and TASK-16's inversion results if they are available
- [ ] #2 Trade-offs weighed against detection performance from the Sentinel and d1 results, without overclaiming
- [ ] #3 Recommendation or open questions for a platform stated plainly
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-07 (proposed by Yai, for David to agree in the pull request): depends on TASK-29 instead of TASK-16, so the privacy argument rests on what Sentinel's index keeps and does not wait on the inversion test. TASK-16's results strengthen it if they arrive in time. Acceptance criterion #1 reworded to match.
<!-- SECTION:NOTES:END -->
