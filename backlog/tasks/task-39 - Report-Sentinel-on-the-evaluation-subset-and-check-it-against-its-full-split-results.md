---
id: TASK-39
title: >-
  Report Sentinel on the evaluation subset and check it against its full-split
  results
status: In Progress
assignee:
  - '@yaitorr'
created_date: '2026-12-09T18:51:50Z'
updated_date: '2026-12-10T03:15:05Z'
due_date: '2026-12-14'
labels:
  - experiment
  - track-tech
milestone: m-3
dependencies:
  - TASK-13
  - TASK-35
documentation:
  - docs/evaluation-subset.md
  - >-
    backlog/decisions/decision-114 -
    Subset-rows-carry-their-evaluation-set-threshold-source-and-prefix-cap-one-combination-per-sweep-file-at-schema-3-with-the-cap-applied-by-sweep.md
  - >-
    backlog/decisions/decision-115 -
    Subset-precision-F1-latency-weighted-F1-and-reviews-are-prevalence-corrected-with-f-scored-over-population-and-raw-subset-precision-appears-only-labelled-uncorrected.md
priority: high
ordinal: 35000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The report's headline compares Sentinel with d1 on TASK-35's shared subset (decisions 77 and 78), so Sentinel needs comparison rows on the same realized conversations, capped at 50 messages, with its threshold taken from the same realized validation negatives as d1's. TASK-11 (Done) produced Sentinel's full-split rows only and left the subset rows until TASK-13 has realized its ids (decision-79); TASK-13's criteria cover d1 alone, so no task owned this. Sentinel's per-message log ratios are cached (TASK-11), so none of this reruns Sentinel. docs/evaluation-subset.md describes the sweep dimension, the prevalence correction and the three-step check. Raised by TASK-35's second alignment review on 2026-12-09; Yai chose a separate task over widening TASK-13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Sentinel rows on the realized subset (realized() over TASK-13's finished ids), prefixes capped at 50 messages, with one threshold per configuration and target rate chosen on the realized validation negatives capped at 50 and used unchanged for the full and flagged-slice rows (decisions 75 and 78), computed from TASK-11's score cache without rerunning Sentinel
- [ ] #2 The sweep format gains the full/subset dimension, the threshold source and each group's realized sampling fraction (decision-79), and subset rows report precision, F1, latency-weighted F1 and reviews per 1,000 with the prevalence correction in docs/evaluation-subset.md; raw subset precision never appears unlabelled
- [ ] #3 The three-step full-versus-subset check (sample uncapped at the full threshold, then capped, then at the subset threshold) is reported as aggregates; a step-1 gap larger than the subset's confidence intervals is investigated before any d1 test result is read
- [ ] #4 Tested on synthetic data; ruff check, pytest and scripts/test_envs.py pass
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Agent-driven at Yai's direction (Claude Code), in layers with a checkpoint after each: plan, contract, tests, implementation.

AC #2 first (TASK-13 Track B writes d1's subset rows with it), in its own PR into main before 2026-12-14:
1. grooming_eval.evaluation: SUBSET_GRID (GRID with max_messages 50, anchors 15 and 90); EvaluationSet (full, subset) and ThresholdSource (validation, subset-validation) on every row with prefix_cap; one combination per file, so decision-101's cell key is unchanged inside a file.
2. A sampling description for subset runs: test population per slice and label (from results/pan2012_eval_subset_counts.json), realized/unreadable/failed counts per group in meta, a SHA-256 of each group's scored ids (ids_sha256 in eval_subset, shared with Track B), below-floor derived from the realized counts.
3. Prevalence correction with f = scored / population: precision, F1 and latency-weighted F1 on every row are population estimates (identical on full rows); raw subset precision only under an uncorrected name; corrected first and second reviews per 1,000.
4. sweep applies the prefix cap itself (cap >= MIN_MESSAGES).
5. Schema 3; Sentinel's committed sweep migrated once by a pure JSON transform; read_sweep reads 3 only.
6. report.py count-based helpers raise on subset rows.
7. Docs: sweep-format.md, evaluation-subset.md. Re-export the notebook and look at it after the migration.

AC #1 and #3 (after TASK-13 stops, 2026-12-14): run_sentinel_pan2012.py subset and subset-check steps; the check is three sweep files (step 1 subset/validation/uncapped, step 2 capped, step 3 the subset sweep); step 1 needs tp and recall equal to the full rows when every positive is scored, FPR within Wilson; realized ids and record kinds read outside Track B's B5 gate.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Agent-driven: Claude Code writes the code at Yai's direction (2026-12-10); Yai chose the plan's recommended options (decision-114, decision-115). DoD #5 (can explain the decisions without help) remains Yai's to attest.
<!-- SECTION:NOTES:END -->
