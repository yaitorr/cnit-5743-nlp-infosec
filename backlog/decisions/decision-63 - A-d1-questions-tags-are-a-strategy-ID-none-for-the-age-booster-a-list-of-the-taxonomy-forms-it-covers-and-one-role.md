---
id: decision-63
title: >-
  A d1 question's tags are a strategy ID (none for the age booster), a list of
  the taxonomy forms it covers, and one role
date: '2026-12-07T13:12:57Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-12 architecture review: the first schema used form 'both' for merged questions and a pseudo-strategy 'AGE' with form 'none' for the age-evidence question. TASK-25 joins d1 answers back to these tags, so the tags must say exactly what the taxonomy says.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
David (assignee) chose option 1 on 2026-12-07: strategy is a taxonomy ID GS-NN or null; forms is a list of 'explicit'/'implicit' (both for a merged question); role is alert-driving, weighted, context-only or booster. Only the age-evidence question has no strategy, no forms and role booster (decision-27: age boosts but is not a strategy). The loader rejects anything else, and repeated ids.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
TASK-25 reads question.forms instead of decoding 'both'; age is found by role, not by a fake strategy ID. A malformed tag fails at load, not during a run.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep 'both'/'AGE'/'none' and document them (rejected: invented values the taxonomy does not have).
<!-- SECTION:ALTERNATIVES:END -->

