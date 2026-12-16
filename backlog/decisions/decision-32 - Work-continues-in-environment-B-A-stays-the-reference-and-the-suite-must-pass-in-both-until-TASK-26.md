---
superseded_by: decision-181
updated_date: '2026-12-16T10:48:52Z'
id: decision-32
title: >-
  Work continues in environment B; A stays the reference, and the suite must
  pass in both until TASK-26
date: '2026-12-05T19:40:57Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Spike B gates 1a and 1b passed with A and B identical (decision-31), but the adoption is provisional: TASK-26 evaluates gates 2 and 3 by comparing A with B on PAN-2012, at an operating threshold TASK-11 chooses on A. So A cannot be retired yet, but keeping all new work in A would build on the stack we expect to drop.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Day-to-day work (TASK-9, TASK-10 and onward) is done in B (envs/spike-b). A (.venv-sentinel) remains the reference, and TASK-11's threshold is still chosen on A. Every change must pass the suite in both, checked with scripts/test_envs.py, which sets the require-switches so missing detectors fail rather than skip. Code that exists only to bridge the two versions lives in src/grooming_eval/compat.py, so TASK-27 can delete it in one place. Decided by Yai on 2026-12-05.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
New code must run under sentence-transformers 3 and 6; any version difference goes in compat.py with a test on fakes (tests/test_compat.py), never inline. CI still cannot run either environment, so passing in both is a local check the author runs before review. .venv-d1 is kept but not required by the runner, since B carries d1. TASK-27 (depends on TASK-26) removes A, the shims and the runner if TASK-26 passes; if it fails, work moves back to A and d1 separately.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Stay in A until TASK-26: no dual-version burden, but new work targets a stack we expect to drop. Retire A now: loses the reference that gates 2 and 3 need. Run both environments in CI: would close the local-only gap, but needs the encoder and d1 downloads in CI; not decided.
<!-- SECTION:ALTERNATIVES:END -->

