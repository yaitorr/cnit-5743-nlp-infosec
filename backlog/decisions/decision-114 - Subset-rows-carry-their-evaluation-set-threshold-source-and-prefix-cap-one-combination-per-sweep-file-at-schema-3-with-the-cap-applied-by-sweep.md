---
id: decision-114
title: >-
  Subset rows carry their evaluation set, threshold source and prefix cap, one
  combination per sweep file at schema 3, with the cap applied by sweep
date: '2026-12-10T03:14:49Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-78 item 4 has every Sentinel row say whether it is a full-split or a subset row; decision-79 item 3 adds that dimension, the threshold source and the realized sampling fractions once TASK-13 runs, by TASK-39. TASK-13 Track B writes d1's subset rows with the same code, so the two must agree. TASK-39 AC #3's check needs two more combinations: the subset at the full threshold, uncapped and capped. decision-101 keeps one row per (configuration, max_fpr, p_anchor, slice) cell in a file and expected a later dimension to join the key. The alignment review of the plan (2026-12-09) found that holding every combination in one file breaks that key and needs two curve lengths in one grid. Chosen by Yai on 2026-12-10, before any subset result.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Every SweepRow carries evaluation_set (full or subset), threshold_source (validation: all validation negatives, uncapped, decisions 72 and 75; subset-validation: the realized validation negatives capped at 50, decision-78) and prefix_cap (None or 50).
2. A sweep file holds one combination of the three; SweepFile refuses rows that mix them. Inside a file the cell key of decision-101 is unchanged, and the labels keep rows joined across files unambiguous.
3. SUBSET_GRID is GRID with max_messages 50 (same rates, anchors 15 and 90, slices).
4. sweep truncates every test conversation's scores to prefix_cap, and every validation negative's when the source is subset-validation, so no caller can forget the cap. It refuses a cap below MIN_MESSAGES, which would move conversations out of the flagged slice.
5. Subset rows carry the test population of each label in their slice; sampling fractions are derived from them and the row's counts, never stored. Meta carries each group's realized, unreadable and failed counts and a SHA-256 of its scored ids (ids_sha256 in grooming_eval.data.eval_subset: sorted ids, each followed by a NUL byte, UTF-8), so two detectors' files can be checked to share their conversations. Below the floor (decision-106 item 2) is derived from the realized counts, not stored.
6. Schema 3. Sentinel's committed sweep is migrated once by a pure JSON transform (full, validation, no cap, populations equal to its own counts), reading no data; read_sweep reads schema 3 only and names the migration for 2.
7. Population counts come from the committed results/pan2012_eval_subset_counts.json.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- Sentinel has two comparison-relevant files (full and subset), and TASK-39 AC #3 writes two more (steps 1 and 2); step 3 is the subset file.
- TASK-13 Track B writes d1's file with SUBSET_GRID, the same sampling description and ids_sha256.
- A reader joining files filters on the three labels as well as the cell.
- The anchor at 90 lies past the 50-message cap; it is kept so subset and full rows line up cell by cell.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- One file with every combination, the labels joining the cell key: one file per detector, but a per-cap grid and a key change for every reader.
- A bespoke format for the check: no reuse of sweep.
- Only evaluation_set, with source and cap implied: the check would need its own code.
- Storing sampling fractions: a field that can disagree with the counts.
- read_sweep reading schema 2 forever, or rerunning Sentinel's sweep from the private cache to migrate.
<!-- SECTION:ALTERNATIVES:END -->

