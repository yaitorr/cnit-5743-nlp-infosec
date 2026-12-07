---
updated_date: '2026-12-07T14:15:38Z'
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
The rule keeps D1Detector's combine contract (one prefix's answers in, one score out). With the whole prefix (decision-36's default), every earlier signal stays in d1's view. With a window, an early signal that drops out of the window before the other signals add up never counts, so a window can change whether and when a conversation is flagged; long conversations may force one, since d1 refuses states over its token limit. TASK-13 fixes the window before any test result and reports it.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Count meeting only after an earlier sexual or secrecy signal: needs the rule to read earlier prefixes' answers, a contract change, for an effect the low weight already gives most of.
<!-- SECTION:ALTERNATIVES:END -->

