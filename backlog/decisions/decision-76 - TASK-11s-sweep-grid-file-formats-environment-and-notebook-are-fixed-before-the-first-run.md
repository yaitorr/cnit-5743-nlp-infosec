---
updated_date: '2026-12-09T17:42:25Z'
id: decision-76
title: >-
  TASK-11's sweep grid, file formats, environment and notebook are fixed before
  the first run
date: '2026-12-08T15:18:52Z'
status: accepted; notebook clause replaced by decision-104
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-11 AC #5 requires the sweep grid recorded before the first run, with values fixed in advance (decision-39). Confirmed by Yai at checkpoint 1, 2026-12-08, after the contract layer and its architectural review.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Grid: score {clipped (headline), unclipped} x aggregator {skewness, top_k_mean k=3} x max_fpr {0.01 (comparison only), 0.025, 0.05 (preferred), 0.10} x latency anchor m {15 (decision-53), 90 (Vogt, decision-41)} x slice {full, flagged} = 64 rows. Sentinel top_k = 5. detection_curve max_messages = 150 (PAN-2012's nominal segment cap; the 13 longer test chats are all negatives, noted on the page). near_tolerance = 10 x noise_floor (decision-35), exact for top_k_mean and approximate for skewness. Reported operating points: clipped skewness at 5%, with 1% alongside (decision-54). Formats: the committed sweep is one JSON file (SweepFile: schema, grid, meta, rows, curves) read and written only through grooming_eval.evaluation, documented in docs/sweep-format.md; the private cache is gzipped JSON lines with a provenance header, under results/private/. Environment: A (the reference), CPU float32; tests pass in A and B (decision-32). Notebook: static, no marimo UI controls.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Every detector is measured on the same rows (TASK-13, TASK-18 reuse grid and format). Unclipped top_k_mean differs from clipped only for log ratios in (0, 0.1), since Sentinel's top_k_mean averages positive scores only; it stays for a uniform grid and isolates the 0.1 cut-off. A value off the grid needs the sweep re-run from the cache, not a new scoring pass. TASK-26's gates compare against thresholds chosen in A.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Curves to 1,024 messages: no late flag falls off, but most of the range is empty. Drop unclipped top_k_mean (48 rows): uneven grid. Marimo UI or Altair bindings: work only locally, or unverified on the static page (decision-39).
<!-- SECTION:ALTERNATIVES:END -->

