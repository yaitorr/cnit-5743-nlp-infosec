---
id: TASK-6
title: Smoke-test d1-omni-600M in its environment
status: In Progress
assignee:
  - '@yaitorr'
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-04T14:27:16Z'
labels:
  - d1
  - boilerplate
  - pickup-ready
  - track-tech
milestone: m-0
dependencies: []
references:
  - https://huggingface.co/LiquidAI/d1-omni-600M
type: task
ordinal: 6000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The d1 extra was locked but never installed or run. d1 executes code shipped with the model (trust_remote_code), is under the LFM Open License v1.0, and needs transformers>=5.15, so it has to be verified and reviewed before experiments depend on it.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 uv sync --extra d1 succeeds from a clean checkout
- [ ] #2 Model loads at the pinned revision (02b55d7076f15129e59ab3f94783f32c4b088674) and answers one yes/no question on a synthetic benign text
- [ ] #3 Device and dtype used (MPS or CPU) and approximate latency per call recorded
- [ ] #4 Remote code at the pinned revision reviewed: files that execute on load and any network calls are listed in the methods note, and Yai has spot-checked them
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
<!-- SECTION:NOTES:END -->
