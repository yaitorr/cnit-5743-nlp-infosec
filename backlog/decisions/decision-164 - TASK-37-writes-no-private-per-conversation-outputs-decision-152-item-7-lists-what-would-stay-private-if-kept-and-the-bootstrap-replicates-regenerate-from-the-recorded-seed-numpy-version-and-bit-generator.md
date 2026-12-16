---
id: decision-164
title: >-
  TASK-37 writes no private per-conversation outputs: decision-152 item 7 lists
  what would stay private if kept, and the bootstrap replicates regenerate from
  the recorded seed, numpy version and bit generator
date: '2026-12-15T17:17:51Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-152 item 7 lists, beside the committed results file, private outputs under results/private/: per-conversation paired flags and latencies, group assignments and bootstrap replicates. The implementation writes none of them. Yai settled on 2026-12-15 that the list says what stays private if kept, not what the task must write; this was recorded only in TASK-37's notes, and since it changes what an accepted decision appears to commit to, it is recorded here.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. comparison_uncertainty.py writes only the committed results file. No per-conversation paired flags or latencies, no group assignments and no bootstrap replicates are written, private or not.
2. The replicates are reproducible instead: the committed file records the seed, the number of rounds, the numpy version and the bit generator (decision-153 item 4), and the script rebuilds every input from the data and the caches.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- Nothing new under results/private/ to keep, share or delete. A reader who wants the replicates reruns the script in environment B (about a minute on PAN-2012).
- decision-152 item 7's private list is read as permission, not obligation.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Write the replicates and per-conversation flags to results/private/ as decision-152 item 7 lists: more private per-conversation files to handle, for nothing the seed does not already give.
<!-- SECTION:ALTERNATIVES:END -->

