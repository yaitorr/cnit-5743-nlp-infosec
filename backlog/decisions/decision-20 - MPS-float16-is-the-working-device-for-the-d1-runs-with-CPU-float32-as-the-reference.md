---
id: decision-20
title: >-
  MPS float16 is the working device for the d1 runs, with CPU float32 as the
  reference
date: '2026-12-04T14:50:15Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Measured 2026-12-04 on an Apple M4 (macOS 27.0.1, torch 2.15.0, transformers 5.23.0), N = 20 calls after 3 warm-ups, two runs: one call is 22 ms (MPS float16) vs 65 ms (CPU float32) at 42 tokens, 81 vs 159 at 282, 575 vs 1,204 at 2,032. The two agree on every yes/no decision over 24 texts (largest P(yes) gap 2.8e-3). Batched and single-call answers differ by up to 6.5e-3 on MPS float16 and 7e-6 on CPU float32. The model card recommends float16 on accelerators and warns against bfloat16.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
TASK-13 and later d1 runs use MPS with float16. CPU with float32 is the reference for any check or comparison. bfloat16 is not used.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
About 2x to 3x faster than CPU. MPS exists only on Apple silicon, so a contributor on another platform runs CPU float32 and answers can differ by about 3e-3 in P(yes), which matters for any threshold near a boundary. Batch size changes MPS answers by up to about 6.5e-3, so the batch size must be fixed and recorded for a run. Cost scales with questions x input tokens; TASK-13 still needs the PAN-2012 token-length distribution.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
CPU float32 only: portable and the model's training precision, but 2x to 3x slower. bfloat16: the card reports it changed the top answer on 0.8% of text rows. CUDA: no such hardware here, untested.
<!-- SECTION:ALTERNATIVES:END -->

