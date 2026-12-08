---
id: TASK-31
title: >-
  Write the threat model: how grooming escalates, framed as indicators and
  warnings
status: In Progress
assignee:
  - '@dbmn2212'
created_date: '2026-12-08T10:03:16Z'
updated_date: '2026-12-08T22:02:22Z'
labels:
  - track-policy
milestone: m-3
dependencies: []
priority: medium
type: docs
ordinal: 30000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The brief gives the policy lead a threat model of how grooming escalates, framed as indicators and warnings. Build it on the taxonomy (docs/grooming-taxonomy.md) and the d1 question set: which observable signals come first, which warn of escalation (media progression, isolation, meeting), and how age bands shift the threat (docs/policy-analysis.md, section 4). It frames the report's 'how early' question.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Escalation stages and the indicators observable at each, traced to the taxonomy's strategy IDs
- [ ] #2 Warnings (signals that escalation is near) distinguished from background indicators
- [ ] #3 States how age-gated chat changes the threat, citing the policy analysis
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
Created 2026-12-08 by Claude Code at David's request, from TASK-30's alignment review: the brief asks for this and no task covered it.
<!-- SECTION:NOTES:END -->
