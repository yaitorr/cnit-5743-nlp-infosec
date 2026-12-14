---
id: decision-108
title: The d1 PAN-2012 run reads each prefix whole, with no window
date: '2026-12-09T20:23:54Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-36 gave D1Detector an optional window and left choosing it to TASK-13; docs/alert-rule.md requires the choice before any test result, because it changes what d1 reads. A window makes cost linear instead of quadratic and limits dilution in long histories. TASK-13's notes record that q04, q07, q13 and q15 need conversation history, so a short window weakens them. With decision-77's 50-message cap, a whole prefix is at most 50 messages, and TASK-35's and TASK-36's cost estimates (decision-106's schedule) assume whole prefixes.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
TASK-13 runs d1 with window=None: the state after message n is messages 1 to n, rendered with the speaker-numbered transcript (decision-36), capped at 50 messages (decision-77). Chosen by Yai on 2026-12-09, before any d1 result.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- The history-dependent questions (q04, q07, q13, q15) see the whole capped prefix.
- Cost stays quadratic in prefix length, as costed in TASK-36; no re-estimate is needed.
- Dilution (one on-topic message in a long history scoring low) is a known limitation, reported with the results; the 50-message cap bounds it.
- The run's provenance records window=None, so a later windowed run cannot be mixed with this one.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- A fixed window of N messages: cheaper and less dilution, but weakens the history-dependent questions, and N would be chosen without any validation evidence.
- A window only for conversations over the length limit: deferred to the over-length check before the run; not needed unless that check finds any.
<!-- SECTION:ALTERNATIVES:END -->

