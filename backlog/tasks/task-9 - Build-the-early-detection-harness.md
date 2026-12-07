---
id: TASK-9
title: Build the early-detection harness
status: Done
assignee:
  - '@yaitorr'
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-05T21:33:35Z'
labels:
  - harness
  - metrics
  - track-tech
milestone: m-1
dependencies:
  - TASK-3
documentation:
  - >-
    backlog/decisions/decision-33 -
    Detectors-return-a-score-for-every-prefix-of-a-conversation-at-once-and-must-not-look-ahead.md
  - >-
    backlog/decisions/decision-34 -
    Sentinel-aggregates-over-every-message-so-far-and-every-message-position-counts.md
  - >-
    backlog/decisions/decision-35 -
    The-no-look-ahead-check-tolerates-Sentinels-batch-noise-up-to-gate-1as-limit-10-x-noise_floor.md
  - >-
    backlog/decisions/decision-36 -
    The-d1-wrapper-suggests-a-speaker-numbered-transcript-defaults-to-the-whole-prefix-with-an-optional-window-and-checks-state-length-before-any-model-call.md
  - docs/early-detection-harness.md
  - >-
    backlog/decisions/decision-37 -
    GROOMING_SHOW_CHAT-is-one-switch-read-only-through-grooming_eval.show_chat-and-governs-every-place-that-withholds-chat-text-by-default.md
type: feature
ordinal: 9000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The core question is how many messages into a conversation each detector first flags it. Sentinel scores a window of messages (its default aggregator returns 0.0 below 10 messages) while d1 reads the whole prefix, so the harness needs one detector interface evaluated at each prefix length.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 For each conversation, returns the first message index where the score crosses a threshold, or none
- [x] #2 One detector interface is used by both the Sentinel and d1 wrappers
- [x] #3 Sentinel's aggregator is configurable; the default skewness and top_k_mean (k=3) are both runnable
- [x] #4 Tested on synthetic conversations with known flag points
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
1. Contract: Detector Protocol (prefix_scores(messages) -> one score per prefix), ScoredConversation, score_conversations, first_flag (signatures and docstrings). Checkpoint.
2. Harness tests (CI): fake detectors with known flag points, Hypothesis properties, and a reusable prefix-consistency (no look-ahead) check that a look-ahead fake must fail. Quality reviewer. Checkpoint.
3. Harness implementation until the tests pass. Checkpoint.
4. Sentinel wrapper: scores each distinct text once, maps scores to every position, aggregates every prefix with a configurable aggregator (skewness default, top_k_mean k=3). Env A/B tests on synthetic cooking/weather conversations. Checkpoint.
5. d1 wrapper: questions, combine rule and prefix rendering are arguments; batched prefixes. Stub-model wiring test in CI, measured flag point in the d1 environment. Checkpoint.
6. Close-out: docs/early-detection-harness.md, decision records, architectural/quality/code reviewers, ruff, pytest, scripts/test_envs.py (A and B). PR drafted; push waits for the assignee.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-05: an agent (Claude) drives the implementation at Yai's direction (decision-8), in layers with a checkpoint after each. Settled with Yai before coding: Sentinel aggregates over every message so far (the same prefix d1 reads); the detector interface scores every prefix at once, with no look-ahead enforced by a prefix-consistency test. Proposed defaults, confirmed at checkpoints: every message counts (Sentinel's dedup by text is undone), a score equal to the threshold flags, detectors see messages only.

