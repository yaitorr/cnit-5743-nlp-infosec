---
superseded_by: decision-58
updated_date: '2026-12-07T10:56:43Z'
id: decision-2
title: >-
  Train/test separation is structural; validation is its own split tag that
  loaders never emit
date: '2026-11-30T19:03:45Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Acceptance criterion: an index built from train must never see test. A validation carve-out derived from the conversation id would still carry the TRAIN tag, so the guard protecting the index could not tell it apart (found in the architectural review, 2026-11-30).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The only access is conversations(Split.TRAIN) or conversations(Split.TEST); no method returns both. only(split, stream) raises as soon as a conversation of another split appears. Split.VALIDATION exists; loaders refuse it, and a TASK-17 helper re-tags a carve-out of train chosen by a stable hash of the conversation id. Detectors never receive the split.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Index building must read through only(Split.TRAIN, ...) (TASK-9). The guard cannot detect near-duplicate chats across splits or the multi-segment pairs noted in TASK-2. Whether validation is stratified is open: train has about 2,016 positives.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Convention plus a test only. Separate view objects per split. A validation carve-out that keeps the TRAIN tag.
<!-- SECTION:ALTERNATIVES:END -->

