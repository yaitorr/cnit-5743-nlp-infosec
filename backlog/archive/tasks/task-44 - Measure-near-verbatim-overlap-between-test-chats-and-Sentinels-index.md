---
id: TASK-44
title: Measure near-verbatim overlap between test chats and Sentinel's index
status: To Do
assignee: []
created_date: '2026-12-12T16:07:30Z'
updated_date: '2026-12-16T10:27:15Z'
labels:
  - sentinel
  - experiment
  - track-tech
dependencies:
  - TASK-38
documentation:
  - >-
    backlog/decisions/decision-180 -
    TASK-41-TASK-44-and-TASK-47-close-unrun-at-the-end-of-the-tech-track-the-report-names-near-verbatim-overlap-and-the-consensual-adult-case-as-limitations.md
priority: low
ordinal: 38000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
TASK-38 counts a conversation as overlapping Sentinel's index only when one of its messages appears word for word on the index's harmful side and not on its benign side (decision-135). Paraphrased or lightly edited lines count as no overlap, so the share of recall resting on what the index already holds is probably understated. Without this task, the report has to name that as a limitation.

Measuring near-verbatim overlap needs each test message's nearest-neighbour similarity to the index's harmful and benign sides. TASK-11's cache keeps log ratios, not similarities, so this needs encoding the test split again (rescoring). Low priority: it does not fit before the 2026-12-14 cut-off, and is recorded so the limitation has a task behind it. Proposed on 2026-12-12 as a TASK-38 follow-up.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Each test conversation's highest harmful-side and benign-side nearest-neighbour similarity is computed at the pinned Sentinel commit and encoder revision, and kept in results/private/
- [ ] #2 A similarity cut for near-verbatim is chosen and justified before results are read, and recorded as a decision
- [ ] #3 TASK-38's recall-without-overlap analysis is repeated with near-verbatim overlap, and the result says how much it changes
- [ ] #4 Committed output is aggregates only; no text, ids or per-conversation rows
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
2026-12-16 (Claude Code, at Yai's direction): closed unrun at the end of the tech track and archived, decision-180. Its reasoning for this task is item 1 there.
<!-- SECTION:NOTES:END -->
