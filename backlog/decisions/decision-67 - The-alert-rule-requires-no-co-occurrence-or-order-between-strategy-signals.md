---
id: decision-67
title: The alert rule requires no co-occurrence or order between strategy signals
date: '2026-12-07T13:44:29Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The PR 17 review asked whether, for example, a meeting proposal should count only after a sexualization or secrecy signal (TASK-25 AC #2). d1's combine takes one prefix's answers at a time, and d1 reads the whole prefix.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
David chose on 2026-12-07: every signal adds to the score whenever it appears. Meeting (GS-08) and media progression (GS-05) carry a low weight (decision-66), so they matter mainly alongside other signals.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The rule keeps D1Detector's combine contract (one prefix's answers in, one score out). If TASK-13 chooses a window, earlier signals can drop out of d1's view; the harness's first flag is final, so this changes scores after the flag but not when a conversation is flagged.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Count meeting only after an earlier sexual or secrecy signal: needs the rule to read earlier prefixes' answers, a contract change, for an effect the low weight already gives most of.
<!-- SECTION:ALTERNATIVES:END -->

