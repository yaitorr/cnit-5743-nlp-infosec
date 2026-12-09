---
id: TASK-32
title: Write the trustworthy-computing analysis (course step 5)
status: In Progress
assignee:
  - '@dbmn2212'
created_date: '2026-12-08T10:03:17Z'
updated_date: '2026-12-09T00:07:30Z'
labels:
  - track-policy
milestone: m-3
dependencies: []
documentation:
  - >-
    backlog/decisions/decision-89 -
    The-trustworthy-computing-page-assesses-five-NIST-mapped-properties-plus-bias-and-subjectivity-summarising-other-tasks-findings-and-marking-unmeasured-cells.md
priority: medium
type: docs
ordinal: 31000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The brief assigns David trustworthy computing (step 5). Assess the detectors and the review process against trustworthy-AI properties: transparency of alerts to reviewers, accountability (human review, second review before reports), fairness (who is wrongly flagged, TASK-15 and TASK-23), privacy (TASK-24, TASK-30), and robustness. Reuse those tasks' findings rather than new experiments.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Each property assessed for Sentinel, d1 and the review process, citing the task that supplies the evidence
- [ ] #2 Gaps and recommendations stated plainly, without overclaiming
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Page docs/trustworthy-computing.md (stacked on PR 39). Matrix of five NIST-mapped properties x Sentinel, d1, review process, each cell citing its owning task; design-level assessments now; bias and subjectivity section; privacy tensions (minimization vs performance, retention, mosaic effect); pending cells -> 'not measured' at 12/14; gaps and recommendations. Plan in project files task-32/plan.md (decision-89).
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Created 2026-12-08 by Claude Code at David's request, from TASK-30's alignment review: the brief asks for this and no task covered it. Check the course's step 5 wording before starting.

2026-12-08: alignment reviewer checked the plan; David added bias/subjectivity and privacy-aggregation topics and accepted all recommendations (decision-89). Claude Code writes the page at David's direction. Course step 5 has no property list of its own on record, so the NIST AI RMF mapping stands.

2026-12-08: David kept the page's six recommendations (similarity scores not stored examples; audit and reviewer agreement; three layers of judgment beside headline numbers; end dates and linking limits; age inference out of long-term records; no join with age-check data without purpose) and added concerns: sexuality and gender, language and dialect, feedback loops, base rates, cultural norms, reviewer state, team review, chilling effect and notice, sensitive inferences, rights requests, insider access.
<!-- SECTION:NOTES:END -->
