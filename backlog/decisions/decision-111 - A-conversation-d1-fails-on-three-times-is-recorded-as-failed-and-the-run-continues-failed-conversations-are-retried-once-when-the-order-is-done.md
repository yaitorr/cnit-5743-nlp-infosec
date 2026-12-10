---
superseded_by: decision-126
updated_date: '2026-12-10T11:44:31Z'
id: decision-111
title: >-
  A conversation d1 fails on three times is recorded as failed and the run
  continues; failed conversations are retried once when the order is done
date: '2026-12-09T20:39:05Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
realized() refuses a gap in TASK-35's order, so a failure that repeats on every attempt (a NaN from MPS float16, which strict JSON refuses to save, or a model error on one conversation) would block every resume, and an unattended supervisor would retry all night. decision-110 covers only states over d1's limit. The run starts on the night of 2026-12-09 and runs unattended (decision-106).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Each conversation gets up to 3 attempts. After the third failure the runner saves a record marked failed (no answers), which counts as done, so the order has no gap, and moves on. A P(yes) that is not finite or outside [0, 1], a question missing or not asked, or a result count that differs from the prefix count, counts as a failure.
2. When the order is done, and while the clock allows (decision-106's stop), the runner retries every failed conversation once more; a success replaces the failed record. The retry is decided by the failure alone, never by a score.
3. If 5 conversations in a row fail, the runner stops, with no retry pass: that points to the machine, not the data. Only conversations that reach the model count in that streak: a scored one resets it; an unreadable one (decision-110) neither adds to it nor resets it.
4. A run reports its stop as the clock whenever the clock cut off planned work, the retry pass included, and as the end of the order only when the order and the retry pass both finished.
5. Conversations still failed after the retry are treated as decision-110 treats unreadable ones: left out of both detectors' comparison rows, with their count by group reported.
Chosen by Yai on 2026-12-09, before any d1 result; items 3 and 4 completed the same day, before the decision was committed, after the quality review of the runner's tests.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- One bad conversation cannot stall the run; a broken machine still stops it.
- The order's contiguity holds: a failed record is done for realized().
- A retried conversation is scored later than its place in the order, which changes nothing in its result.
- The failure count is a reported number, like the unreadable count.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- Stop and wait for a human after 3 failures: safer on data, but a failure in the night could cost hours of machine time.
- No retry: simpler, but a transient MPS failure would drop a conversation for good.
<!-- SECTION:ALTERNATIVES:END -->

