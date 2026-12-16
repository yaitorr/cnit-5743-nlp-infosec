---
id: TASK-18
title: Evaluate the Sentinel-to-d1 cascade
status: To Do
assignee: []
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-16T10:12:27Z'
labels:
  - experiment
  - cascade
  - track-tech
milestone: m-3
dependencies:
  - TASK-11
  - TASK-13
documentation:
  - >-
    backlog/decisions/decision-179 -
    TASK-16-TASK-17-TASK-18-and-TASK-43-close-unrun-at-the-end-of-the-tech-track-the-cascade-is-estimated-from-the-paired-counts-instead-amending-decision-106-item-4.md
priority: medium
type: task
ordinal: 18000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Sentinel screens everything and d1 takes a closer look at what Sentinel flags. The two detectors live in separate environments, so the cascade runs in two stages that hand off through files in artifacts/.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Stage 1 runs where Sentinel is installed: from TASK-11's private message-score cache and the committed sweep's thresholds it writes flagged conversation ids and first-flag prefixes to results/private/ with grooming_eval.private_io; stage 2 reads that file in the d1 environment, which can read the cache but not rebuild Sentinel's per-configuration scores (decision-98)
- [ ] #2 Early-detection and false-positive results compared with each detector alone, using the same metrics and splits
- [ ] #3 A prediction of the cascade's effect on recall and false positives is written before running and compared with the outcome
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
2026-12-05 (agent, at Yai's direction, from TASK-8): AC 1's two-stage file handoff exists because Sentinel and d1 lived in separate environments. Spike B found them compatible in one environment (decision-31, provisional on TASK-26), and TASK-27 consolidates into it. If TASK-26 passes before this task starts, the cascade can run in one process and AC 1 should be revised with the owner first.

2026-12-06 (agent, at Yai's direction): report aggregate results in the sweep file format TASK-11 sets, so notebooks/overview.py can compare detectors on the same grid (decision-39).

2026-12-09 (agent, at Yai's direction as repo owner): AC #1 revised. The hand-off is per-conversation output, so it belongs in results/private/ (git-ignored), not artifacts/. TASK-11 left a private cache of per-message log ratios there, read through grooming_eval.private_io with a provenance check. Sentinel's aggregators are needed to rebuild per-configuration scores, so stage 1 runs in Sentinel's environment (decision-98).

2026-12-09 (Claude Code, at Yai's direction, from TASK-35's second alignment review; left to this task's owner): AC #1 takes stage 1's thresholds from the committed sweep, which holds Sentinel's full-split, uncapped thresholds. d1 exists only on TASK-35's capped subset, with thresholds from the realized validation negatives (decision-78), so the cascade as written would mix two threshold protocols. Decide which one the cascade uses (TASK-39 produces Sentinel's subset thresholds).

2026-12-15 From TASK-13's test read (Claude Code, at Yai's direction): d1, with question set version 4 and the frozen alert rule, catches 51 of 3,220 grooming conversations (1.6%) at 4.0% false alarms at the 5% target on the shared subset, fewer than random flagging would; no ablation beats random. Results: results/d1_pan2012_sweep.json. For this task: a cascade with d1 as the second stage loses most of its value while d1 is below chance; decision-106 item 4 already ranks it to drop first.

2026-12-16 (Claude Code, at Yai's direction): closed unrun at the end of the tech track and archived, decision-179. Its reasoning for this task is item 1 there.
<!-- SECTION:NOTES:END -->
