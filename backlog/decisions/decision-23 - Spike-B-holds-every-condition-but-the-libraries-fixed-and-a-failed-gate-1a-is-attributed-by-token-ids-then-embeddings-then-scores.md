---
updated_date: '2026-12-05T11:48:54Z'
id: decision-23
title: >-
  Spike B holds every condition but the libraries fixed, and a failed gate 1a is
  attributed by token ids, then embeddings, then scores
date: '2026-12-05T11:28:04Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Gate 1a (at most 10 x noise_floor = 3.94e-6, decision 22) is tight. Environments A and B differ in sentence-transformers (3.4.1 against 4 or later), transformers (4.57.6 against 5.23.0) and tokenizers (0.22.2 against 0.23.3); torch 2.15.0 and numpy 1.26.4 are the same in A and in .venv-d1 (2026-12-05). A legitimate numerical change, such as a different attention kernel, could exceed the gate without any tokenizer difference. Gates 2 and 3 use an operating threshold that does not exist yet (TASK-11, TASK-22).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The project owner approved on 2026-12-05, before any comparison: (1) the gate stays at 10x; (2) TASK-8 holds torch and numpy versions, device and dtype (CPU float32), encoder snapshot, texts, batch size and thread count identical in A and B, records them, and does not compare if one differs; (3) a comparison reports the first level that differs among token ids (exact equality), raw embeddings, scores, and the verdict stays with the gate: a failed 1a is a failed 1a, the levels only attribute it; (4) the operating threshold is chosen on unclamped A scores. Written in docs/spike-b-tolerances.md (Comparison conditions, Reading a failure of gate 1a, Open items).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
A numerics-only failure is reported as one and is not excused; adopting B despite it would be a separate decision in TASK-8 with its own reasons. TASK-8 gains a precondition list and a comparison order. Not measured: the size of the attention-kernel and thread-count effects in A, so we do not know yet how close the gate sits to benign variation. Amended by decision 24 on 2026-12-05: gate 1a compares log ratios (not unclamped scores), so the third comparison level is the log ratio; and point (4), choosing the operating threshold on unclamped A scores, is withdrawn: which score it is chosen on is settled in TASK-11.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Widen the gate now: rejected, because it would be a guess made before any evidence. Treat a numerics-only failure as a pass: rejected, because it would let the explanation change the verdict after the fact. Measure attention implementation and thread count in A first: deferred, as it goes beyond TASK-7 criteria; it can be done before TASK-8 if wanted.
<!-- SECTION:ALTERNATIVES:END -->