2026-12-05 (agent, at Yai's direction): layers 1-3 done. Contract in src/grooming_eval/detectors/base.py and src/grooming_eval/harness.py; harness tests in tests/test_harness.py, reusable behavioural checks in tests/detector_contract.py (no look-ahead, score direction) and fake detectors in tests/fakes.py. A quality-reviewer sub-agent found 4 wrong implementations passing the first draft (NaN matched by identity, NaN only checked last, infinity rejected, NaN threshold unchecked on empty scores); tests fixed. Seven hand-made mutants of the implementation (strict >, 0-based flag, missing NaN and length checks, Conversation passed to the detector, no float conversion) each fail at least one test.

2026-12-05 (agent, at Yai's direction): layer 4 (Sentinel wrapper) done. src/grooming_eval/detectors/sentinel.py; tests/test_sentinel_detector.py (stub-index wiring tests in CI; real-index tests on cooking/weather in A and B, both pass via scripts/test_envs.py); Sentinel test set-up shared in tests/sentinel_env.py. Known flag points: top_k_mean flags at the cooking message (3), skewness is 0.0 through message 9 and exactly 1/3 at 10; Sentinel's own aggregate of the same 12-message conversation (5 distinct texts) is 0.0. Correction made during the layer: min_score_to_consider=-inf alone does not give the log ratio (Sentinel's formula clips at zero too), so the wrapper also passes similarity_formula through; a test pins the trap. Batch noise in the look-ahead check: decision-35.

2026-12-05 (agent, at Yai's direction): layer 5 (d1 wrapper) done. src/grooming_eval/detectors/d1.py (questions, combine rule and render are arguments; prefixes batched through system_one_batch; transcript() renders 'Speaker k: text'); tests/test_d1_detector.py (stub-model wiring tests in CI; real d1 on CPU float32 in B); d1 test set-up shared in tests/d1_env.py. Measured before writing the tests (synthetic cooking/weather, question 'Is this conversation about cooking?'): d1 flips once cooking lines are at least as many as weather lines (scores below 0.01 before, above 0.96 after), and one cooking line among weather lines stays at 0.006: the answer judges the whole conversation, so a single on-topic message is diluted. Relevant to TASK-12/13. d1 truncates over-long states on the right (newest messages cut); not detected by the wrapper, TASK-13 should measure state lengths. Full suite: A 425 passed / 27 skipped, B 448 passed / 4 skipped (PAN data tests).

2026-12-05: Yai accepted decision-36 (d1 render, window, length check).

2026-12-05 (agent, at Yai's direction): close-out.
- Correction to the layer-5 note: d1's right-side truncation is now caught. D1Detector counts every state's tokens with d1's tokenizer and raises before any model call if one is over max_state_tokens (decision-36); an optional window bounds state length and cost.
- At Yai's direction: each wrapper exposes its expensive step on its own (SentinelDetector.message_scores, D1Detector.prefix_answers), with prefix_scores built on it, so a run can save raw results and re-aggregate later. ScoredConversation also carries split and has_multiple_authors (held-out threshold check, TASK-10 slices).
- GROOMING_SHOW_CHAT stays one switch (Yai, after weighing per-caller globs): decision-37; reasoning in docs/early-detection-harness.md.
- Run-scale points handed on as notes to TASK-11 (and TASK-13's token pre-flight), and the threshold-at-FPR tie rule to TASK-10; their acceptance criteria unchanged.
- Reviews: architectural, quality and code reviewer sub-agents; the last quality review found two tests whose data could not catch the bugs they named (answers given to the wrong prefix; label and has_multiple_authors swapped), both fixed.
- Verification: ruff check and format clean; scripts/test_envs.py A 450 passed / 30 skipped, B 476 passed / 4 skipped (PAN-2012 data not present).
- An agent (Claude) wrote this code at Yai's direction. Left for Yai to attest: DoD #5 (can explain the decisions without help); DoD #3 does not apply (no rendered output; the doc is markdown).

2026-12-05: DoD #3 ticked as not applicable at Yai's direction: TASK-9 produced no table, figure or page; docs/early-detection-harness.md is markdown read in the PR. Marked Done at Yai's direction before PR #23 merged.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Built the early-detection harness. A detector scores every prefix of a conversation at once (prefix_scores, decision-33); score_conversations streams ScoredConversation(id, split, label, has_multiple_authors, scores) and first_flag returns the first 1-based message index with score >= threshold, or None. Sentinel wrapper: every position counts, aggregated over every message so far, with skewness and top_k_mean (k=3) configurations (decision-34). d1 wrapper: questions, combine and render are arguments, with an optional window and a token-length check before any model call (decision-36). Both pass the same behaviour checks (no look-ahead, within batch noise per decision-35; higher means more suspicious). GROOMING_SHOW_CHAT is read only through grooming_eval.show_chat (decision-37). Verification: ruff clean; scripts/test_envs.py A 450 passed / 30 skipped, B 476 passed / 4 skipped; synthetic conversations only. Risks and follow-ups: real d1 tested on CPU float32 only; d1 dilutes a single on-topic message (TASK-12/13); run-scale points noted on TASK-11 and the threshold tie rule on TASK-10. Code written by an agent (Claude) at Yai's direction; PR #23.
<!-- SECTION:FINAL_SUMMARY:END -->
