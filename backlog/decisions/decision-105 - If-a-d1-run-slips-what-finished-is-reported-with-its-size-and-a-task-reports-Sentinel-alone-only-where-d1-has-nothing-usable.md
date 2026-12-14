---
superseded_by: decision-106
updated_date: '2026-12-09T19:59:15Z'
id: decision-105
title: >-
  If a d1 run slips, what finished is reported with its size, and a task reports
  Sentinel alone only where d1 has nothing usable
date: '2026-12-09T19:53:36Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
d1 runs on one Apple-silicon machine (decision-20), so its jobs run one after another. TASK-36 scheduled them: TASK-13 on PAN-2012 stops by the clock at 00:00 EST on 2026-12-14, when report writing starts, and d1 on CONDA (TASK-15) runs from then until 00:00 on 2026-12-15. As of 2026-12-09 TASK-13 had not started, so decision-77's target (about 105 machine-hours) is out of reach; its floor point (about 52 hours) needs d1 running by 2026-12-11 19:35 EST, and TASK-36 set 2026-12-11 12:00 as the hard start date. decision-77 says a run below the floor in either negative group is replanned by TASK-36 before anything is reported, and decision-59 left open whether TASK-15, TASK-24 and TASK-28 may report Sentinel alone if TASK-13 is late. Chosen before any d1 run, from aggregate costs only.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. If TASK-13 stops below decision-77's floor with at least 24 machine-hours of d1, the realized subset is reported, labelled as below the floor, with Wilson intervals. Each group is still the start of its own hash order at about the same share, so it is a random sample of that group. With fewer than 24 hours, d1 is left out of the PAN-2012 comparison and appears as design and cost only.
2. The PAN-2012 run never runs past 2026-12-14 00:00 EST.
3. d1 on CONDA runs from when it is ready until 2026-12-15 00:00 EST. With fewer than 500 CONDA conversations scored, TASK-15 reports Sentinel on CONDA and d1 on PAN-2012 negatives only, and names the gap.
4. TASK-15, TASK-24 and TASK-28 report Sentinel alone only for a dataset where d1 has nothing usable under 1 or 3. If the week runs short, TASK-17 and TASK-18 (Medium, decision-59) are dropped first.

Agreed by Yai on 2026-12-09. David, who must agree under TASK-36 AC #3, deferred to Yai.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- The headline comparison survives a late start, with wider intervals: 24 hours of d1 gives about 1,670 negatives per group, a 5% false-positive rate known to about plus or minus 1 pp, and about 850 positives. At the floor it is plus or minus 0.71 pp.
- This is the replan decision-77 asks for below the floor, for this run; the rest of decision-77 stands.
- 500 CONDA conversations keep its 5% false-positive rate within about plus or minus 1.9 pp.
- TASK-28 thins out fastest below the floor: about 834 test positives have suspicious lines, and a run at a share s has about s times as many.
- No brief edit: the brief's questions and what counts as an alert are unchanged; this only says what is reported if d1 data is short.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- Run PAN-2012 into CONDA's day until the floor: keeps PAN-2012 intervals, but test results and the TASK-25 check move into report writing, and the bias question loses its CONDA data.
- Drop d1 from the PAN-2012 comparison at any point below the floor: simple, but discards a usable random sample.
- Shorten the 50-message cap or the CONDA cap to fit: changes what is measured (decision-77, and Yai's 2026-12-08 rule for CONDA).
<!-- SECTION:ALTERNATIVES:END -->

