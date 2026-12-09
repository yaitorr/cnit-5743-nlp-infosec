---
id: TASK-11
title: Run Sentinel on PAN-2012
status: Done
assignee:
  - '@yaitorr'
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-09T18:35:18Z'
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
  - >-
    backlog/decisions/decision-79 -
    Score-transforms-are-element-wise-a-sweep-over-a-slice-missing-a-class-raises-and-the-full-subset-dimension-enters-the-sweep-format-once-TASK-13-has-realized-its-ids.md
  - >-
    backlog/decisions/decision-80 -
    The-validation-carve-out-and-the-evaluation-subset-draw-with-one-salted-hash-rule-hash_order-a-carve-out-groups-key-is-its-smallest-conversation-id.md
  - >-
    backlog/decisions/decision-81 -
    Leakage-counts-short-chats-only-as-exact-repeats-the-near-threshold-tolerance-is-set-per-configuration-the-sweeps-meta-is-typed-and-a-cache-is-read-only-under-its-expected-provenance.md
  - >-
    backlog/decisions/decision-97 -
    For-clipped-Sentinel-scores-a-flag-counts-as-near-the-threshold-when-a-log-ratio-sits-within-tolerance-of-the-clipping-cut-off-or-when-one-is-above-the-cut-off-and-the-highest-score-is-within-tolerance-of-the-threshold.md
  - >-
    backlog/decisions/decision-98 -
    Run-utilities-shared-by-every-detector-live-in-the-package-by-concern-the-evaluation-split-in-data.splits-environment-pins-in-pins-the-sweep-loop-in-evaluation-and-Sentinels-index-inputs-and-sweep-inputs-in-sentinel_run.md
  - >-
    backlog/decisions/decision-101 -
    A-sweep-file-is-read-by-cell-through-SweepFile.row-and-SweepFile.curve-and-refuses-a-repeated-or-off-grid-cell-when-built-or-read.md
  - >-
    backlog/decisions/decision-102 -
    Report-figures-are-Altair-charts-in-grooming_eval.figures-git-keeps-each-figures-Vega-Lite-spec-and-the-Pages-workflow-renders-SVG-and-PNG-after-merge-and-publishes-them-with-the-results-site.md
  - >-
    backlog/decisions/decision-96 -
    TASK-11-encodes-on-the-fastest-device-the-machine-has-in-float32-and-records-which.md
  - >-
    backlog/decisions/decision-103 -
    The-carve-out-keeps-PAN-2012s-20200-chat-negative-author-group-whole-on-the-index-side-and-Sentinels-index-keeps-every-distinct-benign-text-about-24-1.md
  - >-
    backlog/decisions/decision-104 -
    The-results-page-uses-marimo-components-that-work-without-a-kernel-such-as-tabs-and-tables-and-still-no-control-whose-value-recomputes-other-cells.md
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
- [x] #1 Index built from the train split minus the validation carve-out (decision-72), with every index chat dropped that equals, contains or is contained in a test chat; chats shorter than the leakage minimum are compared only as exact repeats, which are counted and kept (decisions 73 and 81)
- [x] #2 Default skewness run and top_k_mean (k=3) sensitivity run reported separately
- [x] #3 Operating threshold set at a fixed low false-positive rate on validation negatives (author groups of train re-tagged Split.VALIDATION and left out of the index, decision-72), never on indexed train conversations or on test; the run asserts the split of every conversation it chooses the threshold on
- [x] #4 Aggregate results committed under results/; per-conversation scores only under results/private/
- [x] #5 Sweep grid (parameters and values) recorded in the task notes before the first run, with values fixed in advance rather than taken from observed scores, including the max_fpr values and p from TASK-22's recommendations (Vogt's default p alongside for comparison, decision-41), detection_curve's max_messages (decision-49), and the slice
- [x] #6 Aggregate metrics over that grid committed under results/, each with its n (denominator) and numerator, on the full test split (single-author conversations included) and on the flagged slice (decision-56), in a file format documented for TASK-13 and TASK-18 to reuse; a sweep file is read by cell and refuses a repeated or off-grid cell when built or read (decision-101)
- [x] #7 Default and top_k_mean results, read from the committed sweep, shown in notebooks/overview.py, with values over fewer than 10 conversations greyed out and labelled, and test-set exploration kept visibly apart from the reported operating point
- [x] #8 Validation carve-out helper (decision-72): re-tags a share of train chosen by a stable hash of each conversation's author group as Split.VALIDATION, tested to be deterministic and to share no conversation or author with the conversations the index is built from, for TASK-13, TASK-17 and TASK-18 to reuse; its share and stratification recorded as a decision before the first run
- [x] #9 notebooks/overview.py has a section per result-producing task (TASK-11, 13, 15, 16, 17, 18, 28, 29), shaped by their criteria and decisions, with readable placeholders for tasks not yet done
- [x] #10 The results page carries a short data section (headline counts from committed results/pan2012_structure.json and the sweep's carve-out and leakage counts) and, ahead of TASK-17, a review-cost section computed from the sweep at each target: first and second reviews per 1,000 test conversations (decision-92), first reviews where grooming is rare against decision-57's review budget, and grooming missed, each rate with its n and numerator
- [x] #11 The page's tables and charts use marimo's documented components and idioms, and the rendered page is inspected at desktop and at phone width (375 px)
- [x] #12 report/ is set up for TASK-34: grooming_eval.figures draws each report figure from committed results only (decision-39); scripts/build_figures.py writes its Vega-Lite spec, SVG and PNG; git keeps the specs, the figures CI workflow fails a pull request whose spec is stale, the Pages workflow publishes SVG and PNG after merge (decision-102), and report/README.md links and describes each figure
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 If code changed: ruff check and pytest pass
- [x] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [x] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [x] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [x] #5 Decisions and reasoning written down, and the owner can explain them without help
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

