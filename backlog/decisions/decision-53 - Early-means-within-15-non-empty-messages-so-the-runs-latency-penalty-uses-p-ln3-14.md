---
updated_date: '2026-12-07T11:44:50Z'
title: >-
  Early means within 15 non-empty messages, so the runs' latency penalty uses p
  = ln(3)/14
id: decision-53
date: '2026-12-07T10:22:28Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-10 needs an anchor m where the latency penalty is 0.5. Vogt et al.'s m = 90 sits past most PAN-2012 segments. 46% of training positives have a single author, so the median positive length (5) measures segment length, not earliness.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
m = 15, set from aggregate counts on the training split's two-author positives only (median 53 messages and 24 minutes; message 15 comes about 5 minutes in at the median; 79% reach it). Chosen by David (policy lead) on 2026-12-05; recorded from docs/review-burden.md, drafted by Claude Code at David's direction.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Results are not directly comparable with Vogt et al.; runs can report m = 90 alongside, which stays TASK-10's default p (decision-41). Revisit m if full-length data becomes available; PANC is not expected (decision-47).

Proposed brief edit (needs a team member's approval in the PR that carries this decision, decision-55):
- Section: References, "Datasets", the Vogt et al. (2021) entry.
- Says now: "Introduces latency-weighted F1, our main metric; we keep its penalty setting so our numbers line up with theirs."
- Contradicted by: the runs use m = 15 (p = ln(3)/14), with Vogt's m = 90 reported alongside.
- New wording: "Introduces latency-weighted F1, our main metric. We report it at their penalty setting, so our numbers line up with theirs, and at our own, which gives half credit at message 15 to suit PAN-2012's short segments."
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
m = 5 (median positive length), m = 8 to 10 (earlier working range; favours fast chats), m = 20 (lenient on slow chats), m = 90 (Vogt).
<!-- SECTION:ALTERNATIVES:END -->

