---
id: decision-118
title: >-
  PAN-2012 test records are read only through a gate that requires the stopped
  run, the frozen rule's fingerprint and TASK-39's reported sample check, and
  the run's files are combined only after it opens
date: '2026-12-10T03:46:46Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Decision-106 forbids reading any PAN-2012 test result before the run stops; TASK-13 AC #2 requires the rule frozen first; TASK-39 AC #3 requires its step-1 sample check before any d1 test result is read. The per-conversation files mix validation and test records. Chosen by Yai on 2026-12-09 (Track B plan, choices 3 and 7), with the stop condition corrected the same day: a crash frees the runner's lock too.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. One function reads test records. It refuses unless: the runner's lock on its output folder is free and either the clock is past decision-106's stop or every id in the order is saved; MAIN's fingerprint equals the one in a committed gate file; and that file records that TASK-39's step-1 check was reported and any gap beyond its intervals investigated, which Yai attests.
2. Before the gate, only validation files are opened, chosen by the order's validation ids.
3. combine_run (decision-109, item 1) writes the run's files into one private cache, and runs only after the gate opens, because it opens every test file. TASK-17, TASK-18 and TASK-28 read that cache.
PAN-2012 only; CONDA decides its own gate under TASK-15.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
An accidental read of test records before the freeze fails in code, not only by discipline. The gate briefly takes the runner's lock, so a runner restarted at that instant refuses to start. The gate file is a small committed record of who opened the test set, when, and under which rule.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
A checklist followed by hand: nothing stops an early read. The lock alone as the stop: a crashed run looks stopped. Reading per-conversation files directly in every consumer: each would need its own gate.
<!-- SECTION:ALTERNATIVES:END -->

