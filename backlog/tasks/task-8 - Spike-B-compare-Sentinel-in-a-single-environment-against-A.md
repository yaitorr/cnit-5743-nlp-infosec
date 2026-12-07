---
id: TASK-8
title: 'Spike B: compare Sentinel in a single environment against A'
status: Done
assignee:
  - '@yaitorr'
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-05T19:48:28Z'
labels:
  - sentinel
  - d1
  - boilerplate
  - track-tech
milestone: m-0
dependencies:
  - TASK-7
  - TASK-6
  - TASK-2
documentation:
  - docs/spike-b-tolerances.md
  - >-
    backlog/decisions/decision-29 -
    Spike-Bs-single-environment-is-a-separate-uv-project-d1s-locked-stack-plus-Sentinel-with-the-newest-sentence-transformers.md
  - >-
    backlog/decisions/decision-30 -
    Spike-Bs-single-environment-pins-only-what-can-change-Sentinels-numbers-d1s-smoke-tests-also-run-in-it.md
  - >-
    backlog/decisions/decision-31 -
    Spike-B-adopts-the-single-environment-provisionally-gates-1a-and-1b-pass-with-A-and-B-identical-pending-gates-2-and-3-in-TASK-26.md
  - >-
    backlog/decisions/decision-32 -
    Work-continues-in-environment-B-A-stays-the-reference-and-the-suite-must-pass-in-both-until-TASK-26.md
