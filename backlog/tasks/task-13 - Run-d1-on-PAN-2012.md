---
id: TASK-13
title: Run d1 on PAN-2012
status: To Do
assignee: []
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-08T20:01:39Z'
due_date: '2026-12-14'
labels:
  - d1
  - experiment
  - track-tech
milestone: m-1
dependencies:
  - TASK-9
  - TASK-10
  - TASK-12
  - TASK-22
  - TASK-25
  - TASK-35
priority: high
type: task
ordinal: 13000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
First early-detection results for the typed-question decision model, on the same splits and thresholding protocol as Sentinel so the comparison is fair.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Per-question probabilities saved for every evaluated prefix (private results only)
- [ ] #2 The alert rule from TASK-25 is applied unchanged, and it was fixed before any test result was seen
- [ ] #3 Same split and threshold-setting protocol as Sentinel; aggregate results committed under results/
- [ ] #4 A stopped d1 run resumes where it left off, losing at most the conversation in progress: each finished conversation's per-question answers (prefixes 1 to 50) are saved under results/private/ before the next starts, a restart rebuilds TASK-35's order and skips saved ids, and a test on synthetic data stops a run and checks the resumed output matches an uninterrupted one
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
2026-12-06 (agent, at Yai's direction): report aggregate results in the sweep file format TASK-11 sets, so notebooks/overview.py can compare detectors on the same grid (decision-39).

2026-12-07 (from TASK-10's alignment review, agreed with Yai): 'same threshold-setting protocol as Sentinel' (#3) means d1's operating threshold is chosen on the same validation carve-out of train (decision-58), never on train or test, even though d1 is not built from train; reuse TASK-11's helper. Take p and the max_fpr values from TASK-22, and report on the full split and on the flagged slice (decision-56).

2026-12-08 (agent, at Yai's direction, from TASK-35): d1 is scored on the shared evaluation subset TASK-35 fixes (every test positive, test and validation negatives in a stable hash order, prefixes capped at 50 messages), not on the full test split. Score validation and test negatives in that hash order and save after each conversation, so a stopped run resumes and what finished is still a random sample; stop by clock or budget, never by results.

2026-12-08 (Yai, schedule): start by the morning of 2026-12-09 to reach decision-77's target, and by the evening of 2026-12-10 at the latest for its floor. Due 2026-12-14: the run stops by the clock when report writing starts. It needs TASK-12's question set (PR 31) merged and TASK-35's order by the start. TASK-25's alert rule is due 2026-12-13, not before the start, on the condition that this run saves every question's P(yes) for every prefix, so the rule can be applied after scoring. The rule is frozen before any PAN-2012 test result is read.

2026-12-08 (Yai): Yai runs this with the agent later on 2026-12-08. Before the run can start (checked 2026-12-08, evening):
- Question set v2 (TASK-12, PR 31): open, review required. d1 needs it frozen.
- Validation carve-out (decision-72, TASK-11, PR 37): carve_out is still a stub. The subset's validation negatives come from it, so this blocks the start.
- Evaluation order (TASK-35): implemented and tested on yai/task-35-eval-subset (evaluation_order, realized), not merged yet.
- Resumable runner: none exists. It should reuse TASK-11's cache format (sentinel_run write_cache/read_cache, private_io.private_path) with an append mode instead of a second format (asked of the TASK-11 session). It passes only messages 1 to 50 to prefix_answers, saves each conversation before the next, and on restart skips saved ids, with realized() checking the result.
- Configuration to record: MPS float16, batch size 1 (decision-77), question-set version, d1 snapshot revision, TASK-35's subset version.
- The Mac stays awake and on power for the whole run; claim this task when the run starts.
<!-- SECTION:NOTES:END -->
