---
updated_date: '2026-12-12T16:02:14Z'
title: >-
  The alignment reviewer runs once at plan time, an editorial reviewer checks
  the pull request, the reviewers that weigh a change against the whole project
  run at high effort, and agents disclose raw-data access
id: decision-143
date: '2026-12-12T15:54:43Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-38 had the alignment reviewer run twice: on the plan, and again before the pull request to catch drift. The second run read the plan again, while drift shows in the diff: scope that grew, decisions that landed, and documents that were not updated (the brief, the results page, docs, decision links). Nothing checked that last part. Reviewers also ran on whatever model and effort the starting session had, so a review could be shallower than the change it checked. The reviewers that weigh a change against the whole project (architectural, alignment) gain most from depth; the others check what is in front of them.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The alignment reviewer reviews the plan once, before it reaches the assignee. It still reports where the brief is already out of date with accepted decisions.

A new editorial reviewer runs before the pull request for tasks that touch something a reader sees (notebooks or the results site, committed results, the README or other docs, a decision that changes the project as a whole) and for every task that ran the alignment reviewer. It compares the diff with the plan and reports drift and what was not carried into the documents that should reflect it, including brief edits the task calls for. The brief-approval rules of decision-55 are unchanged; this splits who reports brief drift. Notebook text a reader sees is the editorial reviewer's; comments and docstrings stay the code reviewer's.

The architectural, alignment and editorial reviewers run on the most capable model available (for Claude, Opus) at high reasoning effort: each weighs a change against the whole project, and the editorial reviewer took over the drift check that the alignment reviewer's second run did at high effort. The quality and code reviewers run on the model and effort of the session that starts them.

For Claude Code, each reviewer is defined in .claude/agents/, which sets its model and effort and points back to AGENTS.md, the source of truth.

Agents disclose any access to raw data: reading a file under data/, artifacts/ or results/private/ sends its text to the model provider even when nothing is printed, so an agent names the paths it read and why, in its reply or, for a reviewer, in a Data access line that every report ends with (none when there was none). Reviewers should not need the data at all. No permission rules block these paths. Decided by Yai on 2026-12-12.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
One alignment run per task instead of two, and an editorial run on tasks that are reader-facing or that others build on. High-effort runs cost more and take longer, on three reviewers. A fixed high effort lowers effort for a session running at xhigh or max. The editorial reviewer sees only decisions recorded in Backlog. The agent definitions are Claude-specific; other agents follow AGENTS.md alone. Disclosure makes raw-data access visible after the fact; it does not prevent it, and the text has already reached the provider by then. The datasets' redistribution limits and possible minors' conversations (data/README.md) are why access stays rare and visible even though PAN12 can be downloaded.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep the second alignment run: it rereads the plan rather than the diff, and leaves documents unchecked. Give the editorial check to the code reviewer: it judges code and would mix concerns. High effort for every reviewer: cost on checks that do not need it. Name a model version (Opus 5.5): goes stale with the next release. Rules only in AGENTS.md: the model and effort are a request in prose, not applied by the tool. Deny rules in a committed .claude/settings.json for data/, artifacts/ and results/private/: they bind every session, the main one included, and would bar the counts and (conversation id, line) addresses AGENTS.md allows, while a shell command or a script still reads the files, so friction without a guarantee.
<!-- SECTION:ALTERNATIVES:END -->

