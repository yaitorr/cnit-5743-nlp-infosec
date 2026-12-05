---
superseded_by: decision-24
updated_date: '2026-12-05T11:48:54Z'
id: decision-22
title: >-
  Spike B gates 1a and 1b compare unclamped scores, and noise_floor is measured
  on CPU float32
date: '2026-12-05T11:01:38Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Sentinel sets every score below 0.1 (min_score_to_consider) to exactly 0.0, so a returned score is discontinuous at 0.1. TASK-7 measured the batch-size noise floor in environment A on 200 neutral synthetic texts: 125 of 200 (62.5%) were clamped to 0.0. Gate 1a (max absolute score difference, A vs B, at most 10 x noise_floor) and gate 1b (Spearman, at least 0.999) did not say whether scores are clamped or not. Spike B compares Sentinel with Sentinel (environment A against the single environment), so both sides apply the same clamp unless it is switched off in both. The three measured configurations differ by a factor of about 250: CPU float32 3.9e-7, MPS float32 2.4e-7, MPS float16 1.0e-4.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The project owner decided on 2026-12-05, before any A-vs-B comparison, that gates 1a and 1b use unclamped scores (A is scored with min_score_to_consider=-inf), and that noise_floor is the maximum absolute unclamped score difference at batch sizes 1 vs 32 on CPU float32, the reference configuration of decision 20: 3.941e-7. Gate 1a is therefore at most 3.94e-6. Recorded in docs/spike-b-tolerances.md (Step 0, gates, decision log); the measurement is results/sentinel_noise_floor.json from scripts/measure_sentinel_noise_floor.py.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Gate 1a cannot fail because one text sits near the 0.1 cliff; only numerical differences move it. Gate 1b has no ties at 0.0 to distort it. A and B must be compared on CPU float32; a comparison on MPS float16 (d1 working device) is not covered by this floor and would need its own. The 3.94e-6 limit is tight: a legitimate numerical change between library versions (kernels, attention implementation) could exceed it, and Spike B would then report it as a difference. The unclamped floor varies little with the texts (seeds 0 to 5 gave 3.1e-7 to 4.0e-7 on CPU float32), but 200 texts is a lower bound and only one machine (Apple M4) was measured. Gates 2 and 3, which use an operating threshold chosen on A, are not changed by this decision.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep the clamped scores (what the doc literally said): rejected, because one text within noise of 0.1 would fail gate 1a by a factor of about 30,000 without any real difference, and clamped scores hide the noise of 62.5% of the texts. Keep clamped scores and exclude near-threshold texts: rejected as more complex and a tuning knob. Use MPS float16 as the floor (d1 working device): rejected for now, since A in float16 is not a configuration Sentinel ships and it would loosen the gate by about 250 times. Use each device against its own floor: rejected as doubling the Spike B comparisons.
<!-- SECTION:ALTERNATIVES:END -->

