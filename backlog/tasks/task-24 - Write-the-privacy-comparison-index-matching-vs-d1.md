---
id: TASK-24
title: 'Write the privacy comparison: index matching vs d1'
status: Done
assignee:
  - '@dbmn2212'
created_date: '2026-11-24T10:36:00Z'
updated_date: '2026-12-16T19:47:30Z'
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
- [x] #1 Argument states what each design retains, what it needs as input, and the privacy risk that follows, citing TASK-29's findings and TASK-16's inversion results if they are available
- [x] #2 Trade-offs weighed against detection performance from the Sentinel and d1 results, without overclaiming
- [x] #3 Recommendation or open questions for a platform stated plainly
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-07 (proposed by Yai, for David to agree in the pull request): depends on TASK-29 instead of TASK-16, so the privacy argument rests on what Sentinel's index keeps and does not wait on the inversion test. TASK-16's results strengthen it if they arrive in time. Acceptance criterion #1 reworded to match.

2026-12-07, from TASK-25 (David's request, written by Claude Code): cover retention of chats that are not flagged. Questions for the comparison: are unflagged chats deleted after scoring, kept, or used to train the model? d1 needs only the current conversation at scoring time and keeps nothing itself (the alert rule, docs/alert-rule.md, stores nothing; per-prefix scores stay in results/private/), so discarding unflagged chats costs d1 nothing. Sentinel's index holds past chats as embeddings (and possibly text: TASK-29 checks), so a discard policy limits what the index can contain. Training on unflagged chats came up in TASK-22 and was left out as undecided; it uses the conversations of people nobody suspected, which the privacy argument has to weigh. This answers the brief's 'what is retained' question for both designs.

2026-12-16 (David): closed. The argument lives in the report's 'Privacy: What Each Design Keeps' section (TASK-34), not a separate docs page: what each design keeps and needs as input (TASK-29), the central risk of a stored index of children's abuse conversations, unflagged and cleared chats deleted after 90 days (decision-90), weighed against the detection results (TASK-13, TASK-37), and the recommendation (decision-156: Sentinel for now with its index under policy, privacy first stays the goal). TASK-16 closed unrun, so inversion is an open question (decision-179). David closed the task in his own words in the project thread ('close task-24'), which this records as his DoD #1 attestation. Recorded by Claude Code at David's direction.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
The privacy comparison was written as the report's 'Privacy: What Each Design Keeps' section rather than a separate page. Sentinel keeps example messages as plain text beside their embeddings and shows reviewers up to five stored messages per score; d1 keeps nothing but re-reads the whole chat each call. Weighed against the results (d1 caught fewer than random flagging; Sentinel 22.9% on the same subset), the recommendation is Sentinel for now with its index under deletion, rebuild and review rules, privacy first remaining the goal (decision-156). Embedding inversion is an open question (TASK-16 closed unrun).
<!-- SECTION:FINAL_SUMMARY:END -->
