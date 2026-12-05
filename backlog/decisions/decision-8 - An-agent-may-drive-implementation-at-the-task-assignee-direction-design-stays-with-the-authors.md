---
id: decision-8
title: >-
  An agent may drive implementation at the task assignee direction; design stays
  with the authors
date: '2026-11-30T19:03:47Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
AGENTS.md said agents never author core logic unprompted. For TASK-3 the owner asked the agent to write the code while the owner sets the direction and must be able to defend it (2026-11-30).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
As written in AGENTS.md Division of work: decisions go to the assignee with options and a recommendation; work proceeds in layers with a checkpoint after each; the agent is candid about what is unverified; authorship is recorded in the task notes and the PR; agents never tick owner-only Definition of Done items.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Faster implementation with the owner understanding as the gate. The architectural, quality and code reviewers still run.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Authors write all core logic (slower). Agents write it without checkpoints (understanding is lost).
<!-- SECTION:ALTERNATIVES:END -->

