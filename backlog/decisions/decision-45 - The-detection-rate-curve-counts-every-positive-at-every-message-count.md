---
id: decision-45
title: The detection-rate curve counts every positive at every message count
date: '2026-12-07T09:58:18Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-10 AC2: detection rate versus messages seen, in absolute message counts. On PAN-2012 the median positive has 5 non-empty messages, so most positives end long before k reaches 90. Settled with Yai 2026-12-06.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The detection rate at k is the positives flagged at or before message k divided by all positives; a positive that ended unflagged stays a miss at every k. The false-positive rate at k is computed the same way over all negatives.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The curve never decreases and ends at full-length recall and the overall false-positive rate. It plateaus early on PAN-2012, which is the earliness story the segments allow.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Count only conversations still open at k (at least k messages): answers "of chats this long, how many are caught", but is not monotone and gets noisy as few long positives remain.
<!-- SECTION:ALTERNATIVES:END -->

