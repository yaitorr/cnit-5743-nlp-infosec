---
id: TASK-31
title: >-
  Write the threat model: how grooming escalates, framed as indicators and
  warnings
status: In Progress
assignee:
  - '@dbmn2212'
created_date: '2026-12-08T10:03:16Z'
updated_date: '2026-12-08T23:49:18Z'
labels:
  - track-policy
milestone: m-3
dependencies: []
documentation:
  - >-
    backlog/decisions/decision-88 -
    The-threat-model-uses-McGhees-three-stages-and-splits-signals-into-warnings-and-background-indicators-per-taxonomy-form.md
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

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Page docs/threat-model.md (branch stacked on PR 38). Stages and indicators traced to GS ids and d1 questions (AC #1); warnings vs background per form, set beside the alert rule's weights (AC #2); age-gated chat (AC #3); time a warning leaves, what it triggers, how results are read by stage; signals outside our detectors; extremism link; limitations. Plan with David's choices in project files task-31/plan.md (decision-88).
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Created 2026-12-08 by Claude Code at David's request, from TASK-30's alignment review: the brief asks for this and no task covered it.

2026-12-08: alignment reviewer checked the plan; David accepted all recommendations, including the 'outside our detectors' and 'how early' sections (decision-88). Claude Code writes the page at David's direction. Proposed brief edit (needs a team member's approval in this task's PR, decision-55): section 'How early, and at what cost?', diagram caption. Now: ends 'Real conversations don't always move through them in order.' Contradiction: under age-banded chat (Roblox since January 2026), the approach stage can move to another app, out of the detector's view. New wording: add 'Where chat is limited to nearby ages, the approach can move to another app, where the platform no longer sees it.'
<!-- SECTION:NOTES:END -->
