---
id: decision-138
title: >-
  TASK-38 bands conversation length at 0, 1-5, 6-9, 10-49 and 50+ messages, with
  0 for conversations the loader's cleaning leaves empty
date: '2026-12-12T00:40:12Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-136 set the bands at 1-5, 6-9, 10-49 and 50+. The first real run found 31 conversations with no message left after cleaning (13 test positives, 14 test negatives, 4 validation negatives). The sweep counts them (the 13 positives are misses), so the breakdown must place them to reproduce its confusion counts.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Add a fifth band, 0, before 1-5. Edges are 1 (empty), MIN_MESSAGES (6), skewness's floor (10) and PREFIX_CAP (50). The 0 band is unflaggable, like 1-5 and 6-9. The rest of decision-136 stands.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The 13 empty positives stay visible as misses caused by cleaning, not hidden among short chats, and the report can say so. Each cross-tab with a band gains one value.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Fold them into a 0-5 band: fewer cells, but cleaning losses become indistinguishable from short chats. Drop them: the breakdown would no longer reproduce the sweep.
<!-- SECTION:ALTERNATIVES:END -->

