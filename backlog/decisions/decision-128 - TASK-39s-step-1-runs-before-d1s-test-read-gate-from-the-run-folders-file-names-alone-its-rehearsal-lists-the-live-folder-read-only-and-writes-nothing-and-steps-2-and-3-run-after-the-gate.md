---
id: decision-128
title: >-
  TASK-39's step 1 runs before d1's test-read gate from the run folder's file
  names alone, its rehearsal lists the live folder read-only and writes nothing,
  and steps 2 and 3 run after the gate
date: '2026-12-10T12:06:04Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-123 set when TASK-39 reads d1's run. Its item 3 let a rehearsal of step 1 write under results/private/, but write_sweep refuses private paths, and a rehearsal file could pass for the real step-1 file. The live run writes to results/private/d1_pan2012/ in another worktree until noon on 2026-12-14, and nothing may open or move it before then (decision-106). Yai, 2026-12-10: reading and referencing files locally is allowed as long as it is read only.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Step 1 (CHECK_SAMPLE) takes the realized ids from the run folder's record file names (d1_results.realized_order), opening no record, and runs before the gate.
2. The rehearsal (check-sample --provisional) may run on the live run folder before 2026-12-14, read only: it lists file names and reads one validation header (d1_results.recorded_provenance), opens no test file, moves and writes nothing there, writes no file anywhere, and prints only the verdict and counts.
3. Steps 2 (CHECK_CAP) and 3 (COMPARISON) run after the gate opens, with the left-out ids from the combined cache (decision-129), which exists only once the gate has opened (decision-127).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
No rehearsal file exists to be mistaken for the real step-1 file. The gate's own retry check reads test statuses, never answers (decision-127); TASK-39's step 1 reads none. The rehearsal points --d1-run at the live run's worktree; it reveals which conversations finished, which is no result.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
A private writer for the rehearsal's sweep (a file that could pass for the real one). Rehearsing on a synthetic run folder only (tests the code but not the real folder's layout).
<!-- SECTION:ALTERNATIVES:END -->

