---
id: decision-21
title: Other d1 runtimes (ONNX, GGUF/Ollama) are out of scope for TASK-6
date: '2026-12-04T14:50:15Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The repo ships only PyTorch safetensors weights and Python modeling code: no ONNX or GGUF file. The code is plain torch.nn.Module code, so the engine is PyTorch. d1 is an encoder with a decision head that reads its answer from a distribution and generates no tokens; Ollama and llama.cpp are built around generative decoder models. Not verified: whether either runtime could run d1.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
TASK-6 smoke-tests the pinned PyTorch model only. No follow-up task is created. A conversion would need an export of a custom model (variable-length batches, vision and audio towers, prompt.py and the calibration temperatures reimplemented) and an equivalence check against the pin.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
A converted model would remove trust_remote_code, a real security gain, but the converter would become the code to trust, and it would be a different artifact from the pinned one. If the privacy comparison (TASK-24) wants an on-device claim, this can be reopened.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Investigate an ONNX or MLX export now: scope not needed for the smoke test.
<!-- SECTION:ALTERNATIVES:END -->

