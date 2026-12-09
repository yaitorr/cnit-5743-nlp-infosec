---
id: decision-60
title: >-
  The d1 question set has one yes/no question per strategy, two where a
  strategy's explicit and implicit forms have different roles, plus one
  age-evidence question
date: '2026-12-07T11:11:19Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-12 writes the questions d1 answers on every prefix. Each question is a separate d1 pass over every prefix, so the count drives TASK-13's cost. The taxonomy (decisions 25-28) gives each strategy form a role; age evidence is a booster, not a strategy (decision-27).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
One question per strategy. Where a strategy's two forms have different roles (GS-01 context-only vs weighted; GS-04, GS-06, GS-10 alert-driving vs weighted), it gets one question per form. GS-03, GS-05 and GS-07 merge their forms into one question because both forms share a role; GS-02, GS-08 and GS-09 have one form. One separate yes/no question asks for evidence that a speaker is under 18, for the booster. 15 questions in all. Every answer is yes/no (d1's noul type). Chosen by David (policy lead) on 2026-12-07; drafted by Claude Code at David's direction.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
About 17% fewer d1 passes than one question per form (18). A merged question cannot tell its two forms apart, which costs nothing while their roles match. Yes/no gives one probability per question for TASK-25's rule; TASK-17 can check calibration only against conversation labels, since PAN-2012 has no strategy labels.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
One question per form (18): keeps every form separate at more cost. One question per strategy with no splits (11): cheapest, but merges forms with different roles into one answer. Choice or score types: d1 supports them, but yes/no is what was smoke-tested and keeps calibration simple.
<!-- SECTION:ALTERNATIVES:END -->

