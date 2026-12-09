---
id: TASK-33
title: >-
  Compare grooming with extremist recruitment and design the dataset that would
  fill the gap
status: In Progress
assignee:
  - '@dbmn2212'
created_date: '2026-12-08T10:03:17Z'
updated_date: '2026-12-09T11:46:57Z'
labels:
  - track-policy
milestone: m-3
dependencies: []
documentation:
  - >-
    backlog/decisions/decision-85 -
    TASK-33-compares-the-briefs-three-shared-indicators-and-four-divergent-ones-adds-a-section-on-adapting-detectors-to-new-harms-and-describes-d1s-extremism-questions-without-writing-them.md
  - >-
    backlog/decisions/decision-86 -
    The-extremism-dataset-design-takes-confirmed-cases-from-platform-safety-records-and-harmless-examples-from-consented-donation-with-taxonomy-based-labels-and-IRB-oversight.md
  - >-
    backlog/decisions/decision-87 -
    Conversations-already-reported-to-NCMEC-never-enter-the-extremism-research-dataset-text-included.md
  - >-
    backlog/decisions/decision-99 -
    Any-case-in-which-apparent-abuse-material-or-enticement-of-a-minor-is-found-at-any-stage-is-reported-and-excluded-from-the-extremism-research-dataset-text-included.md
  - >-
    backlog/decisions/decision-100 -
    The-extremism-dataset-is-kept-for-the-life-of-its-IRB-approval-an-outside-board-can-stop-collection-a-third-annotator-settles-ties-and-donors-can-withdraw-before-analysis.md
priority: high
type: docs
ordinal: 32000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The brief: compare sexual grooming with extremist recruitment in game chat (shared indicators such as trust-building, secrecy and moving off-platform; differences such as ideology vs sexualization; contact that can run both ways), and lead the design and ethics of the dataset we would build to fill the gap. Ground rule: the dataset design stays at the level of collection protocol and oversight; we generate no predatory or extremist conversations.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Comparison of indicators, shared and divergent, citing the brief's extremism sources
- [ ] #2 Dataset-gap design: collection protocol, consent and oversight, labelling, retention and access, with no generated conversations
- [ ] #3 Bias stakes stated: risk of over-flagging kids for religious, political or ironic speech
- [ ] #4 Adapting to new harms: what each detector needs to cover a new harm (Sentinel an index of confirmed cases, d1 new questions plus labelled cases to check them), and what the extremism questions would need to cover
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
1. Page docs/extremism-and-dataset-gap.md (branch stacked on PR 34; PR 34 merges first).
2. Comparison: the brief's three shared indicators mapped to taxonomy strategies, plus four divergent ones; every claim cited, secondhand sources flagged (decision-85).
3. Dataset-gap design at protocol level, no generated conversations: sources, consent, oversight, labels (decision-86), a rule for minors' sexual content, and its own retention rule set against the policy analysis's rules.
4. Adapting to new harms (AC #4).
5. Bias stakes, with the reporting route by jurisdiction.
6. Alignment review again before the PR; plan in project files task-33/plan.md.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Created 2026-12-08 by Claude Code at David's request, from TASK-30's alignment review: the brief asks for this and no task covered it.

2026-12-08: plan checked by an alignment reviewer; David accepted all eight recommendations (decisions 85 and 86). Claude Code writes the page at David's direction. Proposed brief edit (needs a team member's approval in this task's PR, decision-55): section 'Beyond sexual grooming', point 'Adapting to new harms'. Now: 'only writing new questions for d1'. Contradiction: d1's questions cannot be checked without labelled cases either. New wording: 'd1 needs only new questions to run, but labelled cases to check them.'

2026-12-08: draft page docs/extremism-and-dataset-gap.md, written by Claude Code at David's direction, adversarially reviewed and fixed. David confirmed the details the page fills in: retention for the life of the IRB approval with yearly review and destruction at its end; an outside board (child safety, civil liberties, counter-extremism) that can stop collection; a third annotator for ties; donor withdrawal before analysis; no re-contact; one extremism code per divergent indicator; abuse material removed at the platform and the researchers' copy destroyed if any is found later; the extremism-only-with-grooming alert left as an open question for the report. Open: whether cases already reported to NCMEC can enter the dataset. EU law (DSA Art. 18, TCO scope) still to verify against the texts before the report.

2026-12-08: David chose to exclude cases already reported to NCMEC from the dataset, text included (decision-87).

2026-12-09: review changes by Claude Code at Yai's direction (repo owner, reviewing; David agreed that Yai proceed without him). Restored decision-70, deleted by accident in 9959734. Decision-99 replaces decision-87: any case with apparent abuse material or enticement found at any stage is reported and excluded, since removing images at the platform creates the knowledge that requires a report. Decision-100 records the details David confirmed on 2026-12-08, moved from these notes. Page: the divergence now also runs from grooming's side (no GS-04, maybe no GS-06, so only coercion could alert alone); the fourth extremism code is coerced self-harm or violence, not 764 membership; DSA Art. 18 and the TCO Regulation's Art. 14(5) and recital 14 read on EUR-Lex 2026-12-09, so EU law is verified; the US-EU reporting route is an open question for the report, as decision-94 covers state privacy law only. Brief edit approved by Yai as proposed.

2026-12-09: further review changes by Claude Code at Yai's direction, made directly instead of as review comments (David to catch up): the grooming comparison set holds only cases stopped before enticement, so the overlap is measured only in part; d1 needs labelled cases again whenever its questions change, kept in the enclave, never in the deployed detector; extremism questions are a separate recruitment variant, leaving the frozen version 3 grooming set (decision-82) unchanged; full-length conversations are kept so earliness can be measured.
<!-- SECTION:NOTES:END -->
