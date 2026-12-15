---
id: TASK-42
title: Show the Sentinel versus d1 comparison and its check on the results page
status: To Do
assignee: []
created_date: '2026-12-10T11:54:16Z'
updated_date: '2026-12-15T10:39:56Z'
labels:
  - track-tech
  - notebook
dependencies:
  - TASK-39
  - TASK-13
priority: high
ordinal: 37000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The brief's headline compares Sentinel and d1 on the shared evaluation subset, and the results page is the project's public output, but nothing puts the comparison there. On purpose, report.py's helpers refuse subset rows: their uncorrected precision and review counts would be wrong for a sample that over-represents grooming (decision-115), and decision-115 leaves the corrected display to a later task. TASK-39 writes Sentinel's COMPARISON rows and the full-versus-subset check, and TASK-13 writes d1's COMPARISON rows in the same format. Raised by TASK-39's alignment review on 2026-12-10; Yai asked for it as its own task.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 The results page shows Sentinel and d1 side by side on the subset at the reported operating points, read only from committed files in results/
- [ ] #2 Precision and review counts on subset rows are the population estimates (evaluation.population_estimate, decision-115), labelled as adjusted to the whole test set; no uncorrected subset figure is shown as if it described the test set
- [ ] #3 The page states the sample (realized counts per group, left-out counts, and the below-floor label of decision-106 when it applies) and refuses to pair two files whose samplings differ
- [ ] #4 The full-versus-subset check is shown beside the comparison, so a reader sees how far Sentinel's comparison rows sit from its whole-test-set rows and why
- [ ] #5 Rendered output inspected at desktop width and at 375 px, and the export builds without datasets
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
2026-12-15 (Claude Code, at Yai's direction, from TASK-39's pull-request review): when the page shows the full-versus-subset check, it should say that step 1's correction (decision-151) was adopted after the first run failed one cell at 95 percent per cell, and label the check's intervals (Bonferroni width, about 99.4 percent each at z = 2.734) apart from the comparison rows' 95 percent Wilson intervals (TASK-37). The committed check document records alpha, family and z for this.
<!-- SECTION:NOTES:END -->
