---
id: TASK-36
title: Schedule d1's machine time up to the 2026-12-14 cut-off
status: Done
assignee: []
created_date: '2026-12-08T15:09:27Z'
updated_date: '2026-12-09T19:59:16Z'
due_date: '2026-12-09'
labels:
  - d1
  - track-both
milestone: m-1
dependencies:
  - TASK-35
documentation:
  - >-
    backlog/decisions/decision-105 -
    If-a-d1-run-slips-what-finished-is-reported-with-its-size-and-a-task-reports-Sentinel-alone-only-where-d1-has-nothing-usable.md
  - >-
    backlog/decisions/decision-106 -
    If-a-d1-run-slips-what-finished-is-reported-with-its-size-PAN-2012-may-run-until-its-target-but-no-later-than-noon-on-2026-12-14-and-CONDA-takes-the-rest-of-the-day.md
priority: high
ordinal: 30000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
d1 runs on one Apple-silicon machine (MPS float16, decision-20) and every d1 job competes for it. TASK-35 measured that TASK-13's run on the shared evaluation subset, capped at 50 messages, takes several days on its own, and nothing else has been costed: d1 on CONDA for TASK-15, the question-wording check on validation (TASK-12) and the alert-alone check (TASK-25). decision-59 left open whether TASK-15, TASK-24 and TASK-28 may report Sentinel alone if TASK-13 is late. Without a schedule, whichever job starts first takes the machine, and the report may lack a result it needs. Raised by TASK-35's alignment review on 2026-12-08.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Every planned d1 job (TASK-13 validation and test subset, TASK-15 on CONDA, and the checks from TASK-12 and TASK-25) is listed with its cost in machine-hours, computed from TASK-35's measured per-conversation cost or measured the same way
- [x] #2 A run order and calendar up to 2026-12-14 ranks the jobs by what the report needs (decision-59) and states which job each later one waits for
- [x] #3 What is dropped or reported with Sentinel alone if a job slips is decided by the team, David included, and recorded as a decision
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 If code changed: ruff check and pytest pass
- [x] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [x] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [x] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [x] #5 Decisions and reasoning written down, and the owner can explain them without help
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

