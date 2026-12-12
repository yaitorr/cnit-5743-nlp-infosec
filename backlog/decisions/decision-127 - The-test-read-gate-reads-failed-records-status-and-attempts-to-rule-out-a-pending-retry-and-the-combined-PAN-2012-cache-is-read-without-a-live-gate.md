---
id: decision-127
title: >-
  The test-read gate reads failed records' status and attempts to rule out a
  pending retry, and the combined PAN-2012 cache is read without a live gate
date: '2026-12-10T12:02:57Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Decision-118 left two questions after the architectural review of TASK-13 Track B's contract. A run can stop with every id saved and its lock free while a failed record is still due its one retry, and a resume could then change it after test records were read; spotting that means reading the status and attempts of every record, test ones included. And TASK-17, TASK-18 and TASK-28 read the combined cache, which combine_pan2012 writes only once the gate has opened. Decision-126 (2026-12-10) moved each failed conversation's retry to the start of the next 2-hour session as well as the end of the order; a failed record with 3 attempts is still due it, so this check is unchanged. Chosen by Yai on 2026-12-10, before any d1 result.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Before the run's clock stop, the gate counts the run as stopped only when its lock is free, every id in the order is saved and no failed record is still due its retry (d1_run.retry_pending). retry_pending opens every record file and reads only status and attempts, which decisions 111 and 126 make depend on failures alone, never on a score; it keeps no answer.
2. The combined PAN-2012 cache is read with d1_run.read_combined, with no live gate: it exists only after the gate opened, and its readers need not hold the run folder.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
TASK-39's decision-123 notes that the gate itself reads test records' status and attempts, never their answers. After the clock stop the gate needs no status read. Between two of decision-126's sessions the lock is briefly free, but the run is not all saved, so the gate stays shut. A copy of the cache made some other way would not be gated; a test checks that only d1_results combines the PAN-2012 run.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Trust only the clock stop and the end of the order: a run that stops with a retry still due would open the gate on records a resume can still change. Require a live gate to read the cache: every later task would need the run folder and its lock.
<!-- SECTION:ALTERNATIVES:END -->

