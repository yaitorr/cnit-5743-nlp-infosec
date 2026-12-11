---
id: TASK-38
title: >-
  Break down Sentinel's catches and misses by verbatim overlap with its index,
  length and author count
status: To Do
assignee: []
created_date: '2026-12-09T18:29:36Z'
updated_date: '2026-12-11T23:46:38Z'
labels:
  - sentinel
  - experiment
  - track-tech
  - pickup-ready
milestone: m-1
dependencies:
  - TASK-11
priority: medium
ordinal: 34000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The brief asks whether Sentinel misses tactics that look like nothing in its index, and Milestone 2 asks where index matching does well and where it falls short. No task answers either. TASK-11's results make the question pressing. 42,880 index texts also appear word for word in PAN-2012's test split (the sweep's leakage counts; PAN-2012 conversations share many stock lines). So part of Sentinel's recall may come from repeated lines rather than recognised tactics. If most catches contain a line the index already holds, the index has seen these conversations rather than learned the tactics, and the report has to say so.

TASK-11 also found that thresholds do not carry over from validation to test evenly. Unclipped skewness reaches about twice its validation false-positive rate on test, and the flagged slice reaches less than validation. This task can explain that from the same aggregates.

Inputs: TASK-11's private message-score cache (results/private/) and the committed sweep's thresholds. The index texts can be rebuilt from the data with grooming_eval.sentinel_run.index_inputs, without encoding, so nothing needs rescoring. Agreed with Yai on 2026-12-09: Medium priority, below TASK-13 and TASK-29, about half a day of work.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 At the reported operating points (clipped skewness at the 5% and 1% targets), test conversations on the full split and the flagged slice are counted as flagged or not by: whether any message also appears verbatim in the index, length band, and one author or several; every cell carries its n
- [ ] #2 The share of caught grooming conversations with no message verbatim in the index is reported, with recall recomputed on those conversations alone, and the result says whether Sentinel's recall holds without verbatim overlap
- [ ] #3 The gap between validation and test false-positive rates is shown per configuration and slice, and at least one explanation (for example length or shared authors) is checked against aggregate counts
- [ ] #4 Committed output is aggregates only (no ids, text or dataset order); anything per conversation stays in results/private/; no rescoring is needed
- [ ] #5 notebooks/overview.py shows the breakdown under Sentinel's results, read from the committed file
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->
