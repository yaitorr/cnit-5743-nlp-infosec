---
id: TASK-39
title: >-
  Report Sentinel on the evaluation subset and check it against its full-split
  results
status: To Do
assignee: []
created_date: '2026-12-09T18:51:50Z'
due_date: '2026-12-14'
labels:
  - experiment
  - track-tech
milestone: m-3
dependencies:
  - TASK-13
  - TASK-35
documentation:
  - docs/evaluation-subset.md
priority: high
ordinal: 35000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The report's headline compares Sentinel with d1 on TASK-35's shared subset (decisions 77 and 78), so Sentinel needs comparison rows on the same realized conversations, capped at 50 messages, with its threshold taken from the same realized validation negatives as d1's. TASK-11 (Done) produced Sentinel's full-split rows only and left the subset rows until TASK-13 has realized its ids (decision-79); TASK-13's criteria cover d1 alone, so no task owned this. Sentinel's per-message log ratios are cached (TASK-11), so none of this reruns Sentinel. docs/evaluation-subset.md describes the sweep dimension, the prevalence correction and the three-step check. Raised by TASK-35's second alignment review on 2026-12-09; Yai chose a separate task over widening TASK-13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Sentinel rows on the realized subset (realized() over TASK-13's finished ids), prefixes capped at 50 messages, with one threshold per configuration and target rate chosen on the realized validation negatives capped at 50 and used unchanged for the full and flagged-slice rows (decisions 75 and 78), computed from TASK-11's score cache without rerunning Sentinel
- [ ] #2 The sweep format gains the full/subset dimension, the threshold source and each group's realized sampling fraction (decision-79), and subset rows report precision, F1, latency-weighted F1 and reviews per 1,000 with the prevalence correction in docs/evaluation-subset.md; raw subset precision never appears unlabelled
- [ ] #3 The three-step full-versus-subset check (sample uncapped at the full threshold, then capped, then at the subset threshold) is reported as aggregates; a step-1 gap larger than the subset's confidence intervals is investigated before any d1 test result is read
- [ ] #4 Tested on synthetic data; ruff check, pytest and scripts/test_envs.py pass
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->
