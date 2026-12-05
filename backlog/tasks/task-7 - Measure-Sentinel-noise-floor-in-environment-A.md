---
id: TASK-7
title: Measure Sentinel noise floor in environment A
status: In Progress
assignee:
  - '@yaitorr'
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-05T12:04:55Z'
labels:
  - sentinel
  - boilerplate
  - track-tech
milestone: m-0
dependencies:
  - TASK-5
documentation:
  - docs/spike-b-tolerances.md
  - >-
    backlog/decisions/decision-22 -
    Spike-B-gates-1a-and-1b-compare-unclamped-scores-and-noise_floor-is-measured-on-CPU-float32.md
  - >-
    backlog/decisions/decision-23 -
    Spike-B-holds-every-condition-but-the-libraries-fixed-and-a-failed-gate-1a-is-attributed-by-token-ids-then-embeddings-then-scores.md
  - >-
    backlog/decisions/decision-24 -
    Spike-B-gates-1a-and-1b-compare-Sentinels-log-ratio-and-noise_floor-is-its-batch-size-noise-on-CPU-float32.md
type: task
ordinal: 7000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Spike B tolerances are defined as multiples of the numerical noise floor, so it must be measured first and recorded before any A-versus-B comparison.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 A fixed set of synthetic or benign texts is committed or generated deterministically
- [x] #2 The same index scores those texts at batch size 1 and 32; the maximum absolute difference of the compared quantity (Sentinel's log ratio, decision-24) is recorded as noise_floor in docs/spike-b-tolerances.md
- [x] #3 Result and date added to the decision log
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
1. Layer 1: contract and deterministic text generator (seeded, varied lengths, neutral cooking/weather fragments) + one-measurement record (device, dtype, batch sizes, max score diff, max embedding diff, clamped count).
2. Layer 2: tests (generator properties in the default env; env-A measurement test skipped elsewhere; mutation check that the batch size really varies).
3. Layer 3: measure in env A on CPU float32 (reference), MPS float32 (Sentinel default) and MPS float16 (extra); same index for batch 1 vs 32; write aggregates to results/sentinel_noise_floor.json; run twice.
4. Layer 4: record noise_floor and date in docs/spike-b-tolerances.md (Step 0 + decision log); Backlog decision on which config gates 1a; README command.
5. Layer 5: adversarial quality + code reviewers, ruff, pytest in both envs, rendered check, PR (ask before pushing).
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-04 (agent, at Yai's direction, from TASK-6): an observation about d1, not Sentinel, that bears on this method. Batched and single-call answers of d1 differ by up to 6.5e-3 (probability) on MPS float16 over 24 texts, and by 7e-6 on CPU float32. So a batch-size noise floor can depend heavily on the device and dtype. Record the device and dtype Sentinel runs on when measuring the 1 vs 32 batch-size difference, and expect the number not to transfer to another device. Sentinel itself has not been measured this way yet.

2026-12-04 (agent, at Yai's direction): Layer 1 written. make_texts(n, seed) and the neutral sentences moved to src/grooming_eval/synthetic_topics.py (decided with Yai: one source for tests, scripts and Spike B in env B; tests, docs and scripts/time_d1.py updated to import it). Token lengths of make_texts(200, seed) with the MiniLM tokenizer: 10 to 234 for seed 0, max 216 to 234 over seeds 0-19 (24 sentences reached 268 > 256, so the cap is 20). scripts/measure_sentinel_noise_floor.py holds the Measurement record and max_abs_difference; the model-touching code is Layer 3. Default env 197 passed, 28 skipped; smoke tests pass in env A (7) and env B (22 with time_d1).

Layer 2 (2026-12-04, agent, at Yai's direction): tests written before the measuring code. tests/test_synthetic_topics.py (14 tests plus 19 extra seeds of the uniqueness test): determinism, a golden SHA-256 of make_texts(200, 0) so environments A and B provably score the same texts, only sentences from the neutral pool, lengths spread 1..20 sentences, topics mixed, shuffled, error cases. Mutation checks on make_texts: no shuffle (2 tests fail), seed ignored (1), uniform length (6), duplicates allowed (11 of 20 seeds fail; with seed 0 alone the test passed by luck, so I widened it). tests/test_measure_sentinel_noise_floor.py: pure max_abs_difference tests (shape mismatch refused instead of broadcast, NaN not hidden, float16 inputs compared in float64) and 8 env-A tests, skipped outside env A and on machines without MPS: texts fit the encoder's 256 tokens, the encoder really sits on the requested device and dtype, the batch size really takes both values with the repeat control at the larger one, and sanity bounds on CPU float32. I added a field to Measurement, repeat_score_difference (the larger batch scored twice), so MPS run-to-run nondeterminism is not mistaken for batch-size noise. build_index and measure are stubs: the 8 env-A tests are red by design until Layer 3. Default env 238 passed, 37 skipped; env A 23 passed, 8 failed (NotImplementedError). Not yet reviewed by the quality reviewer (Layer 5). The CPU sanity bounds (1e-4 embeddings, 1e-3 scores) are guesses until Layer 3 measures them; TASK-6's first guess for MPS was too tight.

Layer 3 (2026-12-04, agent, at Yai's direction; macOS 27.0.0 arm64 Apple M4, torch 2.15.0, sentence-transformers 3.4.1, transformers 4.57.6, numpy 1.26.4, sentinel 2.0.0, encoder 1110a243, 200 texts, seed 0, batch 1 vs 32, index built once per config at batch 256): scripts/measure_sentinel_noise_floor.py implemented; results in results/sentinel_noise_floor.json (aggregates only). Max absolute score difference: CPU float32 3.0e-7, MPS float32 2.4e-7, MPS float16 (extra, a cast Sentinel never makes) 1.0e-4. Embedding differences 1.3e-7, 1.3e-7, 2.4e-4. Repeat control (same batch twice) exactly 0.0 in all three, so runs are bit-reproducible and the differences are batch-size effects; two full runs gave identical files. Findings that bear on Spike B: (1) 125 of 200 scores are clamped to exactly 0.0 (62.5%); they add nothing to the score difference. (2) The clamp is a hard threshold at 0.1, so a text within noise of it can jump by about 0.1 between batch sizes; none did here (0 flips), but the smallest margin was 4.6e-4 (float32) and 1.4e-4 (float16, against noise 1.0e-4: a near miss). Gate 1a as max |score diff| is therefore dominated by whether any text sits at the threshold, not by noise. (3) Seeds 0-5 give 1.2e-7 to 4.0e-7 (float32) and 4e-5 to 2e-4 (float16): the floor is good to a factor 2 to 5, not more. Sentinel caches its encoder by path (_model_cache), so build_index constructs its own encoder rather than casting the shared one. Errors found and fixed on the way: a margin test that could not fail (mutation survived, rewritten), a uniqueness test that passed by luck on one seed, a label "sentinel_default" that overstated CPU (renamed dtype_is_sentinels). Mutation checks on measure/build_index: batch size ignored (4 tests fail), flips not counted, unclamped=clamped, margin on clamped scores, repeat comparing the wrong runs, missing dtype cast: each caught. Default env 243 passed, 39 skipped; env A 262 passed, 20 skipped. CPU sanity bounds in the test set at 1e-5 (measured 1e-7).

Layer 4 (2026-12-05, agent, at Yai's direction): the project owner decided that Spike B gates 1a and 1b compare unclamped scores (Sentinel's 0.1 clamp is a cliff, 62.5% of the texts are clamped, and d1 does not clamp), and that noise_floor is measured on CPU float32 (decision 20's reference): noise_floor = 3.941e-7, so gate 1a is at most 3.94e-6. Recorded in docs/spike-b-tolerances.md (Step 0 result, gates, two decision log rows) and decision-22, linked from this task. The measurement script now reports the unclamped difference as noise_floor and keeps the clamped one as a diagnostic; no re-measurement was needed, because both columns were already in results/sentinel_noise_floor.json. README gained the command. Not changed: gates 2 and 3, whose operating threshold is chosen on A.

Correction (2026-12-05, agent): the seed range quoted in the Layer 3 note (1.2e-7 to 4.0e-7 on float32) is for the clamped scores. On the unclamped scores that define noise_floor, seeds 0 to 5 on CPU float32 give 3.1e-7 to 4.0e-7 (no flips), so the floor varies little with the texts. docs/spike-b-tolerances.md and decision-22 carry the corrected range.

Correction (2026-12-05, agent, at Yai's direction): the Layer 4 note and the first drafts of the tolerances doc, decision-22 and the script docstring gave "d1 does not clamp" as a reason for comparing unclamped scores. It does not bear on Spike B, which compares Sentinel in environment A with Sentinel in the single environment, so both sides run Sentinel's scorer and its clamp. The reason was removed from all of them. The decision stands on the other grounds: the clamp is a cliff that can make gate 1a fail from one text near 0.1, and 62.5% of scores tie at 0.0, which distorts a rank correlation.

Layer 5 (2026-12-05, agent, at Yai's direction): a quality reviewer and a code reviewer ran on the new tests and script (code and aggregates only). Findings and what was done. (1) Unclamped scores still tie: 94 of 200 texts are zeroed by Sentinel's own clip at log ratio <= 0, so decision 22 left gate 1b with ties and gate 1a blind to those texts (verified: 94 exact zeros, 31 in (0, 0.1), 125 returned zeros). At Yai's direction (option b, then both gates) the measurement now uses the log ratio, read out through calculate_rare_class_affinity(similarity_formula=...): noise_floor = 4.381e-7 on CPU float32 (MPS float32 2.405e-7, MPS float16 1.684e-4), seeds 0 to 5 gave 3.7e-7 to 4.9e-7; decision-24 supersedes decision-22. The earlier "unclamped" numbers (3.941e-7) and seed range (3.1e-7 to 4.0e-7) in the Layer 4 notes are withdrawn. (2) Tests: the repeat control, the batch-size-1 fields, strict "<" at the threshold, and flips at zero were not pinned (mutations survived); added a fake with controllable repeat drift and call order, and cases for each. Ten mutations of the script, now all caught, plus a constant-topic-share mutation of the generator (which first survived a min/max test and is caught by a spread test). New env-A tests: float16 noise must be nonzero, score() equals Sentinel's own scoring path, returned scores equal the log ratio clipped and cut, log ratios distinct. (3) Script: encoder loaded through Sentinel's own get_sentence_transformer_and_scaling_fn(use_cache=False) (keeps scale_fn, avoids the shared cache), absolute encoder path, top-level noise_floor and torch_threads in the JSON, date removed so reruns are identical, skipped configs listed, allow_nan=False, --seed flag, n_clamped replaced by n_zero_scores. Not done: an env var that turns the env-A skips into failures in CI (11 tests never run there). Default env 250 passed, 42 skipped; env A 272 passed, 20 skipped.

2026-12-05 (agent): AC 2 reworded at Yai's request, from "maximum absolute score difference" to the maximum absolute difference of the compared quantity (the log ratio, decision-24), because decision-24 changed what is compared. DoD 5 ("the owner can explain them without help") was ticked by the agent only because Yai, the task's assignee, instructed it in chat after the layer checkpoints and said they had no further questions; it is Yai's attestation, not an agent's. The code was written by an agent (Claude) at Yai's direction, in layers with checkpoints.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Measured Sentinel's batch-size noise floor in environment A: noise_floor = 4.381e-7 (maximum absolute difference of the log ratio, batch size 1 vs 32, CPU float32, 200 neutral synthetic texts, seed 0), so Spike B gate 1a is at most 4.38e-6. Recorded in docs/spike-b-tolerances.md (Step 0 result, gates, comparison conditions, how a failure is read, decision log) with the full run in results/sentinel_noise_floor.json (aggregates only).

Why the log ratio and not the returned score: Sentinel zeroes every score whose log ratio is at most zero and every score below 0.1, so 125 of 200 texts return exactly 0.0 and a rank correlation would tie them, and the 0.1 cut-off is a cliff. Decision-24 (supersedes decision-22) has gates 1a and 1b use the log ratio; decision-23 fixes the comparison conditions and the order in which a gate 1a failure is read (token ids, embeddings, log ratios).

Code: make_texts and the neutral sentences moved to src/grooming_eval/synthetic_topics.py (a golden SHA-256 pins the texts across environments); scripts/measure_sentinel_noise_floor.py; tests/test_synthetic_topics.py and tests/test_measure_sentinel_noise_floor.py; tests/expected_env.py, which adds GROOMING_REQUIRE_SENTINEL=1 so that on a machine meant to have environment A a missing package or encoder fails instead of skipping (the Sentinel smoke test uses it too; CI sets nothing and behaves as before). Verification: ruff clean; default env 258 passed, 42 skipped; environment A 280 passed, 20 skipped, and 47 of 47 Sentinel-related tests pass with the switch on; eleven mutations of the script and generator and four of the switch helper, all caught; two full runs gave identical JSON. Reviewed by quality and code reviewer sub-agents (code and aggregates only).

Limits and follow-ups: one machine (Apple M4) and 200 texts; MPS rows run only the encoder on MPS; the 4.38e-6 limit is tight, and the attention-kernel and thread-count effects in A are not measured; CI still skips the environment-A tests, since it has no Sentinel; the four call sites of the switch are verified by running both ways, not by an automated test; tests/test_d1_smoke.py keeps its own copy of skip_or_fail (could use tests/expected_env.py, a TASK-6 file) and tests/test_fetch_d1.py still skips plainly; which score the operating threshold is chosen on is open (TASK-11) and gates 2 and 3 depend on it. Written by an agent at Yai's direction; DoD 5 was ticked on Yai's instruction in chat.
<!-- SECTION:FINAL_SUMMARY:END -->
