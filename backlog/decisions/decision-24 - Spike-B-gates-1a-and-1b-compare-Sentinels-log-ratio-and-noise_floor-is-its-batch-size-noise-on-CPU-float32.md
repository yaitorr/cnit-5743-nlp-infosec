---
id: decision-24
title: >-
  Spike B gates 1a and 1b compare Sentinel's log ratio, and noise_floor is its
  batch-size noise on CPU float32
date: '2026-12-05T11:48:54Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Decision 22 had gates 1a and 1b compare scores with only Sentinel's 0.1 cut-off switched off. Review of TASK-7 found that this still leaves 94 of 200 texts at exactly 0.0, because Sentinel also zeroes every score whose log ratio is at most zero (score_formulae.calculate_contrastive_score); 125 of 200 return 0.0 in all. Their noise is invisible to gate 1a and they tie in gate 1b's rank correlation. Sentinel's scorer takes a similarity_formula, so the log ratio before the clip (contrastive_components, third value) can be read out with the same top-k search. Measured on the 200 texts (seed 0, batch 1 vs 32): CPU float32 4.381e-7, MPS float32 2.405e-7, MPS float16 1.684e-4; all 200 log ratios distinct, 94 negative; seeds 0 to 5 on CPU float32 gave 3.7e-7 to 4.9e-7.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The project owner decided on 2026-12-05, before any A-vs-B comparison, that gates 1a and 1b use the log ratio (similarity_formula returning the third value of contrastive_components, with min_score_to_consider=-inf), compared on CPU float32. noise_floor is the maximum absolute log-ratio difference at batch sizes 1 vs 32 on CPU float32: 4.381e-7, so gate 1a is at most 4.38e-6. The returned scores are reported alongside as a diagnostic. This replaces decision 22, and replaces the part of decision 23 that put the comparison on unclamped scores and the operating threshold on unclamped A scores. Recorded in docs/spike-b-tolerances.md; the measurement is results/sentinel_noise_floor.json from scripts/measure_sentinel_noise_floor.py (a top-level noise_floor field names the configuration).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Every text contributes to both gates: no text is hidden by a clip, and no text can make gate 1a fail through the 0.1 cliff. The log ratio is not what Sentinel outputs (it clips, cuts off and aggregates per conversation), so gates 2 and 3 are the ones that test the deployed decisions, and a difference visible only below the clip would fail 1a without changing any returned score. Which score the operating threshold is chosen on is open and belongs to TASK-11; the earlier note that it is chosen on unclamped scores is withdrawn. TASK-8 must read the log ratio out with the same similarity_formula in both environments. A and B must still be compared on CPU float32. The 4.38e-6 limit is tight (see decision 23 for how a failure is read). 200 texts is a lower bound and one machine (Apple M4, 4 torch threads) was measured.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep decision 22 (unclamped scores with only the 0.1 cut-off removed): rejected, because 94 of 200 texts still tie at 0.0. Keep the returned scores: rejected, as 125 of 200 tie and the 0.1 cut-off is a cliff. Spearman on non-tied texts only: rejected as discarding half the texts and making the sample depend on A. Compare embeddings only: kept as a diagnostic level in decision 23, not as a gate, because the gates were fixed in terms of scores.
<!-- SECTION:ALTERNATIVES:END -->

