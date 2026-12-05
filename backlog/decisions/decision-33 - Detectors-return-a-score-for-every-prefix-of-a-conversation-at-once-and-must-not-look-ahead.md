---
id: decision-33
title: >-
  Detectors return a score for every prefix of a conversation at once, and must
  not look ahead
date: '2026-12-05T20:07:50Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-9 needs one interface for Sentinel and d1, evaluated at each prefix length. The threshold is not known when scoring: TASK-11 sets it at a fixed low false-positive rate from the scores themselves, and TASK-10 and TASK-17 look at several thresholds.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
A detector implements prefix_scores(messages) and returns one score per prefix length: entry i is the score after messages 1..i. The harness stores the scores once and applies any threshold afterwards (first_flag). Score i may depend only on messages 1..i; this is enforced by a prefix-consistency test applied to every detector, since the shape does not prevent look-ahead.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Thresholds can be swept without re-running a model. Sentinel encodes each message once (linear) instead of every prefix (quadratic: about 680,000 encodings instead of 1,166 for the longest PAN-2012 conversation), and d1 can batch prefixes. First-flag logic is a pure function testable in CI. Early stopping at the first flag is lost, but threshold sweeps need every score anyway. A wrapper that reads ahead would make detection look earlier than it is, so the no-look-ahead test is load-bearing.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
score(prefix) -> float called once per prefix length, stopping at the first flag: no look-ahead by construction, but a new threshold means re-scoring, and Sentinel would re-encode each message up to n times (or need a hidden cache).
<!-- SECTION:ALTERNATIVES:END -->

