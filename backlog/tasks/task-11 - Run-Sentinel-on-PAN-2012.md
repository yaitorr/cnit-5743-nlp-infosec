---
id: TASK-11
title: Run Sentinel on PAN-2012
status: In Progress
assignee:
  - '@yaitorr'
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-08T16:01:15Z'
labels:
  - sentinel
  - experiment
  - track-tech
milestone: m-1
dependencies:
  - TASK-5
  - TASK-9
  - TASK-10
  - TASK-22
documentation:
  - >-
    backlog/decisions/decision-39 -
    The-results-notebook-is-one-static-page-of-experiment-results-read-from-committed-aggregates-and-the-report-carries-the-narrative.md
  - >-
    backlog/decisions/decision-71 -
    Sentinels-PAN-2012-index-holds-train-predators-messages-on-the-harmful-side-and-sampled-messages-of-negative-train-chats-on-the-benign-side.md
  - >-
    backlog/decisions/decision-72 -
    Train-test-separation-is-structural-the-validation-carve-out-takes-20-of-trains-author-groups-stratified-by-label-and-every-detectors-threshold-comes-from-it.md
  - >-
    backlog/decisions/decision-73 -
    Index-side-chats-that-equal-contain-or-are-contained-in-a-test-chat-are-dropped-verbatim-message-overlap-is-only-counted.md
  - >-
    backlog/decisions/decision-74 -
    Sentinels-headline-PAN-2012-results-use-its-clipped-scores-with-unclipped-log-ratios-as-a-sensitivity-run-both-derived-from-one-cache-of-per-message-log-ratios.md
  - >-
    backlog/decisions/decision-75 -
    One-operating-threshold-per-detector-configuration-and-target-rate-chosen-on-all-validation-negatives-applies-to-the-full-split-and-the-flagged-slice-alike.md
  - >-
    backlog/decisions/decision-76 -
    TASK-11s-sweep-grid-file-formats-environment-and-notebook-are-fixed-before-the-first-run.md
priority: high
type: task
ordinal: 11000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
First early-detection results for index matching. The default aggregator has a 10-message floor, so a floor-free sensitivity run keeps a latency gap against d1 from being blamed on that artifact.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Index built from the train split minus the validation carve-out (decision-72), with no test conversation or near-duplicate in it
- [ ] #2 Default skewness run and top_k_mean (k=3) sensitivity run reported separately
- [ ] #3 Operating threshold set at a fixed low false-positive rate on validation negatives (author groups of train re-tagged Split.VALIDATION and left out of the index, decision-72), never on indexed train conversations or on test; the run asserts the split of every conversation it chooses the threshold on
- [ ] #4 Aggregate results committed under results/; per-conversation scores only under results/private/
- [ ] #5 Sweep grid (parameters and values) recorded in the task notes before the first run, with values fixed in advance rather than taken from observed scores, including the max_fpr values and p from TASK-22's recommendations (Vogt's default p alongside for comparison, decision-41), detection_curve's max_messages (decision-49), and the slice
- [ ] #6 Aggregate metrics over that grid committed under results/, each with its n (denominator) and numerator, on the full test split (single-author conversations included) and on the flagged slice (decision-56), in a file format documented for TASK-13 and TASK-18 to reuse
- [ ] #7 Default and top_k_mean results, read from the committed sweep, shown in notebooks/overview.py, with values over fewer than 10 conversations greyed out and labelled, and test-set exploration kept visibly apart from the reported operating point
- [ ] #8 Validation carve-out helper (decision-72): re-tags a share of train chosen by a stable hash of each conversation's author group as Split.VALIDATION, tested to be deterministic and to share no conversation or author with the conversations the index is built from, for TASK-13, TASK-17 and TASK-18 to reuse; its share and stratification recorded as a decision before the first run
- [ ] #9 notebooks/overview.py has a section per result-producing task (TASK-11, 13, 15, 16, 17, 18, 28), shaped by their criteria and decisions, with readable placeholders for tasks not yet done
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
Agent-driven at Yai's direction (decision-8), in layers with a checkpoint after each. Full plan agreed 2026-12-08.

Settled (decisions 71-75): index = train predators' messages vs sampled negative-chat messages; carve-out = 20% of author groups, stratified by label; leakage = drop index chats equal to / containing / contained in a test chat, count verbatim message overlap only; scores = cache per-message log ratios, clipped (Sentinel as shipped) headline, unclipped sensitivity; one threshold per configuration from all validation negatives, applied to full split and slice.

