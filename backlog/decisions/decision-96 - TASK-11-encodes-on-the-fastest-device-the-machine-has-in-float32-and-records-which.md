---
id: decision-96
title: >-
  TASK-11 encodes on the fastest device the machine has, in float32, and records
  which
date: '2026-12-09T05:26:21Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Decision-76 fixed TASK-11's run in environment A on CPU float32. Sentinel's from_texts and load accept no device: sentence-transformers picks the fastest one it finds (CUDA, then MPS, then CPU), so the first PAN-2012 index was built on MPS without anyone choosing it. The code was then made to force CPU. Measured on the real index (Apple M4, environment A, 2026-12-08 and 2026-12-09): the index builds in 632 s on CPU and 311 s on MPS; batched scoring of the 1,373,679 distinct held-out texts extrapolates to about 0.6 h on CPU and 0.5 h on MPS. results/sentinel_noise_floor.json measured the batch-size noise floor of a log ratio on each device: CPU float32 4.38e-7, MPS float32 2.41e-7, MPS float16 1.68e-4.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Yai decided on 2026-12-09 that the run uses the fastest medium available. grooming_eval.sentinel_run.fastest_device picks CUDA, then MPS, then CPU at run time; the encoder runs there in float32 (Sentinel's own dtype). The device is a run setting: it is recorded in the index's run.json, the cache's provenance and the sweep's meta, and a reader refuses an index or cache from another device. The near-threshold tolerance is 10 x that device's own float32 noise floor (decision-35), read from results/sentinel_noise_floor.json; the file's headline CPU floor stays the Spike B reference (decision-22). This supersedes decision-76's 'CPU float32' only; the run stays in environment A.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
On this machine the run uses MPS: the index builds in half the time, and scoring is about 15% faster. Scores on different devices differ by numerical noise that has not been measured across devices, so a teammate without MPS gets device cpu, must rebuild the index and rescore, and may see flags within the tolerance flip. A CUDA run is refused at the sweep until a CUDA floor is measured. The sweep must run on a machine whose fastest device matches the cache's. On the real-data probe the largest difference between batched and one-at-a-time scoring was 4.3e-7 on MPS (3.4e-7 on CPU), about 1.8 times the MPS floor measured on 200 synthetic texts and within the 10 x tolerance: the floor is a lower bound (decision-22). Spike B and TASK-26's gates still compare on CPU float32 and are unaffected.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep CPU float32 (decision-76): one device everyone has and the Spike B reference, at about twice the index build time. MPS float16: faster still, but about 700 times the batch noise and not Sentinel's dtype. Let Sentinel pick the device without recording it: rejected, because the scores could not be traced to the device that made them.
<!-- SECTION:ALTERNATIVES:END -->

