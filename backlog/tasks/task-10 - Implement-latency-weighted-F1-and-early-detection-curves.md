---
id: TASK-10
title: Implement latency-weighted F1 and early-detection curves
status: In Progress
assignee:
  - '@yaitorr'
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-07T10:41:07Z'
labels:
  - metrics
  - track-tech
milestone: m-1
dependencies:
  - TASK-3
references:
  - https://doi.org/10.18653/v1/2021.acl-long.386
documentation:
  - >-
    backlog/decisions/decision-51 -
    An-empty-positive-counts-as-a-miss-a-curve-refuses-an-empty-class-and-flag-positions-must-be-integers.md
  - docs/latency-metrics.md
  - >-
    backlog/decisions/decision-41 -
    Latency-weighted-F1-takes-the-penalty-constant-p-as-an-argument-defaulting-to-Vogts-ln3-89.md
  - >-
    backlog/decisions/decision-42 -
    Metrics-take-labels-and-first-flag-positions-only-never-records-or-datasets.md
  - >-
    backlog/decisions/decision-43 -
    Speed-is-undefined-without-true-positives-and-precision-recall-and-F1-are-0.0-when-their-denominator-is-0.md
  - >-
    backlog/decisions/decision-44 -
    The-threshold-at-a-fixed-false-positive-rate-is-the-lowest-that-stays-within-the-target-and-reports-the-rate-reached.md
  - >-
    backlog/decisions/decision-45 -
    The-detection-rate-curve-counts-every-positive-at-every-message-count.md
  - >-
    backlog/decisions/decision-46 -
    Metric-results-carry-counts-next-to-rates-and-flag_rate_by_k-is-public-for-single-group-rates.md
  - >-
    backlog/decisions/decision-47 -
    Assume-PANC-will-not-be-obtained-PAN-2012-is-the-evaluation-dataset.md
  - >-
    backlog/decisions/decision-48 -
    The-threshold-at-a-fixed-false-positive-rate-is-the-lowest-value-that-keeps-the-selection-rate-within-the-target.md
  - >-
    backlog/decisions/decision-49 -
    The-detection-rate-curves-range-is-a-required-argument-never-read-off-the-data.md
  - >-
    backlog/decisions/decision-50 -
    NaN-checks-on-scores-live-in-a-leaf-module-grooming_eval.scores-shared-by-the-harness-and-the-metrics.md
type: feature
ordinal: 10000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Latency-weighted F1 (Vogt et al., 2021) is the main metric because it discounts correct flags that arrive late; plain F1 would hide how early detection happens.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Latency-weighted F1 implemented with the penalty constant p (or anchor m) as an argument, defaulting to p = ln(3)/89, and tested against a hand-computed example (true positives warned at messages 1, 45, 90 with F1 = 0.8 give speed 0.7349 and F_latency 0.5879) plus edge cases: a single true positive at message 1 gives speed 1, and no true positives returns 0
- [x] #2 Detection-rate-versus-messages-seen curve at a fixed low false-positive rate (threshold fixed on negatives the detector was not built from, train or validation, never test; absolute message counts; false-positive rate reached at each k also reported)
- [x] #3 Metrics take scores, labels and message positions only, with no dataset dependency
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
Agent drives at Yai's direction (AGENTS.md, decision-8), in layers with a checkpoint after each.
1. Contract: src/grooming_eval/metrics/latency.py, pure Python. DEFAULT_P = ln(3)/89, p_from_anchor(m), latency_penalty(l, p), speed(latencies, p) (None if empty), latency_f1(labels, flagged_at, *, p) -> LatencyF1(tp, fp, fn, precision, recall, f1, speed, f_latency), threshold_at_fpr(negative_scores, max_fpr) -> OperatingPoint(threshold, fpr, n_flagged, n_negatives), flag_rate_by_k(flagged_at, max_messages) -> FlagRates, detection_curve(labels, flagged_at) -> DetectionCurve(positives, negatives). Checkpoint: walk through the penalty, speed and F_latency calculation together.
2. Tests: tests/test_latency_metrics.py (AC1 hand example and edges, tie handling at the threshold, curve properties, validation). Checkpoint: the hand example together.
3. Implementation until ruff, pytest and scripts/test_envs.py pass in A and B. Checkpoint.
4. docs/latency-metrics.md, Backlog decisions, adversarial reviewers, PR (ask before pushing).
Settled with Yai 2026-12-06: plain-value inputs; curve denominator is all positives; threshold is the lowest with train FPR <= target and reports the FPR reached; speed None without TPs; PANC assumed unavailable; counts reported with rates; flag_rate_by_k public. Formulas checked against Vogt et al. (2021) Sec. 3.1, 3.2.2, 5.1.

