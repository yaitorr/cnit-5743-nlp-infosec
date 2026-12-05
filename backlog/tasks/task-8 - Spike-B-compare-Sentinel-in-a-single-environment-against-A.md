---
id: TASK-8
title: 'Spike B: compare Sentinel in a single environment against A'
status: To Do
assignee: []
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-05T11:48:54Z'
labels:
  - sentinel
  - d1
  - boilerplate
  - track-tech
milestone: m-0
dependencies:
  - TASK-7
  - TASK-6
  - TASK-2
documentation:
  - docs/spike-b-tolerances.md
type: spike
ordinal: 8000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
One environment would simplify the harness but overrides Sentinel's tested dependency pins. The decision needs evidence against thresholds that were fixed before running.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 A single environment with sentence-transformers>=4 and transformers>=5.15 exists without modifying the locked sentinel and d1 extras
- [ ] #2 Sentinel's test suite run in that environment; failures listed
- [ ] #3 Gates 1a, 1b, 2 and 3 in docs/spike-b-tolerances.md evaluated and recorded
- [ ] #4 Decision recorded in the decision log: adopt the single environment or keep A and d1 separate, with reasoning
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-04 (agent, at Yai's direction, from TASK-6): follow-up once this spike is decided. scripts/fetch_encoder.py (huggingface_hub<1, environment A) and scripts/fetch_d1.py (huggingface_hub>=1, environment B) share their download and pin-check code in scripts/_hf_pin.py, but their PEP 723 pins differ because each check() loads a different model stack. If the single environment is adopted, the pins can be unified and the two scripts merged into one with a model registry; if A and d1 stay separate, nothing changes. Deliberately not done in TASK-6, so the refactor does not pre-empt this decision.

2026-12-04 (agent, at Yai's direction, from TASK-6): d1 loads only on transformers 5.x. In environment A (transformers 4.57.6) the weights load but the tokenizer fails with "Tokenizer class TokenizersBackend does not exist or is not currently imported", so d1 cannot run there. The single environment for this spike therefore has to be built from d1's side, adding Sentinel's sentence-transformers>=4 to d1's stack (AC 1), not the other way round. This confirms the constraint behind the spike; it is not evidence for or against adopting the single environment.

2026-12-05 (agent, at Yai's direction, from TASK-7): conditions and comparison order are fixed in docs/spike-b-tolerances.md (sections Comparison conditions and Reading a failure of gate 1a) and decision-23. Before comparing: record torch, numpy, device, dtype, encoder snapshot, text hash, batch size and thread count for A and B; the comparison reports token ids, then embeddings, then scores; gates 1a and 1b use unclamped scores (decision-22), noise_floor = 3.941e-7 on CPU float32.

Correction (2026-12-05, agent, at Yai's direction, from TASK-7): gates 1a and 1b compare the log ratio, not unclamped scores, and noise_floor = 4.381e-7 on CPU float32 (limit 4.38e-6); see decision-24 and docs/spike-b-tolerances.md. Read the log ratio out in both environments with calculate_rare_class_affinity(similarity_formula=<third value of sentinel.score_formulae.contrastive_components>, min_score_to_consider=-inf), as scripts/measure_sentinel_noise_floor.py does. The comparison levels are token ids, then embeddings, then log ratios. This replaces the line above that says gates 1a and 1b use unclamped scores (decision-22) and the 3.941e-7 floor.
<!-- SECTION:NOTES:END -->
