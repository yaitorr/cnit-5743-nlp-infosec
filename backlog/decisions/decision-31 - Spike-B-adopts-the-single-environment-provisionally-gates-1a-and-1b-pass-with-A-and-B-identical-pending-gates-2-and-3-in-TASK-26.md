---
id: decision-31
title: >-
  Spike B adopts the single environment provisionally: gates 1a and 1b pass with
  A and B identical, pending gates 2 and 3 in TASK-26
date: '2026-12-05T19:28:20Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-8 compared Sentinel in environment A (.venv-sentinel: sentence-transformers 3.4.1, transformers 4.57.6, tokenizers 0.22.2) with the single environment B (envs/spike-b: 6.3.0, 5.23.0, 0.23.3; decision-30) on 200 synthetic texts, CPU float32, batch 32, 4 threads, on the Apple M4 that measured noise_floor. All gates of docs/spike-b-tolerances.md must pass; gates 2 and 3 need TASK-11 and were split into TASK-26 at Yai's direction.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Gates 1a and 1b pass: token ids, embeddings and log ratios are identical for all 200 texts (max log-ratio difference 0.0 against 4.38e-6; Spearman 1.0). The single environment is adopted provisionally. It becomes final only if TASK-26 finds gates 2 and 3 passing; if either fails, A and d1 stay separate. Until then the cascade keeps its two environments; nothing is migrated.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
In B: Sentinel's own suite 114/114 and d1's smoke tests 16/16 pass. The repo's suite had one failure, an exception type that changed (FileNotFoundError instead of ValueError for a missing relative encoder path); the test now accepts both, since decision 10 only needs the load refused. sentence-transformers 6 deprecates tokenize for preprocess; the comparer uses whichever the installed version encodes with. Not shown: agreement on MPS, on other encoders, or on PAN-2012 decisions (TASK-26), and any numerical drift in d1 in B (only its smoke tests ran). If adopted, scripts/fetch_encoder.py and fetch_d1.py can share pins (TASK-8 note from TASK-6).
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep A and d1 separate now: safe, but ignores passing evidence and keeps two environments and the file handoff in the cascade. Adopt outright: premature, since gates 2 and 3 are unevaluated and all gates must pass.
<!-- SECTION:ALTERNATIVES:END -->

