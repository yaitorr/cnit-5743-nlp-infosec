---
id: TASK-36
title: Schedule d1's machine time up to the 2026-12-14 cut-off
status: To Do
assignee: []
created_date: '2026-12-08T15:09:27Z'
updated_date: '2026-12-09T18:52:12Z'
due_date: '2026-12-09'
labels:
  - d1
  - track-both
milestone: m-1
dependencies:
  - TASK-35
priority: high
ordinal: 30000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
d1 runs on one Apple-silicon machine (MPS float16, decision-20) and every d1 job competes for it. TASK-35 measured that TASK-13's run on the shared evaluation subset, capped at 50 messages, takes several days on its own, and nothing else has been costed: d1 on CONDA for TASK-15, the question-wording check on validation (TASK-12) and the alert-alone check (TASK-25). decision-59 left open whether TASK-15, TASK-24 and TASK-28 may report Sentinel alone if TASK-13 is late. Without a schedule, whichever job starts first takes the machine, and the report may lack a result it needs. Raised by TASK-35's alignment review on 2026-12-08.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Every planned d1 job (TASK-13 validation and test subset, TASK-15 on CONDA, and the checks from TASK-12 and TASK-25) is listed with its cost in machine-hours, computed from TASK-35's measured per-conversation cost or measured the same way
- [ ] #2 A run order and calendar up to 2026-12-14 ranks the jobs by what the report needs (decision-59) and states which job each later one waits for
- [ ] #3 What is dropped or reported with Sentinel alone if a job slips is decided by the team, David included, and recorded as a decision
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
2026-12-08 (agent, at Yai's direction, from TASK-35): options for fitting CONDA in. (1) A second d1 process on the same Mac shares one GPU, so it splits throughput rather than adding to it; a larger batch in one process is the better use, if the GPU is not yet saturated (TASK-35 is timing batch sizes 1, 4 and 16 with the 15 questions and will add the result here). (2) Scoring CONDA on CPU float32 alongside the MPS run adds capacity but mixes devices against decision-20: answers differ by up to 2.8e-3 in P(yes), and CONDA's false-positive rate is read at a threshold set on validation scored on MPS; it also competes for the CPU work the MPS process needs. (3) A second Apple-silicon machine on MPS float16 would add real capacity, but the team has only one machine (Yai, 2026-12-08). Yai's direction: d1 runs sequentially on the one machine, and if time is short CONDA takes a tighter cap (a smaller sample or fewer messages per conversation) before PAN-2012's subset or its 50-message cap is reduced. CONDA cannot start before TASK-15 obtains it and has a loader, nor before the question set and alert rule are frozen.

2026-12-08 (Yai): "tighter cap" for CONDA means fewer conversations with the same 50-message cap as PAN-2012, never fewer messages per conversation. A shorter message cap gives each conversation fewer chances to be flagged and lowers CONDA's false-positive rate by construction, so the CONDA versus PAN-2012 negatives comparison (the brief's bias question) would partly measure the cap. A smaller sample only widens CONDA's confidence interval.

2026-12-08 (agent, from TASK-35, measured): d1 on MPS float16 with the 15 questions of question-set version 2 (PR 31), synthetic states, median ms per prefix (all 15 questions in one request) at batch sizes 1 / 4 / 16: 647 / 666 / 770 at 162 input tokens, 1,904 / 1,830 / 2,094 at 428, 2,673 / 2,738 / 2,841 at 590, 5,059 / 5,489 / 5,743 at 1,068. Batching does not help: each request already runs 15 sequences and saturates the GPU, so a second process or a larger batch adds nothing. Fit per question: about 0.325 ms per input token. On PAN-2012 with the 50-message cap: about 68 s per flagged-slice negative, 2.5 s per other negative, 36 h for all test positives; TASK-35's target (all positives, 7,300 test and 7,300 validation negatives) is about 111 h, its floor (3,650 each) about 73 h.

2026-12-08 (Yai): CONDA gets 24 machine-hours on top of the PAN-2012 run, which stays at TASK-35's target (about 111 h); the extra day extends the d1 window beyond 2026-12-14 for CONDA only. Order: the PAN-2012 run first (its validation negatives set the threshold CONDA is read at), then CONDA in its own hash order with the 50-message cap until its 24 hours run out; if PAN-2012 slips, CONDA gets fewer conversations, never PAN-2012. Estimate before CONDA is loaded: roughly 30 to 70 s per conversation, so about 1,200 to 2,900 conversations, about plus or minus 1 pp on a 5% false-positive rate; to be measured from CONDA's lengths once TASK-15 has a loader.

2026-12-08 (Yai): the d1 window may run to 2026-12-15, but report writing starts 2026-12-14, so the PAN-2012 run must finish before 2026-12-14 and CONDA uses the extra day. With TASK-35's measured cost (decision-77): reaching the target (about 111 h) by the start of 2026-12-14 needs d1 running by about the morning of 2026-12-09; reaching the floor (about 73 h) needs it running by about the evening of 2026-12-10. The PAN-2012 run stops by the clock at the start of report writing whatever it has reached (a clock stop, allowed by decision-77), and no PAN-2012 test result is read before it stops. CONDA then runs until 2026-12-15. d1 cannot start before the question set (PR 31) is frozen, so that merge is on the critical path.

2026-12-08 (Yai): dates for the critical path. Backlog has no start-date field, so each task has a due date and a start-by line in its notes.
| Task | Start by | Due |
|---|---|---|
| TASK-12 question set (PR 31) | now | 2026-12-09 morning, merged |
| TASK-35 subset helper | now | 2026-12-09 morning |
| TASK-36 this schedule | now | 2026-12-09 |
| TASK-13 d1 on PAN-2012 | 2026-12-09 morning (target); 2026-12-10 evening at the latest (floor) | 2026-12-14, clock stop |
| TASK-25 alert rule (PR 33) | | 2026-12-13, frozen before any test result is read |
| TASK-11 Sentinel on PAN-2012 (PR 37) | | 2026-12-13 for full-split rows; comparison rows on 2026-12-14, after d1 stops |
| TASK-15 CONDA loader and d1 run | loader by 2026-12-13; run from 2026-12-14 | 2026-12-15 |
TASK-12, TASK-25 and TASK-11 get their dates in their own PRs, from their owners.

2026-12-09 (Claude Code, at Yai's direction, from TASK-35's second alignment review; left to this task's owner): the floor point in decision-77's merged order is where both negative groups reach 3,650. Positives advance at the same share, so a run stopped there has 1,868 of the 3,737 positives (results/pan2012_eval_subset_counts.json), and recall is known to within 2.3 points rather than 1.6. Yai keeps this reading. The 73-hour floor figure assumed every positive; with TASK-36's per-conversation rates the floor point takes about 51 hours and the target about 102 (estimates, question-set version 2, which version 3 has not re-timed).
<!-- SECTION:NOTES:END -->
