---
id: decision-178
title: >-
  TASK-28's committed placement takes first marked lines from the loader checked
  against each run, withholds medians below MIN_N, and leaves Wilson intervals
  to the reader
date: '2026-12-16T02:27:31Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Layer 4 of TASK-28 writes results/first_flag_placement.json. The architectural review raised three questions settled by Yai on 2026-12-15: which source gives each conversation's first labelled suspicious message (the PAN-2012 loader, or the first_suspicious each run cached for TASK-28); whether to commit medians when few conversations are measured (d1 measures 21 at 5% and 3 at 1%, so its medians are one or two conversations' own positions); and whether the file stores Wilson intervals, as TASK-28's plan said, or the counts they are computed from.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. The loader is the source of each test conversation's first suspicious message, and the script refuses unless the first_suspicious each run cached (Sentinel's CachedConversation, d1's D1Record) equals it for every test conversation. d1_eval.FirstFlag and first_flags, built for TASK-28 but no longer used, are removed. 2. A committed row withholds both medians (null) when fewer than report.MIN_N (10) conversations are measured; the row checks this when built and when read, and the metric allows both medians withheld but not one. 3. The file stores counts; PlacementRow.share_rate and unforced_rate give report.Rate, whose Wilson interval and MIN_N greying readers compute, as the sweep files do.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
A run that saw other labels than the loader now stops the script instead of pairing flags with the wrong lines. The results page shows medians only where at least 10 conversations stand behind them, matching how shares are greyed; d1's rows show none. Intervals cannot disagree with Rate because they are not stored. The plan's step 3 is corrected to say so.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Take the run records as the source, or either source unchecked; commit every median (allowed by AGENTS.md, but the first marked line's position for one conversation is new in a committed file); store the Wilson intervals in the file (a second copy of a derived value).
<!-- SECTION:ALTERNATIVES:END -->

