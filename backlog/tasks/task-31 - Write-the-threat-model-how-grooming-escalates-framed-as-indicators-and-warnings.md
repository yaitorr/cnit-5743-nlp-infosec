---
id: TASK-31
title: >-
  Write the threat model: how grooming escalates, framed as indicators and
  warnings
status: Done
assignee:
  - '@dbmn2212'
created_date: '2026-12-08T10:03:16Z'
updated_date: '2026-12-09T15:19:10Z'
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
- [x] #1 Escalation stages and the indicators observable at each, traced to the taxonomy's strategy IDs
- [x] #2 Warnings (signals that escalation is near) distinguished from background indicators
- [x] #3 States how age-gated chat changes the threat, citing the policy analysis
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 If code changed: ruff check and pytest pass
- [x] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [x] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [x] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [x] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Page docs/threat-model.md (branch stacked on PR 38). Stages and indicators traced to GS ids and d1 questions (AC #1); warnings vs background per form, set beside the alert rule's weights (AC #2); age-gated chat (AC #3); time a warning leaves, what it triggers, how results are read by stage; signals outside our detectors; extremism link; limitations. Plan with David's choices in project files task-31/plan.md (decision-88).
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Created 2026-12-08 by Claude Code at David's request, from TASK-30's alignment review: the brief asks for this and no task covered it.

2026-12-08: alignment reviewer checked the plan; David accepted all recommendations, including the 'outside our detectors' and 'how early' sections (decision-88). Claude Code writes the page at David's direction. Proposed brief edit (needs a team member's approval in this task's PR, decision-55): section 'How early, and at what cost?', diagram caption. Now: ends 'Real conversations don't always move through them in order.' Contradiction: under age-banded chat (Roblox since January 2026), the approach stage can move to another app, out of the detector's view. New wording: add 'Where chat is limited to nearby ages, the approach can move to another app, where the platform no longer sees it.'

2026-12-09: Yai's review of the PR. Claude Code made four fixes to docs/threat-model.md at Yai's direction: the alert rule is linked on main now that TASK-25 has merged (it was 'on its branch'); the photo-request line no longer says q06 alerts alone, matching the warnings section (that waits for the validation check); the gap paragraph now says ablation 3 raises only q08, so the cost of meeting's (q12) low weight is not measured (policy analysis, section 4); the 5 to 7 minute review time is sourced to docs/review-burden.md. Plain doc paths became relative links, which lychee checks. Kept as written after review: q03 as a warning alongside q11 (decision-88). Checks: pytest 581 passed, ruff clean, lychee 0 errors, rendered page inspected. DoD #5 stays David's to attest.

Review fixes were made at Yai's direction after David's last pass: David confirms them (or asks for changes) when he attests DoD #5. DoD #4 is ticked as not applicable: the page has no runs to reproduce.

2026-12-09: DoD #5 ticked by Claude Code at Yai's direction, not by David himself: David told Yai his attestation should not block completing tasks. David gets a heads-up on GitHub and Teams. David: if any decision here (decision-88) or any review fix is one you couldn't explain without help, or you disagree with a fix, say so in the PR or Teams and the task reopens.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Added docs/threat-model.md: how grooming escalates, in McGhee et al.'s three stages, with each signal traced to its taxonomy strategy and form and its d1 question (AC #1). Signals are split per form into warnings (escalation near: explicit sexual talk, explicit secrecy, isolation with q03, moving apps, meeting, coercion) and background indicators, and set beside the alert rule's weights; the gap for moving apps and meeting is explained, not closed, because the rule is frozen, and only q08 has an ablation (AC #2, decision-88). The age-gated section, citing the policy analysis, covers near-peer posing, the earlier move off the platform and warnings that leave with the chat (AC #3). It also proposes what a warning should trigger, states signals outside our text-only detectors as limitations, and links the extremism comparison. Proposed brief edit (diagram caption, age-gated chat) is in the notes and needs a team member's approval in the PR (decision-55). No code or data; written by Claude Code at David's direction, review fixes at Yai's. DoD #5 ticked at Yai's direction on David's standing instruction, not by David (see notes). Risk: the model is from the literature and measures nothing; PAN-2012 has no stage labels or age gate.
<!-- SECTION:FINAL_SUMMARY:END -->
