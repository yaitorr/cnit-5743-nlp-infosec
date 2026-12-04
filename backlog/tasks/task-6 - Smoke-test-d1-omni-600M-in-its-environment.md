---
id: TASK-6
title: Smoke-test d1-omni-600M in its environment
status: Done
assignee:
  - '@yaitorr'
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-04T15:14:35Z'
labels:
  - d1
  - boilerplate
  - pickup-ready
  - track-tech
milestone: m-0
dependencies: []
references:
  - https://huggingface.co/LiquidAI/d1-omni-600M
documentation:
  - >-
    backlog/decisions/decision-16 -
    d1-is-pinned-by-a-local-snapshot-at-an-exact-revision-and-loaded-by-path.md
  - >-
    backlog/decisions/decision-17 -
    The-fetch-scripts-share-their-download-and-pin-check-code-in-scripts-_hf_pin.py.md
  - >-
    backlog/decisions/decision-18 -
    The-reviewed-d1-remote-code-is-pinned-by-SHA-256-and-the-executed-copy-is-checked.md
  - >-
    backlog/decisions/decision-19 -
    The-d1-smoke-test-uses-neutral-synthetic-text-skips-outside-the-d1-environment-and-fails-on-a-wrong-snapshot.md
  - >-
    backlog/decisions/decision-20 -
    MPS-float16-is-the-working-device-for-the-d1-runs-with-CPU-float32-as-the-reference.md
  - >-
    backlog/decisions/decision-21 -
    Other-d1-runtimes-ONNX-GGUF-Ollama-are-out-of-scope-for-TASK-6.md