5. Revised after review (2026-12-07): latency_penalty and speed take p keyword-only; LatencyF1 adds tn; OperatingPoint(threshold, max_fpr, n_flagged, n_negatives) with fpr derived; threshold is the lowest in the equivalent range (decision-48); detection_curve requires max_messages (decision-49); nan_positions in grooming_eval.scores (decision-50).
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Decision (from the TASK-10 latency penalty options doc, 2026-11-24):
- Headline: latency-weighted F1 (Vogt et al., 2021), with p passed in as an argument. Default p = ln(3)/89 (penalty 0.5 at message 90) for comparability with Vogt; switch to the value derived from TASK-22's "how many messages in is early" (p = ln(3)/(m-1)) once it exists, and log the change. Report F1, speed and F_latency on the full split and on the flagged slice (at least 6 non-empty messages, two authors).
- Vogt anchor (checked against the paper, Sec. 5.1): they set p so the penalty is 0.5 when about 20 grooming messages have been exchanged, using ChatCoder2 message labels. In the median labelled CC2 chat that is message 90 (standard deviation about 200 messages), hence p = ln(3)/(90-1) = 0.0123. They rejected the conventional anchor at the median chat length (1,055 messages for their full-length chats) as far too late. Latency l counts all messages before the warning, from 1.
- Second deliverable: detection-rate curve at a false-positive rate fixed on train (acceptance criterion 2). Expect it to carry most of the earliness story on PAN-2012: p puts the penalty at 0.5 only at message 90, but half of positives have fewer than 6 non-empty messages, so every warning falls in the flat start of the penalty and F_latency cannot separate a message-1 warning from a message-5 one.
- Avoid anchoring p at the median positive length (m = 5): speed would measure segment length, not earliness. Skip ERDE: extra constants and no comparison with the eSPD papers.
- Limitation to state: PAN-2012 latency is within-segment (segments cut at 25-minute gaps, capped at 150 messages) and is not comparable to PANC speed. Vogt computes speed on full-length positive chats and F1 on segments; here both are within segments.

Policy input: TASK-22 recommends what counts as early (how many messages in) and candidate false-positive rates for the curve. Read it when setting p and the curve's operating point. This is a recommendation, not a dependency; TASK-10 does not wait on it.

Input from TASK-2 (see docs/pan2012-structure.md). Position unit is non-empty messages. Median conversation is 4 non-empty messages (positives: median 5, mean 33.5). Spike B gate 3 is zero flipped decisions, which the metric's median-based speed term makes hard to bound otherwise. Open: whether single-author conversations stay in the evaluation (changes both metrics).