Added at Yai's direction during layer 5: a data section and a review-cost section on the page, the report/ figures pipeline (decision-102, Altair specs in git, renders published by Pages after merge) and the AGENTS.md marimo rule (AC #10 to #12). Layer 6 still to run: alignment re-review for drift, then the PR (ask before pushing).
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

2026-12-08 (agent, at Yai's direction, from TASK-35): decision-77 accepted (lands with TASK-35's PR). It fixes the subset the note above describes:
- Groups: every test positive, 7,300 test negatives, 7,300 validation negatives drawn from this task's carve-out (floor 3,650 per negative group); the same sampling rate inside and outside the decision-56 slice. Check from aggregate counts that the carve-out has at least 7,300 validation negatives.
- Order: per group, by the first 8 bytes (big-endian) of SHA-256(salt + NUL + conversation id), ties by id; salts and the ordering helper come from TASK-35 (src/grooming_eval/data/eval_subset.py), not from this task.
- Interleaving: the group furthest from its target goes next. A d1 run stops by clock or budget, so the realized subset is a prefix of that order, and Sentinel's subset rows use exactly the ids d1 realized. Subset rows therefore wait for TASK-13's run; the full-split run does not.
- Cap: subset rows score prefixes 1-50 only; a first flag after message 50 counts as not flagged.
- Prevalence: on subset rows, metrics driven by false positives (precision, F1, latency-F1, reviews per 1,000) scale FP by 1 / the realized sampling fraction, so the sweep format needs that fraction and the scaled values alongside the raw counts.
Still open in TASK-35: which threshold each comparison row uses (clarifying decisions 56 and 58).

2026-12-08 (agent, at Yai's direction, from TASK-35): decision-78 accepted (lands with TASK-35's PR). Subset rows get their own threshold per configuration and max_fpr, chosen on all realized validation negatives capped at 50 messages and applied to every slice (decision-75); full-split rows keep the whole carve-out's uncapped threshold (decision-72). Every Sentinel sweep row carries a full/subset label; when the label enters SweepRow is still Yai's call (recommendation: once TASK-13 has realized the ids).

