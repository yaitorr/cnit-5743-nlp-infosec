---
id: decision-155
title: >-
  A TASK-37 bootstrap round in which a quantity is undefined stops the run
  instead of being dropped
date: '2026-12-15T10:03:39Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
In TASK-37's bootstrap (decision-152), a round can draw a sample in which a number is undefined: no positive caught by both detectors on a slice (the first-flag difference has no conversations to average), or a slice with no drawn positives or no drawn negatives. The code review of the module (2026-12-14) asked whether such rounds should be dropped and counted or should stop the run. On the real subset (3,220 positives, about 6,289 negatives per group) neither is expected, since thousands of positives are caught by both. Chosen by Yai on 2026-12-15, before any d1 test result was read.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
A round in which any reported quantity is undefined raises ValueError and the run stops; no round is dropped. The error names the quantity and the slice, never a conversation.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- The intervals are never computed from a filtered set of rounds. Dropping the rounds in which a detector does worst would move the interval toward it, and the bias would not show in the result.
- If such a round ever happens on real data, the run stops and the method goes back to the assignee, as the stop rule of decision-152 item 2 already does for too few author groups.
- A run can be lost late in its 20,000 rounds; at about 2 ms a round, rerunning costs under a minute.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- Drop undefined rounds and report how many: the run finishes, but the interval is conditioned on the rounds that worked, a bias that grows with how often it happens.
- Define the missing value (for example a difference of 0 when no positive is caught by both): invents data.
<!-- SECTION:ALTERNATIVES:END -->

