---
id: decision-55
title: >-
  Train/test separation is structural; validation is its own split tag, and
  TASK-11 builds the carve-out
date: '2026-12-07T10:44:32Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-2 gave the validation carve-out helper to TASK-17. TASK-10's alignment review (2026-12-07) found TASK-11 needs it first: Sentinel's index is built from train, so train conversations match their own index entries and score too high, and its operating threshold must come from negatives outside the index. TASK-11 runs before TASK-17. Yai chose to move the helper, 2026-12-07. This restates decision-2 with that one change.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The only access is conversations(Split.TRAIN) or conversations(Split.TEST); no method returns both. only(split, stream) raises as soon as a conversation of another split appears. Split.VALIDATION exists; loaders refuse it, and a helper built in TASK-11 re-tags a carve-out of train chosen by a stable hash of the conversation id. The index is built from train minus that carve-out; thresholds are chosen on validation. TASK-13, TASK-17 and TASK-18 reuse the helper. Detectors never receive the split.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Index building must read through only(Split.TRAIN, ...) and leave out the carve-out. The guard cannot detect near-duplicate chats across splits or the multi-segment pairs noted in TASK-2, so a carve-out conversation could still resemble an indexed one. Whether validation is stratified, and its size, are TASK-11's to decide: train has about 2,016 positives.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep the helper in TASK-17 and let TASK-11 choose Sentinel's threshold on train: its train scores are inflated, so the threshold would be too high. Use part of test for thresholds: tuning on test. Build the carve-out ad hoc inside TASK-11: TASK-13 and TASK-17 would need the same split and could drift from it.
<!-- SECTION:ALTERNATIVES:END -->

