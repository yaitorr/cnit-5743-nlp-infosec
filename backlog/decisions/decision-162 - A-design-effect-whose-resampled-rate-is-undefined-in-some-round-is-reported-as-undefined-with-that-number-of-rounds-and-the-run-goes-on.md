---
id: decision-162
title: >-
  A design effect whose resampled rate is undefined in some round is reported as
  undefined with that number of rounds, and the run goes on
date: '2026-12-15T16:39:23Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-161 item 1 takes the design effect, where author groups are held fixed, from a fixed-threshold interval of each rate over the resampled conversations only. A round can draw none of a slice's resampled positives or negatives while the held ones keep the main rate defined; the resampled rate then has no denominator. The implementation stopped the whole run there, so a diagnostic blocked the main intervals and tests, which decision-160 rejected for the left-out sensitivity. On PAN-2012 it needs a round that draws none of thousands of author groups at once, so it is practically impossible, but the rule has to say what happens.

Timing: settled before any bootstrap round was drawn on the real data.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. A rate whose resampled rate is undefined in at least one round has no resampled interval and no design effect: both are recorded as undefined, beside the number of rounds in which it was undefined. The rounds are not dropped to compute it from the rest, since dropping the rounds that draw least of a slice would bias the width (decision-155's reasoning).
2. The main intervals, the fixed-threshold intervals over every conversation and the paired tests are unaffected; decision-155 still stops the run when one of those is undefined in a round.
3. Where it is defined, the design effect is stored in the committed file beside the widths it comes from, so no reader recomputes it from the fields over every conversation.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- PointInterval gains the number of rounds the resampled rate was undefined (0 where defined) and the design effect itself, checked against the widths when read. Schema stays 2, since no schema-2 file has been committed.
- The page says "undefined" for such a rate, with the number of rounds, and labels every design effect where groups are held as over the resampled conversations, the held group excluded.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Stop the run, with a message naming the design effect: consistent with decision-155, but a diagnostic blocks the main result. Check before the run that every slice's resampled side has enough author groups: one more threshold set by hand. Drop the undefined rounds and compute from the rest: biases the width.
<!-- SECTION:ALTERNATIVES:END -->

