---
superseded_by: decision-156
updated_date: '2026-12-15T12:16:52Z'
id: decision-149
title: >-
  The report recommends privacy first: a platform should prefer a detector that
  keeps no store of children's abuse conversations, which today means d1, and
  accept any detection gap
date: '2026-12-14T16:25:42Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-24's privacy comparison drafted two recommendations (2026-12-09): A, prefer d1 if it detects about as well as Sentinel, else Sentinel under conditions; B, privacy first whatever the numbers. The choice was to wait for the TASK-11 and TASK-13 results. TASK-13 (d1 on PAN-2012) did not run by the report cutoff (2026-12-14), so A cannot reach an answer. TASK-29 showed a saved Sentinel index keeps every stored message in plaintext and by default shows neighbours' text to reviewers (decision-131).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The report (TASK-34, privacy section) recommends B. A platform should prefer a design that keeps no store of children's abuse conversations, which today means d1, and accept any detection gap as the price. Sentinel-style matching belongs in research on decoy or consented data, not in a production index of real victims' conversations; a platform that uses it anyway saves the index without text, rebuilds it on the 90-day schedule with overturned cases removed (decision-90, decision-95), and never shows reviewers other people's conversations. Chosen by David on 2026-12-14.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The recommendation does not depend on d1's detection results, so the report states the gap as not measured rather than weighing it. It applies decision-95's preference for detectors with no example corpus at full strength. TASK-24's page, when written, carries the same recommendation.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
A (results-dependent): rejected because d1 was not run, so it could not say which detector to prefer. Keeping both as an open question: rejected as giving a platform no recommendation.
<!-- SECTION:ALTERNATIVES:END -->

