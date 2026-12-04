---
updated_date: '2026-12-04T14:59:21Z'
id: decision-19
title: >-
  The d1 smoke test uses neutral synthetic text, skips outside the d1
  environment, and fails on a wrong snapshot
date: '2026-12-04T14:50:14Z'
status: proposed
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-6 needs evidence that the pinned d1 loads and answers a yes/no question. As in decision 12 for Sentinel, the check is on plumbing, not detection quality, and must involve no real or grooming-like text. d1 cannot load on transformers 4.57.6 (environment A): the weights load, then the tokenizer class TokenizersBackend is missing.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
tests/test_d1_smoke.py runs on CPU float32 and MPS float16: the executed code is the reviewed code; the dtype and device; a probability and zero output tokens; every cooking sentence scores higher than every weather sentence for the cooking question (an ordering, because the lowest cooking score, 0.52, sits close to 0.5); swapping the question reverses the answers; determinism; batched answers match single calls, including a batch mixing two questions, within a tolerance meant to catch a padding bug (1e-4 CPU, 3e-2 MPS, against measured 7e-6 and 6.5e-3). Loading and every call run with socket.connect, connect_ex and getaddrinfo refused, and any attempt fails the test even if a library swallows the exception. The snapshot gate is fetch_d1.snapshot_problems(), shared with --check and time_d1.py. The test skips when torch is absent, transformers is older than 5.15, or the snapshot is not fetched, unless GROOMING_REQUIRE_D1=1 turns those skips into failures; the documented d1 command sets it. It fails when the snapshot, its config or its code is not the pinned and reviewed one.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Passing shows the plumbing works on two devices, with no Python-level network use. It does not show the model detects grooming; two far-apart topics are separated by any working model. The skip switch means a broken d1 environment cannot look green when the documented command is used, but a plain `pytest` in an unprepared environment still skips. The MPS tolerance is wide on purpose and the measured gap (6.5e-3) is a fact about one Apple M4. The network guard does not see sockets opened outside Python or subprocesses. model.safetensors and tokenizer.json are not hashed by the gate (download record only). Proposed: the tolerances, skip switch and network guard were chosen by the agent, after two adversarial reviews, and have not been reviewed by the assignee.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Skip when the version is too old but fail on a wrong snapshot is chosen; failing on any environment other than d1's would make the default suite red. Test only on CPU: portable but says nothing about the device we will use. Use real chat: forbidden by AGENTS.md.
<!-- SECTION:ALTERNATIVES:END -->

