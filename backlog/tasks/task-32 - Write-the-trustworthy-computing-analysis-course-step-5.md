---
id: TASK-32
title: Write the trustworthy-computing analysis (course step 5)
status: Done
assignee:
  - '@dbmn2212'
created_date: '2026-12-08T10:03:17Z'
updated_date: '2026-12-16T19:02:59Z'
labels:
  - track-policy
milestone: m-3
dependencies: []
documentation:
  - >-
    backlog/decisions/decision-89 -
    The-trustworthy-computing-page-assesses-five-NIST-mapped-properties-plus-bias-and-subjectivity-summarising-other-tasks-findings-and-marking-unmeasured-cells.md
priority: high
type: docs
ordinal: 31000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The brief assigns David trustworthy computing (step 5). Assess the detectors and the review process against trustworthy-AI properties: transparency of alerts to reviewers, accountability (human review, second review before reports), fairness (who is wrongly flagged, TASK-15 and TASK-23), privacy (TASK-24, TASK-30), and robustness. Reuse those tasks' findings rather than new experiments.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Each property assessed for Sentinel, d1 and the review process, citing the task that supplies the evidence
- [x] #2 Gaps and recommendations stated plainly, without overclaiming
- [x] #3 Answers the instructor's 'innocent until proven guilty' question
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
Page docs/trustworthy-computing.md (stacked on PR 39). Matrix of five NIST-mapped properties x Sentinel, d1, review process, each cell citing its owning task; design-level assessments now; bias and subjectivity section; privacy tensions (minimization vs performance, retention, mosaic effect); pending cells -> 'not measured' at 12/14; gaps and recommendations. Plan in project files task-32/plan.md (decision-89).
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Created 2026-12-08 by Claude Code at David's request, from TASK-30's alignment review: the brief asks for this and no task covered it. Check the course's step 5 wording before starting.

2026-12-08: alignment reviewer checked the plan; David added bias/subjectivity and privacy-aggregation topics and accepted all recommendations (decision-89). Claude Code writes the page at David's direction. Course step 5 has no property list of its own on record, so the NIST AI RMF mapping stands.

2026-12-08: David kept the page's six recommendations (similarity scores not stored examples; audit and reviewer agreement; three layers of judgment beside headline numbers; end dates and linking limits; age inference out of long-term records; no join with age-check data without purpose) and added concerns: sexuality and gender, language and dialect, feedback loops, base rates, cultural norms, reviewer state, team review, chilling effect and notice, sensitive inferences, rights requests, insider access.

From TASK-38 (2026-12-12, Yai), for the robustness and fairness properties:

- Robustness, an evasion hypothesis. Harmless chats by authors already on Sentinel's index side are flagged less often than new authors' chats: with clipped skewness at the 5% target, among chats long enough to flag (6+ messages, 2+ authors), 5.6% against 17.2%. An account that builds a harmless history before grooming (aging) might therefore score lower than a new one. Yai judges aging a larger risk than hopping between fresh accounts, which would be flagged at the newcomer rate. PAN-2012 has no account histories over time, so this is a hypothesis for the threat model and the recommendations, not a finding.
- Fairness. Who is wrongly flagged depends on whether the index already holds their history. Over all chats the gap is small (2.8% against 2.4%), because most chats are too short to flag. TASK-15 has the suggestion to report it as a grouping.
- Transparency for reviewers. Validation holds only new authors (decision-72), so a threshold's promised false-alarm rate describes newcomers. Intervals are also somewhat too narrow, because an author's conversations are flagged together (TASK-37 owns the interval method). TASK-38's notes and the results page have the details.

2026-12-16 (Claude Code, at David's direction): docs/trustworthy-computing.md updated with the results now on main (TASK-11, 13, 15, 28, 37, 38, 39; decisions 154, 156, 179, 180) and an 'Innocent until proven guilty' section for AC #3. An editorial review's fixes were applied: the d1 adult-chat point is scoped as a post-hoc check, the new-author gap is called a diagnostic, safeguards cite the policy analysis where no decision covers them, and d1's failure is scoped to our question set and alert rule. Two of the six recommendations from 2026-12-08 were replaced now that results exist: 'Fairness and validity are not known yet' became 'Validity is measured, and low' and 'Fairness is measured only in part'; 'Draft policy' became 'Privacy first is the goal, not today's choice' (decision-156). Added: 'Scores are not probabilities' (decision-179). DoD #5 and the AC ticks are David's.

2026-12-16: David checked the rendered page on GitHub (DoD #3, tables render well) and attested DoD #5 himself in the project thread; Claude Code ticked both on his word.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
docs/trustworthy-computing.md assesses Sentinel, d1 and the review process against five NIST AI RMF properties, ordered by the project's priorities (privacy, transparency, fairness, then accountability and robustness; David, 2026-12-16), with every cell citing the task or decision that supplies its evidence (AC #1). Results come from TASK-11, 13, 15, 28, 37, 38, 39 and TASK-29's index check; d1 on game chat, the consensual-adult case, embedding inversion and calibration are marked not measured (decisions 179, 180). Sections on privacy tensions (led by the central risk that Sentinel's index stores abuse conversations; consent, purpose, hosted models, retention, mosaic effect) and on bias and subjectivity (data, algorithmic, automation, ground truth, including our cost values and the selected expert labels). An 'Innocent until proven guilty' section answers the instructor's question with six safeguards (AC #3). Gaps and recommendations are scoped to what was measured, after an editorial review's 19 fixes (AC #2). No code changed; link, report and hygiene tests pass (environment B; the full suite's 150 setup errors are models not downloaded in the agent's container). Claude Code wrote the page at David's direction; DoD #3 (rendered page inspected) and DoD #5 (owner can explain the decisions) are David's to attest. Risk: rates' intervals treat conversations as independent (TASK-37).
<!-- SECTION:FINAL_SUMMARY:END -->
