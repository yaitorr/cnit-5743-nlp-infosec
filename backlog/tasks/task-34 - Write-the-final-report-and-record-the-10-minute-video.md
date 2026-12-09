---
id: TASK-34
title: Write the final report and record the 10-minute video
status: To Do
assignee: []
created_date: '2026-12-08T10:03:18Z'
updated_date: '2026-12-09T03:54:04Z'
labels:
  - track-both
milestone: m-3
dependencies:
  - TASK-33
priority: high
type: docs
ordinal: 33000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Final deliverables (week 8): written report (50%) and 10-minute video (30%), done together. Draws on every results task and the policy analysis (TASK-30). Exports go in dist/ named YYYY-MM-DD_ytorresv_CNIT-57400_<work>.<ext>.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Report covers how early, who is wrongly flagged, what is retained, policy recommendations and the dataset-gap design
- [ ] #2 Video is 10 minutes or less and covers the same questions
- [ ] #3 Exports in dist/ with the naming convention; no chat text in either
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
Created 2026-12-08 by Claude Code at David's request, from TASK-30's alignment review: the brief asks for this and no task covered it. Work starts Monday 2026-12-14 per decision-59. Priority set High as a final deliverable; adjust if it conflicts with decision-59's rule on dependencies.

2026-12-08, from TASK-32 (decision-89): the report's ethics and trustworthiness discussion should draw on docs/trustworthy-computing.md, which summarises fairness, privacy, transparency, accountability and robustness across both detectors and the review process.

2026-12-09, from TASK-30 (the PR 34 review, at Yai's direction): before the report cites the policy analysis, check the sources it marks as secondary against primary text (its section 6, item 1: the MDL 3166 counts and the Ninth Circuit ruling, the state-suit list, Lawshe v. Verizon, and the state table rows not read clause by clause).

2026-12-09 (Yai's call): in the source checks above, the MDL 3166 counts are optional; the report may cite the tracker's figures as approximate, naming the source.

<!-- SECTION:NOTES:END -->
