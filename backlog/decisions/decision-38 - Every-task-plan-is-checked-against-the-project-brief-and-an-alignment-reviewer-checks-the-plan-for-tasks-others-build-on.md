---
superseded_by: decision-143
updated_date: '2026-12-12T15:54:48Z'
title: >-
  Every task plan is checked against the project brief, and an alignment
  reviewer checks the plan for tasks others build on
id: decision-38
date: '2026-12-06T21:25:37Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The project brief (claude.ai artifact "Project brief: catching grooming early") sets the three questions the project answers: how early each detector catches grooming, who it wrongly flags, and what it retains about children's chats. Task plans were written from the task alone. Planning TASK-10 against the brief showed reuse later tasks need (counts for the review-burden bridge, a flag-rate building block for benign-only data) and a brief item no task covers (whether flags land on grooming or approach turns).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Before proposing a plan for any task, an agent checks it against the brief and says which questions it serves, what later tasks reuse from it, and what the brief asks for that no task covers. Uncovered items become proposed tasks, not scope added to the current one. The brief predates later decisions; where they differ, Backlog decisions win and the plan says so.

For tasks whose output other tasks consume (loaders, metrics, the harness, the sweep format) or that answer one of the brief's questions, an alignment reviewer sub-agent reviews the plan, not the code: once before the plan is proposed to the assignee, and again before the pull request to catch drift (decisions that landed during the task, scope that grew). It reads the plan, the brief, the accepted decisions and the acceptance criteria of dependent tasks; its findings go to the assignee with the plan, and it settles nothing. The architectural, quality and code reviewers stay focused on code. Rules recorded in AGENTS.md under "Division of work" and "Coding preferences".
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Plans take one more read, and important tasks one more sub-agent run at each end. Gaps between the brief and the board surface at planning time instead of at the report, and an agent no longer grades its own plan. The brief can go stale (for example, it still names PANC as the main dataset), so the check compares against decisions as well as the brief. The reviewer can only check what is written down, so decisions must be recorded in Backlog, not left in chat.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Leave it to each agent's memory: not shared with other contributors' agents, and invisible in the repo. Check only at milestones: gaps found late, after the code is shaped. Add the check to the architectural reviewer: it runs only when contracts change, judges code without the plan's reasoning, and in TASK-10 two of its six main findings were alignment findings that took attention from seams; Yai preferred keeping code reviewers on code. Run the alignment reviewer on every task: cost and noise on chores.
<!-- SECTION:ALTERNATIVES:END -->

