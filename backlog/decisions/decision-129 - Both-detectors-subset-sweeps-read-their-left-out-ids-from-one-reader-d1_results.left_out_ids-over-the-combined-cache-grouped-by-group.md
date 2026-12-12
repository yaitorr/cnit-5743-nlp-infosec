---
id: decision-129
title: >-
  Both detectors' subset sweeps read their left-out ids from one reader,
  d1_results.left_out_ids over the combined cache, grouped by group
date: '2026-12-10T12:06:06Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-122 has the two detectors' sweeps share one private list of left-out conversations. TASK-39 and TASK-13 Track B each planned a reader for it: left_out_ids (grouped, from the combined cache) and d1_eval.excluded_ids (not grouped, from records). Two readers could disagree.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
d1_results.left_out_ids(cache, *, expect) returns each group's (unreadable, failed) ids from the combined PAN-2012 cache, keeping no answer, with errors that give counts and never ids. TASK-39's Sentinel sweeps and Track B's d1 sweep both call it. Track B drops d1_eval.excluded_ids; d1_eval.left_out stays as counts for the report.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
One function produces the one list, so the two sweeps leave out the same ids by construction; the committed files can only show the counts agree (decision-122). Sentinel's script reads no d1 answer to get a status.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Each sweep reads statuses its own way (two readers to keep in step). Sentinel's script reads read_combined and drops the answers (d1's record format and answers pass through Sentinel code).
<!-- SECTION:ALTERNATIVES:END -->

