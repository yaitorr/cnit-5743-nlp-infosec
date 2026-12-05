---
id: decision-11
title: >-
  An agent always works on behalf of the task assignee, and any proposal is
  discussed with them before the agent goes ahead
date: '2026-11-30T20:15:27Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Decision 8 let an agent drive implementation at the assignee's direction, with design choices put to the assignee. While planning TASK-4 (2026-11-30) the assignee clarified the intent behind that: an agent is always acting for the assignee, so the discussion applies to every proposal (a pin, a note on another task, a change to AGENTS.md), not only to design questions inside the code.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
AGENTS.md "Division of work" gains a lead rule: an agent always works on behalf of the task's assignee, and any proposal is discussed with the assignee before the agent goes ahead; nothing is settled by being written into code, Backlog or a PR first. Decision 8 stands; this states its premise more broadly.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Agents ask before writing to another task's notes, changing AGENTS.md, or adding pins and dependencies, even when the change is small. More round trips, in exchange for the assignee always knowing what was decided in their name.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Leave it implicit in decision 8 (the TASK-4 session showed it can be read as covering only design questions). Require written approval per action (too heavy).
<!-- SECTION:ALTERNATIVES:END -->

