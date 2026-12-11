---
updated_date: '2026-12-10T10:49:30Z'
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
1. Every SweepRow and SweepCurve carries an Evaluation: evaluation_set (full-split or subset; not "full", which is already a slice), threshold_source (validation: all validation negatives, uncapped, decisions 72 and 75; subset-validation: the realized validation negatives capped at 50, decision-78) and prefix_cap (None or 50). Only four combinations exist, each named: FULL_SPLIT, COMPARISON (decision-78's rows), CHECK_SAMPLE and CHECK_CAP (steps 1 and 2 of TASK-39's check).
2. A sweep file holds one combination; SweepFile refuses rows that mix them. Inside a file the cell key of decision-101 is unchanged, and the labels keep rows joined across files unambiguous.
3. SUBSET_GRID is GRID with max_messages 50 (same rates, anchors 15 and 90, slices). GRIDS pins each combination to its grid: capped ones to SUBSET_GRID, uncapped ones to GRID.
4. sweep truncates every test conversation's scores to prefix_cap, and every validation negative's when the source is subset-validation, so no caller can forget the cap. Slice membership does not change: has_multiple_authors stays the whole conversation's, and a cap of 50 is above MIN_MESSAGES.
5. Subset rows carry the test population of each label in their slice; sampling fractions are derived from them and the row's counts, never stored. A subset file carries a top-level sampling (not meta: SweepFile's own checks use it, so it is part of the result, not provenance) with each slice's population and each group's population, realized, unreadable and failed counts and a SHA-256 of its scored ids (ids_sha256 in grooming_eval.data.eval_subset: ids sorted by code point, each followed by a NUL byte, UTF-8). Every run builds it with evaluation.subset_sampling, so two detectors' files describe one sample the same way. sweep checks its records against the hashes; SweepFile checks every row's counts against the sampling when built and when read. Below the floor (decision-106 item 2) is a property of the file, derived from the realized counts, not stored on rows.
6. Schema 3. Sentinel's committed sweep is migrated once from its JSON alone (full-split, validation, no cap, populations equal to its own counts), reading no data, and written through write_sweep; read_sweep reads schema 3 only and names the migration for 2.
7. Population counts come from the committed results/pan2012_eval_subset_counts.json.
Items 1, 3, 4 and 5 were refined on 2026-12-10 after the contract's architectural review, before merge; Yai agreed to the full-split value the same day.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- Sentinel has two comparison-relevant files (full and subset), and TASK-39 AC #3 writes two more (steps 1 and 2); step 3 is the subset file.
- TASK-13 Track B writes d1's file with SUBSET_GRID, the same sampling description and ids_sha256.
- A reader joining files filters on the three labels as well as the cell.
- The anchor at 90 lies past the 50-message cap; it is kept so subset and full rows line up cell by cell.
- Item 5's hash of the scored ids was replaced on 2026-12-10, before merge, by decision-122: the file hashes the realized ids, and the left-out ids stay private.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- One file with every combination, the labels joining the cell key: one file per detector, but a per-cap grid and a key change for every reader.
- A bespoke format for the check: no reuse of sweep.
- Only evaluation_set, with source and cap implied: the check would need its own code.
- Storing sampling fractions: a field that can disagree with the counts.
- read_sweep reading schema 2 forever, or rerunning Sentinel's sweep from the private cache to migrate.
<!-- SECTION:ALTERNATIVES:END -->