2026-12-09 (Claude Code, at Yai's direction): cost of every planned d1 job (AC #1). Yai accepted estimating from TASK-35's timing without re-timing on MPS. d1 runs the latest question set; TASK-35 timed version 2, and version 3 is the latest on main. Both have 15 questions. Per-conversation rates are TASK-35's (68 s per flagged-slice negative, 2.5 s per other negative, 36 h for all test positives, 50-message cap), applied to results/pan2012_eval_subset_counts.json. Each extra question token per prefix costs 0.325 ms per prefix, about 0.06 h over the target's 216,430 prefixes.

| Job | Version 2 timing (h) | Latest set (h, estimate) | Waits for |
|---|---:|---:|---|
| TASK-13 test positives (3,737) | 36.0 | 36.6 to 37.1 | the question set that will run, the runner (TASK-13 AC #4) |
| TASK-13 test negatives (7,300; 1,841 in the slice) | 38.6 | 39.2 to 39.8 | same |
| TASK-13 validation negatives (7,300; 1,224 in the slice) | 27.3 | 27.8 to 28.3 | same |
| TASK-13 at the target | 101.9 | 103.5 to 105.2 | |
| TASK-13 at the floor point (3,650 per negative group, 1,868 positives) | 50.7 | 51.5 to 52.4 | |
| TASK-15, d1 on CONDA | 24 (fixed budget) | 24 | TASK-13 stops; CONDA loader, salt and Sentinel threshold choice (TASK-15 notes) |
| TASK-25 alert-alone check, one weight revision, three ablations | 0 | 0 | saved validation answers; before any test result is read |
| TASK-12 pair-wording check | 0, dropped for this run (TASK-13 notes, 2026-12-08) | about 7 if revived later (4 of 15 questions on validation negatives) | validation positives too, which the subset does not score |

The range in the latest-set column: the lower end is version 3 as d1 actually reads it (1,283 instruction tokens per prefix, against 1,200 for version 2). d1's prompt.py cuts a yes/no question's instructions to 95 tokens, which in version 3 drops the end of q01, q07 and q08. The upper end is version 3 with no text cut (1,370 tokens). Yai decided nothing may be cut; a separate task fits the question set to d1's prompt format (version 4), and the upper end is the working figure until its token count is known. Measured with d1's own encode and tokenizer on the question file only, no chat.

2026-12-09 (Claude Code, at Yai's direction): run order and calendar (AC #2), accepted by Yai. Times are EST. The PAN-2012 run stops by the clock at 00:00 on Monday 2026-12-14, the start of report writing. Costs use the upper estimate (about 105 h at the target, 52 h at the floor point) until version 4's token count is known.

TASK-13 had not started as of 2026-12-09 14:38, and the resumable runner and question-set version 4 do not exist yet, so decision-77's target is out of reach. Each hour of delay costs about 1% of the target (each group's done part is a random sample of its hash order, so cost grows in step with the share done). Where the run lands, by start time:

| d1 starts | Hours to the stop | Share of target | Negatives per group | Positives | 95% half-width at 5% FPR |
|---|---:|---:|---:|---:|---:|
| Thu 12-10 09:00 | 87 | 83% | about 6,040 | about 3,090 | 0.55 pp |
| Thu 12-10 21:00 | 75 | 71% | about 5,200 | about 2,660 | 0.59 pp |
| Fri 12-11 09:00 | 63 | 60% | about 4,370 | about 2,240 | 0.65 pp |
| Fri 12-11 12:00 (hard start date) | 60 | 57% | about 4,160 | about 2,130 | 0.66 pp |
| Fri 12-11 19:35 (floor) | 52 | 50% | 3,650 | 1,868 | 0.71 pp |

Run order, ranked by what the report needs (decision-59):

| # | Job | Machine slot | Waits for |
|---|---|---|---|
| 1 | TASK-13, d1 on PAN-2012 (validation and test negatives and test positives in decision-77's merged order) | As soon as possible, at the latest Fri 12-11 12:00, until 12-14 00:00 (clock stop) | question-set version 4 merged with David's approval; the resumable runner (TASK-13 AC #4) |
| 2 | TASK-25 alert-alone check, the one weight revision, the three ablations | none (saved answers); Mon 12-14 morning | job 1 stopped; done before any test result is read |
| 3 | TASK-15, d1 on CONDA | 12-14 00:00 to 12-15 00:00 (24 h, clock stop) | job 1 stopped; CONDA loader (due 12-13); CONDA salt decision; Sentinel threshold choice (TASK-15 notes) |
| - | TASK-12 pair-wording check | not scheduled | dropped for this run; version 4 does not revive it |

Yai's choices: (1) the cut-off is 00:00 EST at the start of 12-14; (2) the hard start date is Fri 12-11 12:00, about 7 hours before the floor's last start, kept as margin for crashes and restarts; (3) the runner takes a stop time, so the PAN-2012 run ends by itself at 00:00 and the CONDA run is queued right behind it. Choice 3 is asked of TASK-13's runner, not built here.

Not costed here: Sentinel on CONDA (TASK-15) uses the same Mac. It is not a d1 job, so it is outside AC #1, but it competes for the machine; suggested slot: the morning of 12-13, while d1 is running. Critical path: version 4 approved by David and the runner merged, both by Thursday 12-10 for the 83% row.

2026-12-09 (Claude Code, at Yai's direction): what happens if a d1 job slips (AC #3). This is a draft for the team, David included; nothing is settled until the team agrees, and the decision is created only then.

Yai's pick to take to the team: if TASK-13 stops below decision-77's floor, report what finished, labelled as below the floor, with Wilson intervals (option A). Every group is still a random sample at the same share. Example: starting Sat 12-12 12:00 gives about 2,500 negatives per group (5% FPR to about plus or minus 0.85 pp), about 1,280 positives and about 285 of the 834 positives with suspicious lines (TASK-28). Not picked: running PAN-2012 into CONDA's day until the floor (B), which delays test results and the TASK-25 check into report writing and costs the bias question its CONDA data; dropping d1 from the comparison at any point below the floor (C).

Yai expects d1 to start by the end of 2026-12-09. A start at 00:00 on 12-10 gives about 96 h: about 91% of the target, about 6,660 negatives per group (plus or minus 0.52 pp at 5% FPR) and about 3,410 positives. That needs question-set version 4, with David's approval, and the runner, both merged today.

Draft decision text:
Title: If a d1 run slips, what finished is reported with its size, and a task reports Sentinel alone only where d1 has nothing usable.
Context: d1 runs on one Mac. TASK-13 stops by the clock at 00:00 EST on 2026-12-14 and CONDA at 00:00 on 2026-12-15 (TASK-36). decision-77 requires a replan below the floor, and decision-59 left open whether TASK-15, TASK-24 and TASK-28 may report Sentinel alone.
Decision: (1) If TASK-13 stops below the floor with at least [24] machine-hours of d1, the realized subset is reported, labelled as below the floor, with Wilson intervals; with fewer, d1 is left out of the PAN-2012 comparison and appears as design and cost only. (2) The PAN-2012 run never runs past 2026-12-14 00:00 EST. (3) CONDA runs from when it is ready until 2026-12-15 00:00; with fewer than [500] conversations, TASK-15 reports Sentinel on CONDA and d1 on PAN-2012 negatives only, and names the gap. (4) TASK-15, TASK-24 and TASK-28 report Sentinel alone only for a dataset where d1 has nothing usable under (1) or (3); TASK-17 and TASK-18 are dropped first.
Consequences: the headline comparison survives a late start, with wider intervals; decision-77's stopping rule is amended for this run.
Alternatives: options B and C above.
The numbers in brackets are for the team to set: 24 h keeps a 5% FPR within about plus or minus 1 pp, and 500 conversations keep CONDA's within about plus or minus 2 pp.

2026-12-09 (Claude Code, at Yai's direction): ticked AC #1-#2 and DoD #1-#4 with evidence. AC #1: the costing table above, covering every planned d1 job, from TASK-35's measured rates, accepted by Yai. AC #2: the run order and calendar above, accepted by Yai, with what each job waits for. DoD #1: no code changed. DoD #2: no data or chat text; token counts come from the question file only, and the hygiene and link tests pass (63 passed, 3 skipped). DoD #3: the tables were read back in backlog task view --plain. DoD #4: the inputs (TASK-35's rates, results/pan2012_eval_subset_counts.json, 0.325 ms per token per question, d1's encode at the pinned snapshot) are cited above. Not ticked: AC #3 waits for the team's agreement, David included, and then the decision; DoD #5 is Yai's attestation. The task stays open until both are done.

2026-12-09 (Claude Code, at Yai's direction): AC #3 settled as decision-105. Yai approved the draft decision in chat with the thresholds as drafted (24 machine-hours, 500 CONDA conversations); per Yai, David deferred to Yai on this. DoD #5 ticked at Yai's word when Yai asked to approve and close the task. No alignment review was run on this schedule before closing.

2026-12-09 (Claude Code, at Yai's direction): decision-106 supersedes decision-105. All 15 questions are kept: Yai turned down skipping q13, which would have made each conversation about 7% cheaper. Change to the calendar: the PAN-2012 run stops when it reaches decision-77's target or at 12:00 EST on 2026-12-14, whichever comes first, and CONDA runs from then until 2026-12-15 00:00 (12 to 24 hours, about 600 to 1,450 conversations at the least). Starting on the night of 2026-12-09, PAN-2012 can reach its target at about 09:00 on 2026-12-14. Job 2 (the TASK-25 check) and the PAN-2012 test results move to after that stop. TASK-13's runner needs both stop conditions, with the CONDA run queued behind it. TASK-13's and TASK-15's own notes still say 00:00; their owners update them.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Scheduled d1's one machine up to the report cut-off. AC #1: every planned d1 job costed from TASK-35's measured rates, without re-timing on MPS (Yai's choice). TASK-13 needs about 103.5 to 105 machine-hours at decision-77's target and about 52 at the floor; CONDA keeps a fixed 24; the TASK-25 checks and ablations need no d1 calls; the TASK-12 wording check stays dropped. TASK-35 timed question-set version 2, and the range covers version 3 as d1 reads it and with nothing cut. AC #2: run order and calendar. TASK-13 runs until 00:00 EST on 2026-12-14 (hard start date 2026-12-11 12:00); the TASK-25 check runs on saved answers before any test result is read; CONDA runs from 12-14 to 12-15, and the runner takes a stop time so the two runs hand over at midnight. The target is out of reach: a start on the night of 2026-12-09 reaches about 91%. AC #3: decision-105 says what is reported if a run slips. Found on the way: d1's prompt cuts a yes/no question's instructions at 95 tokens, which in version 3 cut q01, q07 and q08; a separate task fits the question set to d1's criteria field (version 4), and TASK-13 waits on it. Follow-ups: update the costs once version 4's token count is known; Sentinel on CONDA is not costed but shares the Mac. Claude Code drafted the costing, the calendar and the options at Yai's direction; Yai made every choice.
<!-- SECTION:FINAL_SUMMARY:END -->
