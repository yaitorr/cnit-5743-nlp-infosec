---
id: decision-110
title: >-
  A conversation whose d1 state exceeds d1's context is recorded as unreadable
  and left out of both detectors' comparison rows
date: '2026-12-09T20:30:00Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
D1Detector refuses a state longer than its limit (15,360 tokens, decision-36) rather than let d1 drop the newest messages, and realized() refuses a gap in TASK-35's order. TASK-13's tokenizer-only check (scripts/check_d1_state_lengths.py, results/d1_state_lengths.json) found 6 of the 18,337 conversations in the order over the limit, whole prefixes capped at 50 messages (decision-108): 3 test negatives, 3 validation negatives, no positives. Five hold one or more giant single messages (three of them larger than the whole context on their own); one holds 32 messages of about 500 tokens. The first is about 9% into the order. A window cannot fit a single message over the limit.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. The runner checks each conversation's longest state with D1Detector.state_tokens before any model call. If it is over the limit, it saves a record marked unreadable (no answers), which counts as done, so the order has no gap and realized() still holds.
2. Unreadable conversations are left out of both detectors' comparison rows (decision-78), including the validation negatives that set the thresholds, and their count by group is reported with the results. Sentinel's full-split rows (decision-72, decision-75) keep them.
3. No change to how a state is rendered.
Chosen by Yai on 2026-12-09, from aggregate counts, before any d1 result.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- 6 of about 14,600 negatives leave the comparison: a false-positive rate moves by at most about 0.04 points.
- Both detectors face the same conversations in a comparison row; the subset and the full-split Sentinel rows differ by these 6 too, which TASK-39's full-versus-subset check must account for.
- The check is deterministic, so a resumed run makes the same call.
- The record format has an unreadable kind alongside scored records.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- Score each conversation up to its last prefix that fits, with Sentinel given the same per-conversation cap: keeps them, but adds a second kind of cap.
- Truncate any message over M tokens and drop the oldest messages until the state fits: scores all six, but changes d1's input with an ad hoc rule chosen without evidence.
- Raise the limit: d1's context is 16,384 positions, so it cannot be raised past them.
<!-- SECTION:ALTERNATIVES:END -->

