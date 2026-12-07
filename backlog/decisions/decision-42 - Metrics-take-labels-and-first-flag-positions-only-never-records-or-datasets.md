---
updated_date: '2026-12-07T10:07:37Z'
id: decision-42
title: Metrics take labels and first-flag positions only, never records or datasets
date: '2026-12-07T09:58:17Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-10 AC3: the metrics take scores, labels and message positions, with no dataset dependency. The harness gives ScoredConversation records and first_flag(scores, threshold). Settled with Yai 2026-12-06.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
latency_f1, flag_rate_by_k and detection_curve take a label per conversation and its first-flag position (first_flag's return value, None if never). threshold_at_fpr takes the negatives' score sequences. Callers map ScoredConversation records to these lists; the glue for that is TASK-11's, the first run. The metrics module imports nothing from the harness or the dataset layer (decision-50).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Sentinel, d1 and the cascade are scored by the same functions, and tests need no fakes. Results hold counts and rates only, never ids or text. Callers must apply the threshold themselves, with first_flag.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Take ScoredConversation records and a threshold: one call for TASK-11, but the metrics would depend on the harness record type, which carries split and id.
<!-- SECTION:ALTERNATIVES:END -->