2026-12-08, layers 2-3 (agent wrote the tests and implementation at Yai's direction): tests for every contract, revised after an adversarial quality review; implementation passes in the default environment and in A and B. Yai settled decision-79 (element-wise transforms; a slice missing a class raises; the full/subset label enters the sweep after TASK-13) and decision-80 (one hash rule, hash_order, shared with TASK-35's subset; carve-out SALT v2; a group's key is its smallest id). Code and architectural reviews applied: shared private_io.write_records/read_records/replacing (gzipped strict JSON lines, kind+schema+provenance header, atomic replace) for every per-conversation file, TASK-13's included; one is_private rule; infinite thresholds encoded in the sweep; IndexTexts and CarveOut redacted in pytest output; sweep refactored (slice membership hoisted, explicit metric fields). Open for Yai at the layer-3 checkpoint: the leakage check's cost on short chats (n_below_min_length), where near_tolerance lives (per grid vs per configuration), the sweep key's shape for TASK-18's two-stage cascade, slices as a sweep parameter for TASK-15, a typed sweep meta, cache provenance checks on read, and the blank-author rule in has_multiple_authors.

2026-12-08 (agent, at Yai's direction): Yai agreed to all seven layer-3 review recommendations, recorded as decision-81. It supersedes two points of the checkpoint-1 grid note above: near_tolerance is now a per-configuration sweep argument recorded in every row (not a Grid field), and the leakage check counts short chats only as exact repeats (n_short_equal). The cascade's row key (TASK-18) and TASK-15's slices are left to those tasks. PAN-2012 has no blank authors (0 of 2,952,959 messages).

2026-12-08, layer 4 (agent, at Yai's direction): aggregate counts before any scoring. Validation 8,995 negatives / 535 positives; index side 55,916 / 1,481; leakage drops 64 negative and 1 positive index chats, keeps 2,745 / 113 short exact repeats. One negative author group holds 20,200 chats and sits whole on the index side, so validation has 13.9% of train negatives. Yai decided (decision-82): keep the carve-out as is, and keep every distinct benign text in the index (neg_to_pos_ratio=None, about 24:1; seed 0 recorded). docs/sweep-format.md written for TASK-13 and TASK-18.

2026-12-09, device (decision-96): Yai decided the run uses the fastest device available, in float32; on this machine MPS. Real-data timings, environment A: index build 632 s on CPU, 311 s on MPS (about 3.9 GB peak); batched scoring of 1,373,679 distinct held-out texts extrapolates to about 0.6 h on CPU, 0.5 h on MPS (one conversation at a time: about 4.1 to 4.6 h). Largest batched-versus-one-at-a-time log-ratio difference on 20 validation chats: 4.3e-7 on MPS, within 10 x the MPS floor (2.4e-6). The review fixes moved settings, index build and load, configurations, the reported points and the sweep meta into grooming_eval.sentinel_run and the shared GRID into grooming_eval.evaluation (agent-written at Yai's direction).

2026-12-09, layer 4 run and checkpoint 4 (agent wrote the code at Yai's direction): the full score (MPS, env A; 111 min wall, 42 min of it encoding 1,373,679 distinct texts) and sweep ran; the sweep passes its checks (64 rows, 32 curves, 3,737 test positives per full-split row, full-split validation FPR at or below each target, no ids or text). Clipped scores tie at 0 for about 97% of validation negatives, so the 5% and 10% targets share a threshold just above 0 that reaches 3.07% on validation. At Yai's choice, near-threshold counts for clipped scores count cut-off crossings (decision-97): at that threshold clipped skewness's near count fell from 2,631 positives / 147,276 negatives to 61 / 585 on the full test split. Rows name their near rule (near_rule, sweep schema 2), at Yai's request. At Yai's choice the shared run utilities moved into the package by concern (decision-98): data.splits, pins, evaluation.sweep_all, and sentinel_run's index_inputs, cache_provenance and sweep_inputs; the committed sweep is unchanged by the move. Architectural, quality and code reviews applied. For TASK-18: sweep_inputs needs Sentinel's aggregators, so the d1-environment stage can read the cache but not rebuild Sentinel's per-configuration scores. Not re-run after the move: the score step (about 2 h); the synthetic end-to-end test covers it.

2026-12-09, layer 5 and scope (agent wrote the code at Yai's direction): Yai widened TASK-11 so the results page and the report can use its results now (AC #10 to #12 added, #6 extended).
- Lookup: sweep files are read by cell and refuse repeated or off-grid cells (decision-101); EARLY_ANCHOR and the skewness floor are seeded from source.
- Page, as evidence for the report (decision-39): a data section with headline counts, and a review-cost section computed from the sweep: first reviews (every flag), second reviews (every catch, before an NCMEC report, decision-92), first reviews where grooming is rare against decision-57's budget, and grooming missed. This covers part of TASK-17 AC #2 (reviews per N conversations and missed positives) at Sentinel's targets; TASK-17's own criteria are unchanged and are its assignee's to revise.
- Figures (decision-102): Altair charts in grooming_eval.figures, shown on the page at its width and built by scripts/build_figures.py as Vega-Lite spec, SVG and PNG. Git keeps the specs; the figures workflow checks them on pull requests; the Pages workflow renders and publishes SVG and PNG after merge. The review-cost figure is a trade-off curve, as Yai proposed. report/ is initialised for TASK-34, its draft format left to TASK-34.
- AGENTS.md: notebooks use marimo's documented components and idioms, a bespoke solution is justified where it is introduced, and pages are checked at desktop and phone width (Yai's rule).
- Environment B's lock records the root project's dependency groups, so it was relocked (metadata only, no version moved).

2026-12-09, wrap-up (agent, at Yai's direction). Evidence per acceptance criterion, for Yai to verify and tick; the agent ticks none.
- #1: the index side is train minus the carve-out; leakage dropped 64 negative and 1 positive index chats that equal, contain or are contained in a test chat (decision-73), and counts short chats only as exact repeats (decision-81). Counts are in the sweep meta; tests in tests/test_leakage.py.
- #2: every sweep row names its aggregator; the page reports skewness (the default) and top_k_mean k=3 (a sensitivity run) in separate rows and lines.
- #3: thresholds come from all validation negatives per configuration and target (decision-75); evaluation.selection_negatives raises on any record not tagged Split.VALIDATION. On the full split, validation FPR is at or below each target.
- #4: results/sentinel_pan2012_sweep.json is committed. The message-score cache is in results/private/ (git-ignored), and git status shows nothing under data/, artifacts/ or results/private/.
- #5: the grid was recorded in the 2026-12-08 checkpoint-1 note, before the 2026-12-09 run, and amended only by decision-81 (near_tolerance per configuration).
- #6: 64 rows and 32 curves, every rate with its n and numerator, on the full split and the flagged slice. Format in docs/sweep-format.md; read by cell, refusing repeated or off-grid cells (decision-101).
- #7: the page's TASK-11 section reads the sweep. Values over fewer than 10 conversations are greyed out and labelled, and test-set exploration sits in its own labelled section.
- #8: data/validation.carve_out (decisions 72, 80, 82) is tested to be deterministic, independent of input order, and to share no conversation or author with the index side.
- #9: the page has a section per result task (TASK-11, 13, 15, 16, 17, 18, 28), with placeholders for pending ones.
- #10: the data section and the review-cost section are on the page.
- #11: the page uses marimo components, and was inspected at desktop and 375 px.
- #12: report/README.md, grooming_eval.figures, scripts/build_figures.py, .github/workflows/figures.yml and the figures step in pages.yml (both publish on push to main), all tested in tests/test_figures.py.

Docs: docs/early-detection-harness.md and docs/spike-b-tolerances.md now say which score the threshold is chosen on (decision-74). Which score TASK-26's gates 2 and 3 compare is still TASK-26's criterion #1.

Checks on 2026-12-09: ruff check and ruff format clean; uv run --group notebooks pytest gives 828 passed, 105 skipped; scripts/test_envs.py passes A and B (920 passed; the figure tests skip there, as those environments lack Altair, and the figures workflow covers them). marimo check shows 3 formatting warnings, all present before this task's notebook edits.

Steps to reproduce (environment A, offline, fastest device, here MPS float32, decision-96):
- HF_HUB_OFFLINE=1 UV_PROJECT_ENVIRONMENT=.venv-sentinel uv run python scripts/run_sentinel_pan2012.py index, then probe, score and sweep (about 2 h, 42 min of it encoding).
- Settings: carve-out salt grooming-eval/validation/v2, share 0.2, leakage min_length 6, Sentinel top_k 5, every distinct benign text (neg_to_pos_ratio all), seed 0.
- Pins (in the sweep meta): Python 3.12.13, torch 2.15.0, sentence-transformers 3.4.1, transformers 4.57.6, numpy 1.26.4, encoder revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41, Sentinel commit 66c69854e806bd9f5c866379b6c75f3fcb4d2e6c.
- Figures: uv run --group notebooks python scripts/build_figures.py (add --check to compare specs only).
- Page: uv run --group notebooks marimo export html notebooks/overview.py -o site/index.html --no-include-code.

The agent wrote all of this task's code, tests and docs at Yai's direction (decision-8). Definition of Done #5 (the owner can explain the decisions without help) is Yai's to attest, as is every acceptance criterion. Still to do: layer 6 (alignment re-review for drift, then a PR into main, asking before pushing) and the brief edit proposed on 2026-12-08, which a team member approves in the PR (decision-55).

2026-12-09, alignment re-review before the PR (agent, at Yai's direction). Applied with Yai:
- This branch's decision-82 is renumbered decision-103 (content unchanged), because main's decision-82 (d1 question set) took the number first. Older notes here that cite decision-82 for the carve-out mean decision-103.
- decision-104 (agreed by Yai) replaces decision-76's "no marimo UI controls" clause: components that work without a kernel (tabs, tables) are allowed, controls that recompute cells are not.
- AC #1 reworded to match decisions 73 and 81: short chats that exactly repeat a test chat (2,745 negative and 113 positive) stay in the index and are counted. AC #9 adds TASK-29 (what is retained), and the page gets its placeholder.
- The 2026-12-05 note (choose the threshold on unclamped scores) is superseded by decision-74: the reported points use clipped scores, and unclipped scores are a sensitivity run.
- Yai approves decision-102 (the report figure pipeline for TASK-34) and the AGENTS.md marimo rule for the team. David has been told on his report PR, so no separate sign-off is sought.
- TASK-18's AC #1 now places the stage-1 hand-off in results/private/, not artifacts/, because it is per-conversation output.
- Finding for TASK-13 and the report, from the committed sweep (m=15 rows): thresholds do not transfer evenly from validation to test. Unclipped skewness reaches about twice its validation rate on test (full split: 2.0% vs 1.0%, 6.0% vs 2.5%, 11.0% vs 5.0%). On the flagged slice, clipped skewness at the 5% target reaches 18.0% on validation and 10.8% on test. Clipped scores run the 5% and 10% targets at about 3.1% on validation. decision-103 expected test's rate at or below the target; that holds for the other three configurations, not for unclipped skewness.
- Thresholds were chosen on MPS float32; TASK-26's gates compare on CPU float32, so TASK-26 needs a CPU rescore (docs/spike-b-tolerances.md says so).
Still open: whether the page's Wilson 95% intervals get a decision.

2026-12-09, closing (agent, at Yai's direction). PR #37 was merged into main as e528633. Its checks passed (check, figures, links), the publish-results workflow deployed the page, and the live site serves the TASK-29 placeholder and each figure's SVG, PNG and spec at /figures/. AC #1-#12 and DoD #1-#4 were ticked on the evidence in the 2026-12-09 wrap-up note, updated by the alignment re-review note. DoD #5 was ticked on Yai's attestation in chat that Yai can explain the decisions without help. The agent wrote the code; the decisions are Yai's.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Sentinel's first early-detection results on PAN-2012.
- Index and carve-out: the index is built from train minus a 20% author-group validation carve-out, with leaked chats dropped.
- Scoring: every held-out message is scored once into a private cache of log ratios. The sweep covers clipped and unclipped scores, skewness and top-3 mean, four target false-positive rates, two latency anchors, and the full split and the flagged slice (64 rows, 32 curves), committed with every n and numerator. Thresholds come only from validation negatives.
- Results page: the data, how-early, review-cost and exploration sections, plus placeholders for later tasks. Report figures are drawn by the same Altair code; git keeps their specs, CI checks them, and Pages publishes SVG and PNG after merge.
- Headline: clipped skewness at the 5% target catches 29.2% of grooming, at about 27 first reviews per 1,000 where grooming is rare, against a budget of 25.
- Risks: clipped scores tie at 0 for about 97% of validation negatives, so the 5% and 10% targets share one threshold (3.07% on validation), and those flags hinge on Sentinel's 0.1 cut-off (decision-97). The score step was not re-run after the decision-98 refactor; the committed sweep was unchanged, and a synthetic end-to-end test covers the score path.
- Follow-ups: TASK-26 picks which score its gates compare and needs a CPU rescore (thresholds were chosen on MPS); subset rows wait for TASK-13 (decisions 77, 78); TASK-38 breaks catches and misses down by verbatim overlap with the index; validation-to-test transfer of false-positive rates is uneven (in the notes).
- Merged into main (e528633); the results site and its figures are published.
<!-- SECTION:FINAL_SUMMARY:END -->
