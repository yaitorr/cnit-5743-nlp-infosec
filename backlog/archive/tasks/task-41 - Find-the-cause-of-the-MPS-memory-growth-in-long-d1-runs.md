---
id: TASK-41
title: Find the cause of the MPS memory growth in long d1 runs
status: To Do
assignee: []
created_date: '2026-12-10T11:44:31Z'
updated_date: '2026-12-16T10:27:15Z'
labels:
  - d1
  - track-tech
milestone: m-1
dependencies:
  - TASK-13
documentation:
  - >-
    backlog/decisions/decision-180 -
    TASK-41-TASK-44-and-TASK-47-close-unrun-at-the-end-of-the-tech-track-the-report-names-near-verbatim-overlap-and-the-consensual-adult-case-as-limitations.md
priority: low
ordinal: 37000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
During TASK-13's PAN-2012 run on 2026-12-10, one long-lived process scoring d1-omni-600M on MPS float16 grew to 44 GB (42 GB of GPU memory) on a 32 GB machine within about 8 hours. From about 3.7 hours in, conversations failed with a torch RuntimeError and the rate halved. decision-126 worked around it during the run: torch.mps.empty_cache after every attempt, and a fresh process every 2 hours. This task finds the cause after the run, so later d1 runs (CONDA in TASK-15, any rerun) can drop or tune the workaround. Leading hypothesis: MPS's caching allocator keeps freed blocks of every size, and each prefix has a different length. Use neutral synthetic text (decision-19), never chat data. Must not run while a d1 run is using the GPU.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 The growth is reproduced on synthetic text in a fresh process, with memory measured (process footprint and torch.mps.driver_allocated_memory) against the number of states scored
- [ ] #2 The cause is identified, or at least the hypothesis is confirmed or ruled out, with the measurements recorded in the task notes
- [ ] #3 Whether empty_cache alone holds memory flat over a run of several thousand states is measured, and decision-126's 2-hour restart is kept, changed or dropped for later runs by a new decision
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
2026-12-16 (Claude Code, at Yai's direction): closed unrun at the end of the tech track and archived, decision-180. Its reasoning for this task is item 3 there.
<!-- SECTION:NOTES:END -->
