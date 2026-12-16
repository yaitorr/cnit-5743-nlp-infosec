---
id: TASK-47
title: Measure false flags on consensual adult chat in PAN-2012's harmless set
status: To Do
assignee: []
created_date: '2026-12-15T22:37:02Z'
updated_date: '2026-12-16T10:27:16Z'
labels:
  - bias
  - experiment
  - track-both
dependencies: []
references:
  - >-
    backlog/decisions/decision-171 -
    TASK-15-reports-Sentinel-alone-on-CONDA-drops-the-cleaner-ablation-and-keeps-the-results-page-amending-decision-106-item-3-and-decision-6.md
  - results/d1_pan2012_question_share.json
  - results/sentinel_pan2012_breakdown.json
documentation:
  - >-
    backlog/decisions/decision-180 -
    TASK-41-TASK-44-and-TASK-47-close-unrun-at-the-end-of-the-tech-track-the-report-names-near-verbatim-overlap-and-the-consensual-adult-case-as-limitations.md
priority: low
ordinal: 41000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
PAN-2012's harmless conversations include consensual sexual chat between adults, which the project brief names as a built-in hard case: explicit content with no grooming. TASK-15 was cut to fit the deadline and did not measure it (decision-171): no one knows how often Sentinel or d1 flags these chats, and d1's alert-driving questions answer yes about as often on harmless chats as on grooming (TASK-13's question check), which this case may explain. Low priority because a platform built for children should see little consensual adult chat, so the case matters less there than in PAN-2012. PAN-2012 does not label which harmless chats are adult cybersex, so finding them is part of the task, and any labelling must look at raw chat only under the data-handling rules in AGENTS.md (counts and addresses, never text, and disclosed).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 A stated, reproducible way to identify consensual adult sexual chat among PAN-2012's harmless test conversations, with its limits (what it misses or wrongly includes), chosen before any detector score on those chats is read
- [ ] #2 Sentinel's false-flag rate on those chats at the reported operating points, beside other harmless chats of the same length and author count, with Wilson intervals
- [ ] #3 d1's false-flag rate on those chats on the comparison subset, or a stated reason it cannot be given
- [ ] #4 Committed outputs are aggregates only; any per-conversation labels or rows stay in results/private/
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
2026-12-16 (Claude Code, at Yai's direction): closed unrun at the end of the tech track and archived, decision-180. Its reasoning for this task is item 2 there.
<!-- SECTION:NOTES:END -->