0. Branch, claim, decisions 71-75 (done).
1. Contract: data/validation.py carve_out; Pan2012.predators(TRAIN); data/leakage.py leakage; private_io.py private_path; sentinel_run.py index_texts, cache, scored; detectors/sentinel.py log_ratio + clipping; evaluation.py in_flagged_slice, flag_positions, selection_negatives (asserts Split.VALIDATION), sweep; cache format. Checkpoint 1: sweep grid, sweep format, private cache, env A, static notebook.
1b. Notebook skeleton (AC #9): a section per result task, placeholders for pending ones; feeds the sweep format.
2. Tests on synthetic data; quality reviewer.
3. Implementation; architectural and code reviewers; scripts/test_envs.py.
4. scripts/run_sentinel_pan2012.py: score (carve-out, leakage, index to artifacts/, timing probe on hash-sampled validation chats, cache to results/private/) and sweep (thresholds, latency F1, curves, near-threshold counts, committed JSON). Checkpoint 4: aggregates only.
5. Fill TASK-11's notebook section; export and inspect the rendered page.
6. Alignment re-review for drift; notes; PR (ask before pushing).
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-05 (agent, at Yai's direction, from TASK-7): choose the operating threshold on Sentinel's unclamped scores (min_score_to_consider=-inf). Sentinel zeroes every score below 0.1, so a threshold below 0.1 cannot be expressed on the returned scores, and Spike B gates 1a, 1b, 2 and 3 are defined on unclamped scores (decision-22, docs/spike-b-tolerances.md).

2026-12-06 (agent, at Yai's direction): acceptance criteria #5 to #7 added to carry out decision-39 (the results notebook reads committed sweeps; static export).

2026-12-07 (from TASK-10, agreed with Yai): TASK-10's metrics take plain values (decision-42), so this task, as the first run, owns the glue from ScoredConversation records to them, for TASK-13, 15, 17 and 18 to reuse: labels and first-flag positions at a threshold (first_flag), the negatives' score sequences from a held-out split for threshold_at_fpr (train or validation, never test), and the flagged slice (at least 6 non-empty messages, at least two authors). Fix detection_curve's max_messages in the sweep grid (decision-49). Sweep rows can take every n and numerator from LatencyF1 (tp, fp, fn, tn), OperatingPoint (n_flagged, n_negatives, max_fpr) and FlagRates (n_flagged, n_total); rates are properties, so dataclasses.asdict keeps only the counts.

2026-12-07, clarification to the note above: only OperatingPoint.fpr and FlagRates.rate are properties; LatencyF1 stores precision, recall, f1, speed and f_latency as fields, so asdict keeps them.

2026-12-07 (from TASK-10's alignment review, agreed with Yai): the threshold now comes from validation, not train (acceptance criterion #3, decision-58), so 'train or validation' in the 2026-12-07 note above reads as validation for Sentinel. The validation carve-out helper moved here from TASK-17 (#8). Each sweep row should carry OperatingPoint.max_fpr, so the grid value travels with its result; fpr and FlagRates.rate are properties, so write them explicitly if the file should carry rates, while LatencyF1's values are fields and asdict keeps them. 'Reviews per N' (TASK-17) counts PAN-2012 segments, not whole chats.

2026-12-08 (agent, at Yai's direction): plan agreed and decisions 71-75 recorded. decision-72 supersedes decision-58 (carve-out by author group); AC #1, #3 and #8 updated to cite it. AC #9 added at Yai's request: the notebook skeleton with placeholders. A separate task for a d1-affordable evaluation subset runs in its own session; TASK-11 does not wait for it. Proposed brief edit (decision-55, for approval in this task's PR review): in 'Early detection', replace 'at a fixed low false-positive rate' with 'at a threshold fixed on held-out training data for a target false-positive rate (5% preferred; 2.5%, 10% and 1% alongside), reporting the rate it reaches on test'.

2026-12-08, checkpoint 1 (agent, at Yai's direction). Sweep grid, recorded before the first run (AC #5; decision-76):
- score: clipped (headline, Sentinel as shipped), unclipped (sensitivity) (decision-74)
- aggregator: skewness (default), top_k_mean k=3 (sensitivity)
- max_fpr: 0.01 (comparison only), 0.025, 0.05 (preferred), 0.10 (decision-54)
- latency anchor m: 15 (p = ln3/14, decision-53), 90 (Vogt's p = ln3/89, decision-41)
- slice: full, flagged (>= 6 non-empty messages and >= 2 authors, decision-56)
- detection_curve max_messages: 150 (decision-49)
- Sentinel top_k: 5; near_tolerance: 10 x noise_floor (decision-35)
- leakage min_length: 6 (decision-73); index sides deduplicated (decision-71)
Still to fix from aggregate counts before scoring: neg_to_pos_ratio and seed. Contract reviewed by an architectural reviewer; findings applied (ids kept out of committed types, clipping rule corrected, sweep file type and private-path gate added).

2026-12-08 (agent, at Yai's direction, from TASK-35): TASK-35 fixes a shared evaluation subset of test (every positive, negatives in a stable hash order, prefixes capped at 50 messages) that d1 is scored on. For the paired comparison, the sweep adds an evaluation-set dimension: full (as now) and subset, where subset rows read the cached per-conversation Sentinel scores, ignore flags after message 50, and take the threshold from the same validation-negative sample d1 uses. Full-split rows keep the threshold from the whole carve-out. TASK-35's doc describes the dimension; this note asks for nothing to change in the full-split run.
<!-- SECTION:NOTES:END -->
