---
superseded_by: decision-138
updated_date: '2026-12-12T00:40:13Z'
id: decision-136
title: >-
  TASK-38 bands conversation length at 1-5, 6-9, 10-49 and 50+ messages, edges
  taken from the code
date: '2026-12-12T00:20:16Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
AC #1 breaks Sentinel's flags down by length band. Skewness returns 0 below 10 messages (detectors/sentinel.py DEFAULT_MIN_SIZE_OF_SCORES) and every committed threshold is above 0, so a skewness configuration cannot flag a chat under 10 messages. decision-81(4) leaves TASK-15's slices to TASK-15.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Bands 1-5, 6-9, 10-49 and 50+, with edges imported from the code: MIN_MESSAGES (6, the flagged slice's floor), skewness's floor (10) and PREFIX_CAP (50, the comparison subset's cap). The two short bands are labelled as unflaggable by construction. The bands stay local to sentinel_breakdown and are not a shared helper.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Every edge has a reason a reader can check in the code. Flag rates of 0 in the short bands are a property of skewness, not a finding, and the page says so. 150+ is not split out: very few chats reach PAN-2012's 150-message segment cap.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
1-9, 10-49, 50-149, 150: merges the two unflaggable bands and splits long chats, but the 150 band holds very few chats. Quantile bands: data-dependent edges that change between runs and carry no mechanism.
<!-- SECTION:ALTERNATIVES:END -->

