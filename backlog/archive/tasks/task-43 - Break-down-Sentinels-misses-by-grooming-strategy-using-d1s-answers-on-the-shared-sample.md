---
id: TASK-43
title: >-
  Break down Sentinel's misses by grooming strategy, using d1's answers on the
  shared sample
status: To Do
assignee: []
created_date: '2026-12-12T16:07:26Z'
updated_date: '2026-12-16T10:12:27Z'
labels:
  - sentinel
  - d1
  - experiment
  - track-tech
dependencies:
  - TASK-13
  - TASK-35
  - TASK-38
documentation:
  - >-
    backlog/decisions/decision-179 -
    TASK-16-TASK-17-TASK-18-and-TASK-43-close-unrun-at-the-end-of-the-tech-track-the-cascade-is-estimated-from-the-paired-counts-instead-amending-decision-106-item-4.md
priority: medium
ordinal: 37000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The brief asks whether Sentinel misses tactics that don't resemble anything in its index. TASK-38 could not answer that directly: it measured verbatim lines, and a verbatim line is not a tactic. It found that 27.2% of Sentinel's catches (clipped skewness, 5%) have no harmful-only line, and that recall is lower on grooming chats without one, in every length band skewness can flag.

d1 answers yes/no questions per grooming strategy (TASK-12, TASK-40), traced to Ringenberg et al.'s taxonomy. On the shared, seeded sample (TASK-35), d1's per-strategy answers say which strategies each grooming conversation shows, so Sentinel's catches and misses can be cut by strategy. This is the closest the project gets to tactics Sentinel misses, and it feeds Milestone 2 (where index matching falls short) and the report (TASK-34).

Inputs: TASK-13's d1 results on the sample, TASK-11's cached Sentinel scores and the sweep's thresholds (as TASK-38 reads them, with grooming_eval.sentinel_breakdown), and TASK-35's sample. Nothing is rescored. Only worth starting if TASK-13's run finishes before the 2026-12-14 cut-off. Proposed on 2026-12-12 as a TASK-38 follow-up; Yai set it at Medium.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 On the shared sample's grooming conversations, at Sentinel's reported operating points, Sentinel's catch rate is reported for each strategy d1 says is present, with n and a 95% interval whose method follows TASK-37
- [ ] #2 The breakdown says which strategies, if any, Sentinel catches less often than the sample as a whole, and states that d1's answers are a model's reading, not ground truth labels
- [ ] #3 TASK-38's harmful-only overlap is cross-tabbed with strategy, so a lower catch rate can be told apart from a lack of verbatim lines
- [ ] #4 Committed output is aggregates only, never per conversation; anything per conversation stays in results/private/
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
2026-12-15 From TASK-13's test read (Claude Code, at Yai's direction): d1, with question set version 4 and the frozen alert rule, catches 51 of 3,220 grooming conversations (1.6%) at 4.0% false alarms at the 5% target on the shared subset, fewer than random flagging would; no ablation beats random. Results: results/d1_pan2012_sweep.json. For this task: its premise, d1's per-question answers as strategy labels for Sentinel's misses, is in doubt while it is unexplained why d1 scores harmless chats higher. The owner decides whether to run it, ideally after a per-question diagnostic.

2026-12-16 (Claude Code, at Yai's direction): closed unrun at the end of the tech track and archived, decision-179. Its reasoning for this task is item 4 there.
<!-- SECTION:NOTES:END -->
