---
superseded_by: decision-133
updated_date: '2026-12-11T10:46:16Z'
id: decision-132
title: >-
  TASK-29 states what input each detector needs from the decisions already
  taken, with no separate task to measure the input buffer
date: '2026-12-11T10:23:16Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-29's alignment review proposed a task measuring how much conversation each detector must hold to score, since the brief says d1 needs long windows of conversation. Under decisions 34 and 36 both detectors as we run them read the whole conversation so far, the comparison caps chats at 50 messages (TASK-35), and TASK-13's state-length check gives d1's token lengths. The report cut-off is 2026-12-14.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
No new task. TASK-29's acceptance criterion #2 states that both detectors need the conversation so far, capped at 50 messages in the comparison, citing those decisions and tasks.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The brief's d1 line ("needs long windows of conversation as input") no longer marks a difference between the detectors; TASK-29 proposes a brief edit. No per-conversation buffer distribution is reported.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
A separate task measuring messages and tokens buffered per scored conversation. Rejected for now: it would not separate the two detectors here and competes with the final week's higher-priority work.
<!-- SECTION:ALTERNATIVES:END -->

