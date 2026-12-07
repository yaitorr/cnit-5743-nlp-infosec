---
updated_date: '2026-12-07T10:45:46Z'
title: >-
  Brief drift is a reviewer finding, and a brief change needs a team member's
  approval in the pull request that carries it
id: decision-55
date: '2026-12-07T10:39:00Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The project brief (claude.ai artifact, public) is the yardstick task plans are checked against (decision-38). It predates later decisions, and on 2026-12-07 it still named PANC as the main dataset until Yai had an agent update it by hand. Yai asked whether the new alignment reviewer should keep the brief up to date itself.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The alignment reviewer reports where the brief is out of date as a finding, as a proposed edit. It edits nothing, the brief included. Only decisions that change the project as a whole (its data, its questions, what counts as an alert, what is published) go into the brief; technical decisions stay out, and the brief links the decisions directory on main instead of citing decision numbers.

The proposed edit is written into the Backlog item it comes from: the decision, or the task's notes when no decision covers it. It gives the section, what the brief says now, what contradicts it, and the new wording. At least one team member approves it in the pull request that carries that Backlog item, and only then is it published. The brief's update line says what changed. No agent publishes a brief change on its own. Decided by Yai on 2026-12-07.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Brief drift surfaces at planning time rather than at the report. The approval lives in GitHub, next to the decision or task that caused the change, so it has the same history and review as the rest of the project, even though the brief itself is a claude.ai page outside the repo. Brief edits wait for a pull-request approval, so the brief can lag a decision by the length of a review.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Let the alignment reviewer edit the brief: it would be changing its own yardstick, so a plan that conflicts with the brief could be absorbed into it instead of reported, and a public page would change with no human check. Record the approver on the brief itself: puts names on a public page and keeps the approval outside GitHub. Move the brief into the repo so changes go through pull-request review directly: loses the published page; not chosen now.
<!-- SECTION:ALTERNATIVES:END -->

