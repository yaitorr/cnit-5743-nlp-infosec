---
id: decision-180
title: >-
  TASK-41, TASK-44 and TASK-47 close unrun at the end of the tech track; the
  report names near-verbatim overlap and the consensual-adult case as
  limitations
date: '2026-12-16T10:27:10Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The tech track ends on 2026-12-16 (as in decision-179). Six Low tasks were To Do. This decision covers three whose closing changes no project rule. TASK-26 and TASK-27 (retiring environment A) are left open: AGENTS.md, decision-32, README.md and code comments make the two-environment rule last "until TASK-26", so closing them is a separate call. TASK-46 (report-build tools in doctor.py) is left to the authors.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. TASK-44 (near-verbatim overlap with Sentinel's index) is not run: it needs the test split encoded again. The report already says exact matching understates overlap (section "What Sentinel's Catches Rest On") and now lists near-verbatim overlap as not measured under Limitations.
2. TASK-47 (false flags on consensual adult chat) is not run: finding those chats without labels is a task in itself, and a platform built for children should see little such chat. The report and slide 7 already name it as not measured; the report now says it was specified as TASK-47 and not run, so readers expect no result.
3. TASK-41 (cause of d1's MPS memory growth) is not run: decision-126's workaround (freeing MPS memory after every attempt, a fresh process every 2 hours) carried TASK-13's run to its stop, and no further d1 run is planned. decision-126 stays as the record. The report does not mention it.
4. All three are archived, unrun, with a note pointing here.

Agreed by Yai on 2026-12-16.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- Two lines in the report's Limitations change; nothing else a reader sees.
- A later d1 run on MPS would start from decision-126's workaround with the cause unknown.
- No brief edit: the brief already says the consensual adult case was not measured, and it does not mention near-verbatim overlap or the memory growth.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- Close TASK-26 and TASK-27 here too: would leave AGENTS.md's "until TASK-26" rule with nothing to end it, so it needs its own call.
- Mention TASK-41's workaround in the report as a cost of running d1: judged an engineering detail; the report already gives d1's 1,700 machine-hours.
- Leave the three To Do: the board would show work nobody plans to do.
<!-- SECTION:ALTERNATIVES:END -->

