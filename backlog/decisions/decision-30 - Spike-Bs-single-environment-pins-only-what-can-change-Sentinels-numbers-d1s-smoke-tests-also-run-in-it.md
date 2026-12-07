---
id: decision-30
title: >-
  Spike B's single environment pins only what can change Sentinel's numbers;
  d1's smoke tests also run in it
date: '2026-12-05T12:48:53Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-29 built B as a separate uv project with transformers pinned to .venv-d1's lock. Its first resolve let other shared packages drift from .venv-d1 (huggingface-hub 2.6.0 vs 2.4.0). Constraining every shared package to the root lock was proposed and rejected by Yai as over-restrictive: drift that matters should be caught by tests.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
B pins only what can change the numbers: torch 2.15.0 and numpy 1.26.4 to match A (decision-23), transformers 5.23.0 and tokenizers 0.23.3 to match .venv-d1 (tokenizers decides the token ids that gate 1a reads first). sentence-transformers>=4 resolves to the newest. Every other package floats. Because adopting B means d1 runs there too, TASK-8 also runs d1's smoke tests (GROOMING_REQUIRE_D1=1) in B. Decided by Yai on 2026-12-05, before any comparison was run.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Drift in a floating package that affects Sentinel shows up in gates 1a and 1b, end to end, and decision-23's order attributes it. d1's smoke tests catch d1 failing to load or answer in B, but not subtle numerical drift in d1; nothing in Spike B measures that. No sync test between the two locks is needed.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Constrain every package shared with .venv-d1 to the root lock (uv export --extra d1 as constraint-dependencies, plus a test that the two stay in step): fewer suspects if a gate fails, but freezes packages that do not touch the arithmetic, and costs maintenance. Pin transformers alone: leaves tokenizers, which gate 1a reads first, to resolve by luck.
<!-- SECTION:ALTERNATIVES:END -->