2026-12-05 (agent, at Yai's direction, from TASK-9): the harness (grooming_eval.harness) gives ScoredConversation(id, split, label, has_multiple_authors, scores) records and first_flag(scores, threshold), which flags at score >= threshold. A helper that picks the threshold at a fixed false-positive rate must use the same >= rule and handle ties: many negatives score exactly 0.0 (Sentinel clips, and skewness is 0.0 below 10 messages), so the rate reachable just above a tied value can jump. Acceptance criteria unchanged.

2026-12-06 (agent, at Yai's direction): layers 1-3 done. src/grooming_eval/metrics/latency.py implements the contract; tests/test_latency_metrics.py has 64 tests (AC1 hand example 6 TPs at 1,1,45,45,90,90 + FN 1 + FP 2 at message 1 gives F1 0.8, speed 0.7349, F_latency 0.5879). ruff and pytest pass; scripts/test_envs.py passes in A and B (540 passed, 4 skipped: no PAN-2012 data in the worktree). One-off check, not in the suite: 10 deliberate bugs, 9 caught; the survivor (F_latency = F1 when speed is None) is equivalent, since F1 is 0 without true positives. Formulas checked against Vogt et al. (2021) Sec. 3.1, 3.2.2, 5.1.

2026-12-07 (agent, at Yai's direction): adversarial review (architectural, test quality, code), all findings fixed or answered.
Yai decided: threshold is the lowest value in the equivalent range (decision-48, supersedes decision-44); detection_curve max_messages required (decision-49); nan_positions moved to the leaf module grooming_eval.scores (decision-50); record-to-metrics glue belongs to TASK-11 (note added there).
Fixed: LatencyF1 gains tn (decision-39 n for every metric); OperatingPoint gains max_fpr, fpr derived; positions must be ints >= 1 (bools and floats refused), labels read by truth value; p keyword-only; shared _split_by_label; held-out wording (train or validation) per TASK-11 AC3; docs straight-line figure corrected to 0.2472 (was 0.25); docs claim about first_flag corrected; tests for exact k/n targets, near-misses, +inf at non-zero targets, NaN placement, label and position types, p checks with no catches, and the AC2 pipeline end to end. 81 tests; 20 deliberate bugs, 19 caught, the survivor equivalent.
Answered, not changed: Vogt's penalty form kept over tanh (checkable against the paper; no overflow for valid input); name speed kept for fidelity to Vogt; one module kept (the three pieces are AC1-AC3 and share validation); messages_seen stored for plotting; p not stored on LatencyF1 (a grid parameter the sweep row records); infinite thresholds documented, JSON encoding is TASK-11's format; generators out of contract (documented).

2026-12-07: follow-up created with Yai's OK: TASK-28 (whether first flags land on suspicious messages or early small talk), the brief item no task covered.

2026-12-07, AC wording: AC1's "no true positives returns 0" refers to F_latency, which is 0.0; speed itself is None then (decision-43). AC2 now reads "negatives the detector was not built from, train or validation, never test" instead of "fixed on train": Sentinel's index is built from train, so its threshold must come from validation (TASK-11). The code was unchanged; the docstring, design doc and decision-48 now say the same.

2026-12-07, first alignment-reviewer run (AGENTS.md, decision-38) on PR #26, plan and code against the brief. Findings, each verified, and what was decided with Yai:
- Three conventions (empty positive is a miss; a curve refuses an empty class; positions are integers) were cited to decision-43 but in no decision: recorded as they are in decision-51.
- "Threshold on train" contradicted Sentinel's case (index built from train): wording fixed in AC2, decision-48, the doc and the docstring.
- The 150-message cap was stated as a hard fact; 68 conversations exceed it: fixed in the doc and decisions 47 and 49.
- decision-47 (dropping PANC) is project-level: called out at the top of the PR for Yai and David.
- Out of TASK-10's scope, for a separate housekeeping PR after this one merges: the validation carve-out moves from TASK-17 (decision-2) to TASK-11; report on the full split and on the flagged slice (decided now: both); TASK-22's stale TASK-10 references; TASK-28's dependencies and coverage caveat; notes for TASK-11, TASK-14, TASK-15 and TASK-17.

2026-12-07: DoD #3 ticked as not applicable, at Yai's request: this task produces no figure, table or page; the curve is first rendered in TASK-11.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Added grooming_eval.metrics (src/grooming_eval/metrics/latency.py): latency-weighted F1 per Vogt et al. (2021) with p as an argument (default ln(3)/89, p_from_anchor for TASK-22), speed None without true positives, and LatencyF1 carrying tp, fp, fn, tn; threshold_at_fpr, the lowest threshold whose held-out false-positive rate stays within a target, reporting the rate reached; flag_rate_by_k and detection_curve over a range fixed by the caller. Inputs are labels and first-flag positions (scores only to choose a threshold); importing the metrics loads neither the harness nor the dataset layer (nan_positions moved to grooming_eval.scores).

Why: latency-weighted F1 is the headline metric; on PAN-2012 the detection-rate curve carries the earliness story, since most positives are too short for the penalty to separate early flags.

Verification: 81 tests in tests/test_latency_metrics.py, including the AC1 hand example (speed 0.7349, F_latency 0.5879) and an end-to-end AC2 pipeline test; ruff and pytest pass; scripts/test_envs.py passes in A and B; a one-off check of 20 deliberate bugs caught 19 (the survivor is equivalent). Design record: docs/latency-metrics.md; decisions 41-50 (44 superseded by 48).

Risks and follow-ups: speed is within PAN-2012 segments and not comparable with Vogt's full-chat speed (decision-47); the held-out FPR can exceed the train FPR; the record-to-metrics glue and the sweep format are TASK-11's. DoD #3: no figure or table is produced here (the curve is first rendered in TASK-11). DoD #5 is Yai's to attest. Code written by an agent at Yai's direction.
<!-- SECTION:FINAL_SUMMARY:END -->
