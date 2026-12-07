---
updated_date: '2026-12-07T10:56:48Z'
id: decision-56
title: >-
  Results are reported on the full splits, single-author conversations included,
  and on the flagged slice
date: '2026-12-07T10:44:33Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
docs/pan2012-structure.md (2026-11-24) made the full splits primary and the flagged slice secondary but left open whether single-author conversations (12,773 train, 29,561 test) stay in. TASK-10's alignment review (2026-12-07) found no decision settled it. Yai decided, 2026-12-07.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Every reported PAN-2012 result (the runs in TASK-11, TASK-13 and TASK-18, and the analyses in TASK-15, TASK-17 and TASK-28) is given twice: on the full split, single-author conversations included, and on the flagged slice, conversations with at least 6 non-empty messages and at least two authors (the loader's flags, TASK-3). Nothing is removed from the corpus. The slice is a dimension of the sweep grid, fixed in advance (decision-39).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The full split is the realistic case, since a platform sees single-author and very short chats too; the slice is closer to VTPAN and PANC (Vogt et al., Sec. 3.3), so the gap between the two shows how much a result depends on that filtering. Sweep files double in rows. Vogt's PANC keeps exactly two authors; the slice keeps two or more, so it is close to, not the same as, his.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Full split only: hides how much results depend on short or single-author chats. Slice only: closer to the literature, but drops conversations a platform would see and inflates rates. Drop single-author conversations everywhere: a filter on test chosen after looking at the data.
<!-- SECTION:ALTERNATIVES:END -->

