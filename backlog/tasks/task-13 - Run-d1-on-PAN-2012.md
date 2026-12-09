---
id: TASK-13
title: Run d1 on PAN-2012
status: To Do
assignee: []
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-09T03:49:01Z'
labels:
  - d1
  - experiment
  - track-tech
milestone: m-1
dependencies:
  - TASK-9
  - TASK-10
  - TASK-12
  - TASK-25
  - TASK-22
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

2026-12-07, from TASK-12 (David's choice, written by Claude Code): save grooming_eval.questions.load().version with each run's results, so every result traces to the exact question wording and tags. Each version is pinned to a content hash (decision-64); version 2 is current.

2026-12-08, from the PR 31 review (Yai and David): before the question wording freezes, compare two wordings on the validation carve-out. Version 2 (current) against sharper 'no' criteria for the overlapping pairs: q03 adds to 'no' "or a request that the other go somewhere private or be alone, rather than a question about when they are"; q11 adds "or only asking when the other is alone or supervised, without asking them to be alone"; q05 adds "or calling the relationship special only because it is kept secret". Measure whether the share of prefixes where both questions in a pair answer yes goes down without lowering recall. Version 2 stays unless the comparison shows a benefit; adopting the new wording means version 3 and a new hash (decision-64).

2026-12-08, from TASK-12 (decision-82): the question set is now version 3 and frozen for the run. The pair-wording comparison (sharper no-criteria for q03/q11 and q05/q10) is built on version 3 and must finish before scoring starts, or be dropped. q04, q07, q13 and q15 need conversation history, so a short window weakens them; say so if a window is chosen.

2026-12-08 (Claude Code, at Yai's direction): the pair-wording comparison above (sharper no-criteria for q03/q11 and q05/q10) is dropped for this run. It needs two d1 runs on the validation carve-out, and scoring starts on 2026-12-09 with version 3 frozen (decision-82). If it is revisited after the run, adopting the wording would mean version 4, not version 3 as the earlier note says.

2026-12-09, from TASK-30 (Yai's call, written by Claude Code): report, as an aggregate, the share of positive and of negative conversations where q01 (age evidence) answers yes, from the answers the run already saves. In PAN-2012's positives the 'child' is an adult decoy, so a stated age may mark a sting log rather than a minor; this share explains the no-booster ablation's result. No separate count over chat text.
<!-- SECTION:NOTES:END -->
