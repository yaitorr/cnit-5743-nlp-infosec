---
id: decision-131
title: >-
  Sentinel's default scoring explanations are a privacy finding: a reviewer sees
  only the assigned case, so a platform turns explanations off or limits them to
  the case
date: '2026-12-11T10:23:14Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Sentinel 66c69854 calculate_rare_class_affinity defaults to explain=True and include_neighbors=True. Each scored message then returns up to five nearest index texts, results are keyed by the scored text, and DEBUG logging records queries and neighbours. The index texts come from other people's chats (decisions 71 and 103), not the flagged conversation. Found by TASK-29's alignment review.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Treat this as a privacy finding, not as part of review. A reviewer needs the flagged conversation to adjudicate; what a reviewer sees is scoped to the assigned case. Our runs meet this (explain=False in detectors/sentinel.py, Sentinel logger at INFO). The recommendation to a platform is to turn explanations off or limit them to the case.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
TASK-29 records the finding with code references in docs/index-retention.md; TASK-24 can build its privacy argument on it, and it reaches TASK-24's owner through TASK-29's pull request rather than edits to TASK-24's notes. The proposed brief edit for Sentinel's privacy angle mentions it.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Treat neighbour texts as part of review setup, since reviewers read flagged chats anyway. Rejected: the neighbours are third parties' messages unrelated to the case, so showing them exposes the index to people who would never open its files.
<!-- SECTION:ALTERNATIVES:END -->