type: spike
ordinal: 8000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
One environment would simplify the harness but overrides Sentinel's tested dependency pins. The decision needs evidence against thresholds that were fixed before running.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 A single environment with sentence-transformers>=4 and transformers>=5.15 exists without modifying the locked sentinel and d1 extras
- [x] #2 Sentinel's test suite run in that environment; failures listed
- [x] #3 Gates 1a and 1b in docs/spike-b-tolerances.md evaluated and recorded; gates 2 and 3 handed to TASK-26
- [x] #4 Decision recorded in the decision log: if gate 1a or 1b fails, keep A and d1 separate (final, and TASK-26 is archived); if both pass, adopt the single environment provisionally, pending TASK-26
- [x] #5 d1's smoke tests (GROOMING_REQUIRE_D1=1) run in that environment; failures listed
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 If code changed: ruff check and pytest pass
- [x] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [x] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [x] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [x] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-04 (agent, at Yai's direction, from TASK-6): follow-up once this spike is decided. scripts/fetch_encoder.py (huggingface_hub<1, environment A) and scripts/fetch_d1.py (huggingface_hub>=1, environment B) share their download and pin-check code in scripts/_hf_pin.py, but their PEP 723 pins differ because each check() loads a different model stack. If the single environment is adopted, the pins can be unified and the two scripts merged into one with a model registry; if A and d1 stay separate, nothing changes. Deliberately not done in TASK-6, so the refactor does not pre-empt this decision.

2026-12-04 (agent, at Yai's direction, from TASK-6): d1 loads only on transformers 5.x. In environment A (transformers 4.57.6) the weights load but the tokenizer fails with "Tokenizer class TokenizersBackend does not exist or is not currently imported", so d1 cannot run there. The single environment for this spike therefore has to be built from d1's side, adding Sentinel's sentence-transformers>=4 to d1's stack (AC 1), not the other way round. This confirms the constraint behind the spike; it is not evidence for or against adopting the single environment.

2026-12-05 (agent, at Yai's direction, from TASK-7): conditions and comparison order are fixed in docs/spike-b-tolerances.md (sections Comparison conditions and Reading a failure of gate 1a) and decision-23. Before comparing: record torch, numpy, device, dtype, encoder snapshot, text hash, batch size and thread count for A and B; the comparison reports token ids, then embeddings, then scores; gates 1a and 1b use unclamped scores (decision-22), noise_floor = 3.941e-7 on CPU float32.

Correction (2026-12-05, agent, at Yai's direction, from TASK-7): gates 1a and 1b compare the log ratio, not unclamped scores, and noise_floor = 4.381e-7 on CPU float32 (limit 4.38e-6); see decision-24 and docs/spike-b-tolerances.md. Read the log ratio out in both environments with calculate_rare_class_affinity(similarity_formula=<third value of sentinel.score_formulae.contrastive_components>, min_score_to_consider=-inf), as scripts/measure_sentinel_noise_floor.py does. The comparison levels are token ids, then embeddings, then log ratios. This replaces the line above that says gates 1a and 1b use unclamped scores (decision-22) and the 3.941e-7 floor.

2026-12-05 (agent, at Yai's direction): scope split. Gates 2 and 3 need the operating threshold chosen on A and a full PAN-2012 test scoring, which TASK-11 produces (through TASK-9 and TASK-10). So TASK-8 now evaluates gates 1a and 1b and runs the test suite, and closes with a decision that is final if either gate fails and provisional if both pass; TASK-26 (depends on TASK-8 and TASK-11) evaluates gates 2 and 3 and confirms or reverses it. AC 3 and AC 4 reworded accordingly. Environment design agreed with Yai: a separate uv project in envs/spike-b/ with its own lock (root uv.lock untouched, so AC 1 is checkable by diff); transformers pinned to .venv-d1's lock (5.23.0) so B is d1's environment plus Sentinel; sentence-transformers floats to the newest (6.3.0 at the 2026-12-05 resolve); torch 2.15.0 and numpy 1.26.4 held identical to A.

2026-12-05 (agent, at Yai's direction): environment B pins only what can change the numbers (torch, numpy as A; transformers, tokenizers as .venv-d1); everything else floats, since drift that matters to Sentinel shows up in gates 1a and 1b. decision-30 supersedes decision-29. AC 5 added at Yai's agreement: adopting B means d1 runs there too, so d1's smoke tests run in B as well.

Layer 2 (2026-12-05, agent, at Yai's direction): scripts/spike_b_compare.py (score in each environment to artifacts/spike-b/<label>.npz; compare writes results/spike_b_gates_1.json, aggregates only) and tests/test_spike_b_compare.py. Contract first, then tests (31 red against stubs), then bodies. Run settings: CPU float32, batch size 32, 4 torch threads, make_texts(200, seed 0). compare refuses runs whose held conditions differ from each other or from the conditions noise_floor was measured under (packages torch/numpy/sentinel, encoder revision, seed, platform, python, threads, device, dtype). Levels are compared exactly in decision-23's order; gate 1a is <= 10 x noise_floor (read from results/sentinel_noise_floor.json), gate 1b Spearman >= 0.999; NaN fails both and is reported as null. Token ids come from the model's own tokenize (the step encode runs), because sentence-transformers 3 strips texts before tokenizing and 6 does not. Quality and code reviewer sub-agents ran (code only); every finding was fixed: untested main/json_safe, a length test passing for the wrong reason, a condition missing from both runs, a vacuous no-pickle test, level order with scores only, embedding NaN and width, constant log ratios, loaded-vs-in-memory types, equal labels, the floor-conditions check, DRY with the floor script's constants, the env-B command path (envs/spike-b/.venv), and tests/scripts.py now unloads sibling modules a script imports. Mutation checks: 14 mutations of the comparer, all caught. Default env 304 passed, 48 skipped. Unverified until Layer 3: the 5 Sentinel tests (never run yet), and that sentence-transformers 6.3 / transformers 5.23 load the encoder offline and that tokenize returns tensors there.

Layer 3 (2026-12-05, run on Yai's Mac via Remote Control, at Yai's direction): B built from envs/spike-b/uv.lock (sentence-transformers 6.3.0, transformers 5.23.0, tokenizers 0.23.3, huggingface-hub 2.6.0; torch 2.15.0, numpy 1.26.4, sentinel 2.0.0, Python 3.12.13 as in A); root uv.lock unchanged vs origin/main. Sentinel's suite in B (scripts/run_sentinel_tests.py, pin 66c69854, install identical to checkout, encoder ref at pin): 114 passed, 0 failed. d1 smoke in B (GROOMING_REQUIRE_D1=1): 16 passed. tests/test_spike_b_compare.py with GROOMING_REQUIRE_SENTINEL=1: 52 passed in A, 52 in B. Full suite in B: 351 passed, 1 failed (test_saved_index_does_not_load_from_another_directory: sentence-transformers 6.3 raises FileNotFoundError where 3.4 raised ValueError; load still refused). Compare: gate 1a PASS (max log-ratio diff 0.0, limit 4.381e-6), gate 1b PASS (Spearman 1.0), first differing level None, 0 texts with different token ids, embedding and returned-score differences 0.0. The encoder and d1 had not been fetched in that checkout; both were fetched at their pins into artifacts/models/. Layer 4 fixes at Yai's direction: the smoke test accepts either exception (both say 'not found'); scripts/run_sentinel_tests.py makes --python absolute (not resolved, so a venv's symlinked python stays in its venv), since a relative path failed from inside the Sentinel checkout; the comparer reads token ids through preprocess where sentence-transformers has it (6.x, where tokenize is a deprecated alias that calls preprocess with the same arguments, so the committed B run is unaffected) and tokenize otherwise. Decision-31: adopt the single environment provisionally, pending TASK-26. Result recorded in docs/spike-b-tolerances.md and README.

2026-12-05 (agent, at Yai's direction): work continues in B with A as the reference until TASK-26 (decision-32). Version shims moved to src/grooming_eval/compat.py (encoder_inputs, MISSING_ENCODER_PATH_ERRORS) with tests on fakes in tests/test_compat.py; scripts/test_envs.py runs the suite in A and B with the require-switches. TASK-27 (depends on TASK-26) consolidates into one environment and deletes the shims and the runner.

2026-12-05 (agent, at Yai's direction): DoD 1-4 checked after Yai approved the work. Evidence: ruff check and format pass; scripts/test_envs.py passes in A (346 passed, 16 d1 skips expected in A) and B (362 passed, 0 skipped) on 0b78722, and later commits change only AGENTS.md and results/; the hygiene test passes in both; results/spike_b_gates_1.json (aggregates only) was inspected; reproduction commands are in the README and docs/spike-b-tolerances.md. DoD 5 (owner can explain without help) is left for Yai to attest, per AGENTS.md.

2026-12-05 (agent, at Yai's direction): a reviewer sub-agent on compat.py, test_envs.py and their tests found that the runner exited 0 when pytest was killed by a signal (max() of negative codes), a weak exit-code test, and a crash when preprocess is set but None. Fixed: any non-zero code fails, tests cover both directions and signal codes, environments named twice run once, VIRTUAL_ENV is not passed on, encoder_inputs uses getattr(..., None) or tokenize. Default env 322 passed, 48 skipped. AC 1 to 5 checked on the Mac evidence above (B builds from its lock with the root lock unchanged; Sentinel's suite 114/114 in B; gates recorded in docs/spike-b-tolerances.md and results/spike_b_gates_1.json; decision-31; d1 smoke 16/16 in B). DoD 5 ('the owner can explain them without help') was ticked by the agent only because Yai, the assignee, instructed it in chat ('The associated DoD can be checked') after approving the work; it is Yai's attestation, not an agent's, as in TASK-7. Two checkpoint questions put to Yai (why compare at one batch size rather than re-measure noise in B; why identical token ids do not prove identical embeddings) were discussed but not answered in writing.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Spike B, gates 1a and 1b: Sentinel behaves identically in the single environment B (envs/spike-b: sentence-transformers 6.3.0, transformers 5.23.0, tokenizers 0.23.3, d1's stack) and in the pinned environment A (3.4.1, 4.57.6, 0.22.2). On 200 synthetic texts, CPU float32, batch 32, 4 threads, same Apple M4 as the noise floor, token ids, embeddings and log ratios were identical (max log-ratio difference 0.0 against the 4.38e-6 limit; Spearman 1.0). Decision-31 adopts B provisionally; TASK-26 (split out at Yai's direction because it needs TASK-11's threshold) evaluates gates 2 and 3 and confirms or reverses it.

Built: envs/spike-b as its own uv project and lock, so the root uv.lock is untouched (decisions 29, superseded, and 30: pin only what changes the numbers); scripts/spike_b_compare.py (score in each environment, compare in decision-23's order, refusing runs whose conditions differ from each other or from noise_floor's record) with 50+ tests; results/spike_b_gates_1.json (aggregates only). In B: Sentinel's own suite 114/114, d1 smoke 16/16, full suite green after one fix.

What the run surfaced and was fixed: sentence-transformers 6 raises FileNotFoundError where 3 raised ValueError for a missing relative encoder path; tokenize is deprecated for preprocess; run_sentinel_tests.py failed on a relative --python. Follow-up policy (decision-32, AGENTS.md): work defaults to B, A stays the reference until TASK-26, the suite must pass in both (scripts/test_envs.py), and version shims live only in src/grooming_eval/compat.py. TASK-27 consolidates into one environment once TASK-26 passes; notes on TASK-11 and TASK-18.

Limits: one machine, CPU only, one encoder; d1's numerics in B are not compared (smoke tests only); CI runs neither environment, so the two-environment check is local. Written by an agent (Claude) at Yai's direction, in layers with checkpoints; DoD 5 ticked on Yai's instruction.
<!-- SECTION:FINAL_SUMMARY:END -->
