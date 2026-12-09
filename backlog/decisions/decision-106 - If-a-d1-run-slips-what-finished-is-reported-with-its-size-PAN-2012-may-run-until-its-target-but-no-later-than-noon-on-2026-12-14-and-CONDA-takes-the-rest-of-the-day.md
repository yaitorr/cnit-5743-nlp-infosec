---
id: decision-106
title: >-
  If a d1 run slips, what finished is reported with its size; PAN-2012 may run
  until its target but no later than noon on 2026-12-14, and CONDA takes the
  rest of the day
date: '2026-12-09T19:59:07Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Supersedes decision-105, which kept 2026-12-15 for CONDA alone. d1 runs on one Apple-silicon machine (decision-20), so its jobs run one after another. TASK-36 scheduled them: TASK-13 on PAN-2012 first, then d1 on CONDA (TASK-15) until 00:00 EST on 2026-12-15, the end of the d1 window. Report writing starts on 2026-12-14. As of 2026-12-09 TASK-13 had not started. A start that night gives about 96 machine-hours by 00:00 on 2026-12-14, about 91% of decision-77's target (about 105 hours); the last 9% needs about 9 more hours. Yai's rule (TASK-36, 2026-12-08): if time is short, CONDA gets fewer conversations, never PAN-2012. decision-77 says a run below the floor is replanned by TASK-36 before anything is reported, and decision-59 left open whether TASK-15, TASK-24 and TASK-28 may report Sentinel alone if TASK-13 is late. Chosen before any d1 run, from aggregate costs only.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. The PAN-2012 run (TASK-13) stops when it reaches decision-77's target or at 12:00 EST on 2026-12-14, whichever comes first. Both are clock or budget stops, never stops on scores, and no PAN-2012 test result is read before it stops.
2. If TASK-13 stops below decision-77's floor with at least 24 machine-hours of d1, the realized subset is reported, labelled as below the floor, with Wilson intervals. Each group is still the start of its own hash order at about the same share, so it is a random sample of that group. With fewer than 24 hours, d1 is left out of the PAN-2012 comparison and appears as design and cost only.
3. d1 on CONDA runs from when the PAN-2012 run stops and CONDA is ready until 2026-12-15 00:00 EST. With fewer than 500 CONDA conversations scored, TASK-15 reports Sentinel on CONDA and d1 on PAN-2012 negatives only, and names the gap.
4. TASK-15, TASK-24 and TASK-28 report Sentinel alone only for a dataset where d1 has nothing usable under 2 or 3. If the week runs short, TASK-17 and TASK-18 (Medium, decision-59) are dropped first.

Agreed by Yai on 2026-12-09. David, who must agree under TASK-36 AC #3, deferred to Yai.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- A start on the night of 2026-12-09 can reach decision-77's target (about 7,300 negatives per group, a 5% false-positive rate known to about plus or minus 0.5 pp) instead of about 91% of it.
- CONDA gets 12 to 24 hours instead of 24: at the estimated 30 to 70 s per conversation, about 600 to 1,450 conversations at the least (a 5% false-positive rate to about plus or minus 1.1 to 1.7 pp), still above rule 3's 500.
- PAN-2012 test results and the TASK-25 alert-alone check on validation can move to the afternoon of 2026-12-14, the first day of report writing.
- TASK-13's runner needs two stop conditions (the end of the order, a clock time), and the CONDA run is queued behind it.
- 24 hours of d1 gives about 1,670 negatives per group, plus or minus 1 pp at 5%, and about 850 positives; at the floor it is plus or minus 0.71 pp. TASK-28 thins out fastest below the floor: about 834 test positives have suspicious lines, and a run at a share s has about s times as many.
- This is the replan decision-77 asks for below the floor, for this run; the rest of decision-77 stands.
- No brief edit: the brief's questions and what counts as an alert are unchanged.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- Stop PAN-2012 at 00:00 on 2026-12-14 and give CONDA the whole day (decision-105): CONDA keeps 24 hours, PAN-2012 ends at about 91% of its target.
- Let PAN-2012 stretch only if it is below the floor at 00:00: keeps CONDA whole in the expected case, but leaves the last 9% of the target unscored.
- Run PAN-2012 into 2026-12-15 without a limit: risks leaving CONDA below 500 conversations and the bias question without its CONDA data.
- Drop d1 from the PAN-2012 comparison at any point below the floor: simple, but discards a usable random sample.
<!-- SECTION:ALTERNATIVES:END -->

