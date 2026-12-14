---
id: TASK-37
title: Report uncertainty and a paired test for the Sentinel versus d1 comparison
status: To Do
assignee: []
created_date: '2026-12-08T15:09:29Z'
updated_date: '2026-12-12T16:07:46Z'
labels:
  - experiment
  - track-tech
  - pickup-ready
milestone: m-3
dependencies:
  - TASK-35
priority: medium
ordinal: 31000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The report's headline compares Sentinel and d1 on the same conversations (TASK-35's shared subset), but no task attaches uncertainty to the numbers. At the subset's size recall is known to about plus or minus 1.6 percentage points and false-positive rate to about 0.5, so gaps of one or two points between detectors may be noise, and TASK-24 asks for conclusions without overclaiming. Both detectors judge identical conversations, so a paired test uses that pairing and is more sensitive than comparing two separate intervals. Raised by TASK-35's alignment review on 2026-12-08. The method is core metric logic: its design is the assignee's to own and explain.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Rates reported in the sweep (recall, false-positive rate, flag rates) carry a confidence interval whose method is stated and justified (for example Wilson)
- [ ] #2 Latency-weighted F1 carries an interval from a resampling method that respects the subset design (all positives, sampled negatives, prevalence correction from TASK-35)
- [ ] #3 A paired test (for example McNemar) on the shared subset says, for each reported operating point, whether Sentinel and d1 differ beyond chance in detecting positives and in flagging negatives
- [ ] #4 Tested on synthetic data with known answers; intervals and tests computed only from committed aggregates or private per-conversation results, never shown per conversation
- [ ] #5 Corrected precision (decision-115) carries an interval whose method accounts for both groups being samples (for example the delta method or a bootstrap within each group), stated and justified; the same method covers the corrected review counts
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
2026-12-09 (Claude Code, at Yai's direction, from TASK-35's second alignment review; left to this task's owner): decision-78 gives this task the uncertainty of the threshold itself (at 1% on 7,300 validation negatives only about 73 sit above it), which AC #1 to #4 do not mention. The paired test also needs Sentinel's subset rows, which TASK-39 produces.

2026-12-10 (Claude Code, at Yai's direction, from TASK-39's AC #1/#3 alignment review): AC #5 added. Corrected precision weights each sampled group back to its population (decision-115), so its uncertainty comes from both groups' sampling; decision-115 left it with no interval, and TASK-39's check (decision-124) reports it without gating on it. Also: the paired test (AC #3) and the latency-weighted F1 interval (AC #2) need per-conversation first-flag positions, which the committed COMPARISON files cannot give. This task recomputes Sentinel's from its private cache, the shared left-out list (decision-122) and the COMPARISON thresholds, and d1's from its gated cache (decision-118).

Proposal from TASK-38 (2026-12-12), for the assignee to accept or decline; the acceptance criteria are not changed. Conversations by the same author are flagged together, so treating conversations as independent draws makes every Wilson interval somewhat too narrow, on validation and on test alike. The design effect 1 + (m - 1)rho depends on how many conversations each author has (m) and how alike their flags are (rho), not on the number of conversations. Proposed addition: an interval that resamples by author (a cluster bootstrap), or a stated reason why per-conversation intervals suffice, for the rates the report quotes. The results page's "How far a 5% target carries" section already says intervals are too narrow and points here. Priority, if accepted: medium-high, since every interval the report quotes depends on it.
<!-- SECTION:NOTES:END -->
