---
id: decision-1
title: >-
  Dataset loaders implement a Protocol over frozen records and stream one split
  at a time
date: '2026-11-30T19:03:45Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-3 needs one contract so the harness, metrics and detectors are dataset-agnostic and PANC or CONDA can plug in later. The PAN-2012 test split is 394 MB with 2.06M messages.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Loaders satisfy the typing.Protocol DatasetLoader: a name and conversations(split) returning an iterator of Conversation. Conversation and Message are frozen, slots, keyword-only dataclasses that validate their invariants at construction (indices run 1..n, lines strictly increase, suspicious indices exist, no blank text). conversations() checks the split and reads the label files at the call, then returns a lazy generator over the XML.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
A new loader needs no import from or subclass of our code and can reuse the contract test suite. A pass over the test split takes about 9 s and under 60 MB, and each detector run re-parses. Records cannot be mutated by a detector.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
An abstract base class (couples loaders to our code). A pandas DataFrame (no enforced shape). Materialising every conversation (well over 1 GB). A parquet cache in artifacts/ (extra dependency and a derived artifact to manage).
<!-- SECTION:ALTERNATIVES:END -->

