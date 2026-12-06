---
id: decision-38
title: Every task plan is checked against the project brief before it is proposed
date: '2026-12-06T21:25:37Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The project brief (claude.ai artifact "Project brief: catching grooming early") sets the three questions the project answers: how early each detector catches grooming, who it wrongly flags, and what it retains about children's chats. Task plans were written from the task alone. Planning TASK-10 against the brief showed reuse later tasks need (counts for the review-burden bridge, a flag-rate building block for benign-only data) and a brief item no task covers (whether flags land on grooming or approach turns).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Before proposing a plan for any task, an agent checks it against the brief and says which questions it serves, what later tasks reuse from it, and what the brief asks for that no task covers. Uncovered items become proposed tasks, not scope added to the current one. The brief predates later decisions; where they differ, Backlog decisions win and the plan says so. Rule recorded in AGENTS.md under "Division of work".
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Plans take one more read. Gaps between the brief and the board surface at planning time instead of at the report. The brief can go stale (for example, it still names PANC as the main dataset), so the check compares against decisions as well as the brief.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Leave it to each agent's memory: not shared with other contributors' agents, and invisible in the repo. Check only at milestones: gaps found late, after the code is shaped.
<!-- SECTION:ALTERNATIVES:END -->

