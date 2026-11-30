---
id: decision-12
title: >-
  Sentinel is smoke-tested by a pytest test on two neutral synthetic topics,
  skipped outside environment A
date: '2026-11-30T21:44:52Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-5 AC 2 needs an index built with SentinelLocalIndex.from_texts on synthetic texts to score held-out synthetic texts end to end. The repo is public and holds no real chat, and CI never builds environment A. Measured 2026-11-30 at Sentinel 66c69854 with the pinned encoder: held-out cooking sentences score 0.18-0.34 against an index of cooking vs weather, held-out weather scores exactly 0.0 (Sentinel zeroes scores below min_score_to_consider=0.1), and swapping the index labels reverses this. The aggregate rare_class_affinity_score is a skewness over the batch and was 0.0 on four texts, so it carries no signal here.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
tests/test_sentinel_smoke.py, a pytest test that skips itself when sentinel or the pinned encoder is absent (a stale encoder fails, so it cannot pass against the wrong snapshot). Texts are hand-written cooking (positive) and weather (negative) sentences, 8 per class in the index and 4 per class held out. It asserts embedding shape and unit norm, strict ordering of per-text scores (min of positives > max of negatives, and > 0), a negative control (swapped labels reverse the ordering), a save/load round trip, and, as documented facts, that save() writes the plaintext corpus (corpus.json) and that a saved index only loads from the repo root.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
It checks plumbing, not detection quality: two far-apart topics are separated by any working encoder, and it says nothing about grooming. It runs only where the sentinel extra is installed, so CI skips it and a regression in environment A is only seen by a person running it. Scores are checked by ordering and round-trip equality, not fixed values; numeric drift belongs to the noise floor (TASK-7). The corpus.json and relative-path tests will fail if Sentinel changes either behavior, which is the prompt to re-read what an index retains before TASK-16 or TASK-24 make any privacy claim.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
A standalone script (not part of the suite or the hygiene checks). Sentinel-style generic harm/benign sentences (closer to upstream, weaker separation for MiniLM, wording nearer our subject). Template-generated seeded sentences (more code, less readable). A mocked encoder (fast, but proves nothing about the real stack).
<!-- SECTION:ALTERNATIVES:END -->