type: task
ordinal: 6000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The d1 extra was locked but never installed or run. d1 executes code shipped with the model (trust_remote_code), is under the LFM Open License v1.0, and needs transformers>=5.15, so it has to be verified and reviewed before experiments depend on it.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 uv sync --extra d1 succeeds from a clean checkout
- [x] #2 Model loads at the pinned revision (02b55d7076f15129e59ab3f94783f32c4b088674) and answers one yes/no question on a synthetic benign text
- [x] #3 Device and dtype used (MPS or CPU) and approximate latency per call recorded
- [x] #4 Remote code at the pinned revision reviewed: files that execute on load and any network calls are listed in the methods note, and Yai has spot-checked them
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
1. Layer 1: shared fetch helper (scripts/_hf_pin.py, refactor of fetch_encoder.py in its own commit), scripts/fetch_d1.py, hygiene tests parametrized over both; uv sync --extra d1 --locked from a fresh clone; fetch the pin into artifacts/models/d1-omni-600M (AC 1).
2. Layer 2: read the five remote .py files in full before the first load, record SHA-256s and a hash test; Yai spot-checks (AC 4).
3. Layer 3: tests/test_d1_smoke.py on synthetic cooking/weather text, loaded from the local snapshot (AC 2).
4. Layer 4: scripts/time_d1.py, MPS fp16 vs CPU fp32 latency (AC 3).
5. Layer 5: docs/d1-environment.md, README section, decisions, adversarial reviewers, PR.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Hand-off: trust_remote_code runs with local permissions, so read the remote code before the first load (AC #4).

2026-12-04 - Written by an agent (Claude) at the assignee's direction, in layers with a checkpoint after each. Scope: environment B (d1) only.

Layer 1 (2026-12-04, macOS arm64, uv 0.11.26): from a fresh clone of the branch, UV_PROJECT_ENVIRONMENT=.venv-d1 uv sync --extra d1 --locked succeeded (uv cache warm, so the ~0.5 s is not a cold-install time; AC 1). Resolved: transformers 5.23.0, torch 2.15.0, torchvision 0.29.2, pillow 13.0.0, soundfile 0.14.0, huggingface-hub 2.4.0. Shared plumbing moved to scripts/_hf_pin.py (commit e172767); fetch_encoder.py behaviour checked end to end (download, offline --check) and the existing round-trip test passes against huggingface-hub 0.36 and 2.4. scripts/fetch_d1.py downloaded all 12 files at the pin (2.35 GB weights, ~22 s) and its offline --check passes; it does not load or import the model. Deviation from the approved plan, to confirm with the assignee: the helper is two plain functions, not a PinnedSnapshot dataclass, so the scripts keep their module constants (REPO_ID, REVISION, DEST, FILES) that run_sentinel_tests.py and the Sentinel smoke test already read. Not verified: Linux, Windows, cold HF cache. Remote code not yet read in full or run (layer 2).

2026-12-04: pin unification and merging the two fetch scripts is deferred to after Spike B (TASK-8; note added there). To do in Layer 5: say so under Known gaps in docs/d1-environment.md. Inline comments in scripts/_hf_pin.py, fetch_d1.py and fetch_encoder.py now say the pins mirror each environment as it stands.

Layer 2 (2026-12-04, agent): read all five remote files in full from the local snapshot (834 lines) plus config.json, before anything was loaded or imported. Files that execute on load: modeling_d1.py (named by config.json auto_map: AutoConfig -> modeling_d1.D1OmniConfig, AutoModel -> modeling_d1.D1OmniModel) and, through its relative imports, audio.py, encoder.py, prompt.py, vision.py. Their top-level code only defines classes and constants (one re.compile); nothing runs at import beyond that. Imports: torch, numpy, transformers (PretrainedConfig, PreTrainedModel; AutoTokenizer, Siglip2VisionConfig, Siglip2VisionModel inside functions), torchvision.transforms.v2 (only inside vision.preprocess, i.e. on image calls), and the standard library (json, re, math, dataclasses, functools, typing, collections.abc). No network calls, no subprocess, no os/sys/socket, no file reads or writes, no eval/exec/pickle/__import__ in any of the five. The only call that can reach outside the process is AutoTokenizer.from_pretrained(self.name_or_path, trust_remote_code=True) in modeling_d1.py, made lazily on first use; with a local directory it reads local files, and tokenizer_config.json has no auto_map, so it loads no extra code. Siglip2VisionModel is built from a config (no from_pretrained), so no weights are fetched. Integrity: all 12 local files match the Hub's own record at the pinned commit (git blob IDs for the 11 plain files, the stored SHA-256 for model.safetensors), which closes the Layer 1 gap that the check did not re-hash the weights. SHA-256 of the five code files are pinned in scripts/fetch_d1.py (CODE_SHA256) and checked by every --check; tests/test_fetch_d1.py covers it (tamper and missing-file cases; a one-line edit to a copied file is reported). Facts for later tasks, not security issues: the state is truncated on the right to fit the context (16,384 positions for text) with no warning, so TASK-13 must handle long conversations; <|name|> in caller text is rewritten to <¦name¦>, so such text is not passed through unchanged. NOT DONE and not ticked: AC 4 needs the assignee's spot-check of these files; the agent has not claimed it. The hashes and tests are uncommitted until then. Not verified: that transformers copies the code into its own modules cache at load (to observe in Layer 3).

Layer 3 (2026-12-04, agent): first load of the model, from the local snapshot by path, with trust_remote_code, offline, on synthetic cooking/weather sentences only. It loads and answers on both devices (AC 2 evidence; the AC is not ticked here). Observed on one cooking and one weather sentence: P(yes) to "Is this text about cooking?" 0.982 and 0.016 on CPU float32, 0.982 and 0.016 on MPS float16 (differences about 3e-4); the answer is {"type": "noul", "noul": P(yes)} plus usage with output_tokens 0. tests/test_d1_smoke.py (7 tests on each of CPU float32 and MPS float16, 14 in all, about 13 s): the code that actually executes is the reviewed code, parameters have the requested dtype, a probability and zero output tokens, every cooking text is a yes and every weather text a no (24 sentences), swapping the question reverses the answers (negative control), determinism, and batched equals single-call answers. Loading and every call run with socket.connect and getaddrinfo patched to raise, so a hidden download fails the test (the guard was checked to block a real connection). Findings: (1) transformers copies the code into ~/.cache/huggingface/modules/transformers_modules/ and runs that copy, not the snapshot directory; the copies hash to the reviewed values, and the test hashes the executed module's own files. transformers re-copies a changed file, so a tampered cache copy would not survive a load; the guard is for a change in that behaviour. (2) d1 cannot run in environment A: with transformers 4.57.6 the load fails with "Tokenizer class TokenizersBackend does not exist", so the test skips unless transformers>=5.15 and says why. Relevant to Spike B. (3) Batching changes answers on MPS float16: max |batch - single| over 24 texts is 6.5e-3 there and 7e-6 on CPU float32, so batch size is a source of numeric noise for TASK-13 and for any threshold near a boundary; the test tolerances (1e-4 CPU, 1e-2 MPS) are set from these measurements, and my first guess of 5e-3 was too tight for MPS. Mutation checks: a wrong pinned revision and an altered reviewed hash fail every d1 test; a swapped question or swapped texts fail the on-topic test; a zero batch tolerance fails the batch test. The shared cooking/weather sentences moved to tests/synthetic_topics.py (used by the Sentinel and d1 smoke tests; the Sentinel smoke test still passes in environment A). Whole suite: default 184 passed 26 skipped; environment A 192 passed 18 skipped; d1 environment 200 passed 10 skipped. Not verified: Linux, Windows, CUDA, and the quality reviewer has not yet looked at these tests (Layer 5). Latency per call is Layer 4.

Layer 4 (2026-12-04, agent): scripts/time_d1.py (run: HF_HUB_OFFLINE=1 UV_PROJECT_ENVIRONMENT=.venv-d1 uv run python scripts/time_d1.py). Machine: Apple M4, macOS 27.0.1, python 3.12.13, torch 2.15.0, transformers 5.23.0, 4 CPU threads; model at the pin; neutral synthetic text only; 3 warm-up calls then N = 20 timed calls; two full runs. One system_one call with one yes/no question, median ms (run 1; run 2 in brackets): CPU float32: 42 input tokens 65 (60), 282 tokens 159 (160), 2,032 tokens 1,204 (1,291). MPS float16: 42 tokens 22 (22), 282 tokens 81 (83), 2,032 tokens 575 (576). So MPS is about 2x to 3x faster than CPU, and cost grows roughly with input tokens: about 0.28 ms per token on MPS and 0.6 ms on CPU at 2,000 tokens. Run to run, MPS medians agree within about 2% and CPU within about 7% at the longest input; the one large outlier is a cold first CPU call (171 ms). Load from a warm OS cache: 3.0 s CPU, 0.7 s MPS (a cold disk cache was not measured). Batch of 24 short texts in one system_one_batch call: 21-22 ms per text on CPU, 13 ms on MPS, against 59-65 and 22 ms for the same short text alone, so batching helps about 1.7x to 3x. Batched vs single-call answers differ by at most 7.0e-6 (CPU float32) and 6.5e-3 (MPS float16); CPU float32 vs MPS float16 differ by at most 2.8e-3 in P(yes) over the 24 texts, and the yes/no decision at 0.5 agrees on all 24. Chosen device and dtype for TASK-13, to confirm with the assignee: MPS float16 (the model card's recommendation for an accelerator, the faster of the two, agrees with CPU float32 on every decision here), with CPU float32 as the reference for any check. Caveats: the texts are short and synthetic and one sentence repeated for the long ones, so the numbers describe token count, not real chats; each question in a question set is its own sequence over the same state, so cost scales with (number of questions) x (tokens); TASK-13 needs the PAN-2012 conversation length distribution in tokens, which is not measured here; timings depend on machine load and temperature; Linux, Windows and CUDA are not measured. Scripts and tests: scripts/time_d1.py, tests/test_time_d1.py (import check; the default environment has no torch). Whole suite: default 185 passed 26 skipped; d1 environment 201 passed 10 skipped; environment A 193 passed 18 skipped.

Layer 5 (2026-12-04, agent): two adversarial reviews, a code reviewer on the scripts and a quality reviewer on the tests, run against code and aggregate output only (no chat text). Findings accepted and fixed: overstated claims in time_d1 and fetch_d1 docstrings; the snapshot gate duplicated in three places (now fetch_d1.snapshot_problems(), used by --check, time_d1.py and the smoke test); tests/ put scripts/ on sys.path permanently (now only while a script loads); an MPS run silently dropped when unavailable (now printed); a malformed config.json gave a traceback (now a message); --check needed no HF_HUB_OFFLINE (it makes no network request); tests for fmt and report_agreement added. From the quality review: a skipped test could look green in a broken environment (GROOMING_REQUIRE_D1=1 turns skips into failures; the documented command sets it); a wrong snapshot could pass because config.json auto_map was not checked (now checked); the 0.5 cut-off was thin (lowest cooking score 0.52, highest weather score 0.42), so the test asserts min(cooking) > max(weather); the MPS batch tolerance is now 3e-2 (the Layer 3 note above says 1e-2; measured gap is 6.5e-3); the network guard now records attempts so a library that swallows the exception cannot hide one; a mixed-question batch test was added; check() branches are tested. Declined: a transformers-version guard in time_d1 (environment A fails loudly on the tokenizer anyway); a sleep-based test for a file modified after its record (checked by hand against huggingface-hub 2.4). Open question for the assignee: model.safetensors and tokenizer.json are verified by the download record only; hashing the weights (2.3 GB read per check) was not added. Whole suite after the fixes: default 197 passed 28 skipped; d1 environment with GROOMING_REQUIRE_D1=1 215 passed 10 skipped (the 10 are the Sentinel tests); environment A 205 passed 20 skipped; GROOMING_REQUIRE_D1=1 in the default environment errors as intended. Docs: docs/d1-environment.md and the README section are written; heading levels and table columns checked locally, not yet rendered on GitHub. Decisions 16 to 21 are recorded; 19 is proposed and awaits the assignee, the others are accepted. Owner to attest, not ticked by the agent: AC 4 (the assignee spot-check; they replied "Checked" after Layer 2, but the code was rewritten afterwards only in the scripts, not in the model files) and DoD 5 (can explain the decisions without help). Questions to be ready for: why load by path and not by Hub name plus revision; why hash the code when the snapshot is already pinned; what the network guard does and does not cover; why MPS float16 and what the 6.5e-3 batch gap means for thresholds; why d1 cannot run in environment A.

2026-12-04, assignee (Yai) replies after Layer 5: not hashing model.safetensors or tokenizer.json is fine (they rest on the download record plus the one-off comparison with the Hub); decision 19 accepted; spot-check of the remote code (AC 4) and understanding of the decisions (DoD 5) attested by the assignee, who asked for the PR. The agent ticked AC 4 and DoD 5 only on that statement. DoD 3: headings and tables of the doc and README checked locally.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Environment B (d1-omni-600M) is verified end to end and its remote code reviewed; merged in PR #18.

- scripts/fetch_d1.py downloads the 12 files at the pinned revision into artifacts/models/; the model is loaded by local path so weights, remote code and tokenizer are pinned together (decision 16). Fetch plumbing is shared in scripts/_hf_pin.py (decision 17).
- The five remote .py files were read in full before the first load and are pinned by SHA-256, and the copy transformers executes is checked too (decision 18). No network calls, subprocesses, file access or dynamic code in them. Methods note: docs/d1-environment.md.
- tests/test_d1_smoke.py loads the model offline and answers yes/no questions on neutral synthetic text on CPU float32 and MPS float16, with a network guard; GROOMING_REQUIRE_D1=1 turns skips into failures (decision 19, accepted).
- scripts/time_d1.py: one call takes 65 ms (CPU float32) vs 22 ms (MPS float16) at 42 tokens, and 1,204 vs 575 ms at 2,032 tokens; MPS float16 is the working device, CPU float32 the reference (decision 20). Other runtimes are out of scope (decision 21).

Verification: uv sync --extra d1 --locked from a fresh clone; ruff and pytest pass in the default, d1 and Sentinel environments; two adversarial reviews, findings fixed. AC 4 spot-check and DoD 5 attested by the assignee.

Risks and follow-ups: d1 cannot load in environment A (relevant to TASK-8, Spike B); batching moves MPS answers by up to 6.5e-3, so fix the batch size near thresholds; TASK-13 needs the PAN-2012 token-length distribution and must handle state longer than 16,384 positions (truncated silently). Linux, Windows, CUDA and a cold cache are untested, and CI never builds environment B. Weights are not hashed by --check (assignee decided that is fine).
<!-- SECTION:FINAL_SUMMARY:END -->
