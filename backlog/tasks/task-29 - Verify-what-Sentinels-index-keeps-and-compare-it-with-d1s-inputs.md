---
id: TASK-29
title: Verify what Sentinel's index keeps and compare it with d1's inputs
status: To Do
assignee: []
created_date: '2026-12-07T11:06:28Z'
updated_date: '2026-12-07T11:10:10Z'
labels:
  - privacy
  - track-both
milestone: m-2
dependencies: []
documentation:
  - >-
    backlog/decisions/decision-59 -
    Open-tasks-carry-a-priority-for-the-final-week-and-a-task-never-ranks-above-a-task-it-depends-on.md
priority: high
type: task
ordinal: 28000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Privacy focus area: the project needs a privacy result in the report, and the inversion experiment (TASK-16) is the riskiest piece of the final week (an unvetted inversion model, a possible separate environment). What a saved Sentinel index keeps can be settled from the pinned code alone, without TASK-11's run, and is the stronger finding: if the index stores raw text, no attack is needed to read it. This task settles that and states what each design keeps and needs as input; TASK-16 then tests only the cases where inversion matters (an embeddings-only index, or a leaked embeddings file). Split out of TASK-16 so the privacy component does not wait on the inversion test.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 What the index keeps (corpus, embeddings or both), and where save() writes each, is verified from the code at the pinned Sentinel commit and recorded with file and line references
- [ ] #2 A short comparison states what Sentinel and d1 each keep and what each needs as input, citing the code or model card for every claim
- [ ] #3 The cases where embedding inversion still matters (embeddings-only index, leaked embeddings file) are stated for TASK-16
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
Carried from TASK-16's notes (from TASK-4, Sentinel commit 66c69854; decisions 9 and 10): SentinelLocalIndex.from_texts keeps every input text as positive_corpus / negative_corpus, and save() writes them as plaintext corpus.json next to embeddings.safetensors. Confirmed on 2026-11-30 with a synthetic index. A corpus.json under artifacts/ is raw chat text and must be handled as such.
<!-- SECTION:NOTES:END -->
