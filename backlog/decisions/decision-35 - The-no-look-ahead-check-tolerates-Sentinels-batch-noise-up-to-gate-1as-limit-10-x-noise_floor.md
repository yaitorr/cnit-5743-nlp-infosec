---
id: decision-35
title: >-
  The no-look-ahead check tolerates Sentinel's batch noise up to gate 1a's limit
  (10 x noise_floor)
date: '2026-12-05T20:32:39Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-9 checks every detector for look-ahead by scoring each prefix alone and comparing it with the full run. Sentinel encodes a conversation's messages in one batch, and a message's score moves with the batch it is encoded in: measured gaps were 5e-10 to 2.3e-7 on the synthetic topic conversations (environments A and B, 2026-12-05), below the batch-size noise floor TASK-7 measured (4.381e-7). Two identical full runs agree exactly.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The Sentinel detector tests call assert_no_lookahead with abs_tol = GATE_1A_MULTIPLE x noise_floor (4.38e-6), read from results/sentinel_noise_floor.json and scripts/spike_b_compare.py so the number has one source. The wrapper keeps encoding each conversation's distinct texts in one batch.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Encoding stays batched and fast. A flag decision within 4.38e-6 of the threshold is decided by numerical noise; TASK-11 should report how many decisions fall that close. A real look-ahead smaller than the tolerance would go unseen, which is far below any effect on a reported result.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Encode each message alone (batch size 1): exact independence and closer to scoring messages as they arrive, but far slower over a few million PAN-2012 messages (not measured).
<!-- SECTION:ALTERNATIVES:END -->

