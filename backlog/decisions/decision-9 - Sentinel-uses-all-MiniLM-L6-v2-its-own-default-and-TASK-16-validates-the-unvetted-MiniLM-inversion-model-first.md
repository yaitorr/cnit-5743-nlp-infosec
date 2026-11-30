---
id: decision-9
title: >-
  Sentinel uses all-MiniLM-L6-v2, its own default, and TASK-16 validates the
  unvetted MiniLM inversion model first
date: '2026-11-30T20:10:14Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The encoder fixes every Sentinel score, the noise floor (TASK-7) and the embedding-inversion privacy test (TASK-16). Sentinel accepts any sentence-transformers model; at the pinned commit 66c69854 its README, tests and SentinelLocalIndex.from_texts default all use all-MiniLM-L6-v2 (384-d).
Inversion models found in a Hugging Face search on 2026-11-30: for all-MiniLM-L6-v2, vec2text/sbert-L6-128-noise-0.00001 (T5-base, blank model card, no stated licence, provenance unverified); for gtr-t5-base, the documented ielabgroup/vec2text_gtr-base-st_inversion and _corrector. None was found for all-mpnet-base-v2 or the E5 family (one search, not exhaustive).
Chosen after discussion with the task assignee on 2026-11-30.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Use sentence-transformers/all-MiniLM-L6-v2. gtr-t5-base with the ielabgroup models stays a named fallback for TASK-16 only; it is not pinned until it is actually needed.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Environment A matches the library defaults Roblox wrote and tested against. TASK-16 must validate the MiniLM inversion model on synthetic text before any privacy claim rests on it. If the fallback is used, the result shows that embeddings of that kind can be inverted, not that Sentinel's own index can be, and the write-up must say so. MiniLM is Apache-2.0; the MiniLM inversion model's licence is unstated.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
gtr-t5-base as Sentinel's encoder: firmer inversion evidence, but untested with Sentinel and a departure from its defaults. all-mpnet-base-v2 or an E5 model: no inversion model found, and E5 needs Sentinel's score-scaling function.
<!-- SECTION:ALTERNATIVES:END -->

