---
superseded_by: decision-128
updated_date: '2026-12-10T12:06:11Z'
id: decision-123
title: >-
  TASK-39's step 1 runs before d1's test-read gate from the run folder's file
  names alone, and steps 2 and 3 run after it through d1_results
date: '2026-12-10T11:42:33Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-39 AC #3 needs step 1 of the Sentinel full-versus-subset check reported before any d1 test result is read, and decision-118's gate needs that report before it opens. Before the gate, decision-118 allows only validation files to be opened. Steps 2 and 3 leave out the conversations d1 could not read or failed on (decision-116), which needs each test record's status; step 1 keeps them, so it needs only which conversations d1 finished.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Step 1 (CHECK_SAMPLE) takes the realized ids from the run folder's record file names (one file per conversation, decision-109), opening no test file, and runs before the gate.
2. Steps 2 (CHECK_CAP) and 3 (COMPARISON) run after the gate opens, reading unreadable and failed ids through d1_results, so the left-out list is the one private list both detectors use (decision-122) and comes from a run that has stopped as decision-106 means it.
3. A rehearsal of step 1 alone may run on the run so far, before 2026-12-14, writing only under results/private/; its files are never committed or reported.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->


No test status is read before the gate, so decision-118 stands unamended. The step-1 report a team member attests in the gate file is the committed CHECK_SAMPLE file and its check summary. A failed conversation that a retry later scores cannot make the two detectors leave out different conversations, because steps 2 and 3 read statuses only from a stopped run. The rehearsal catches bugs before the day; its numbers describe a sample that is still growing.

Note (2026-12-10): the gate itself reads test statuses, never answers. decision-127, on TASK-13 Track B's branch, has the gate check through d1_run.retry_pending, before the clock stop, that no failed record is still due its retry; that opens every record file for its status and attempts. So "no test status is read before the gate" holds for TASK-39's step 1, which reads file names only, but not for the gate's own check. After the gate, steps 2 and 3 read statuses from the combined cache with d1_run.read_combined, which needs no live gate (decision-127).
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
A status-only reader before the gate (would amend decision-118, and reads test files while the run may still retry them). Reading d1_run.read_run and dropping the answers (passes test answers through a module outside the gate; d1_results forbids it). Having the d1 run write a status manifest (changes a run already in progress). No rehearsal.
<!-- SECTION:ALTERNATIVES:END -->

