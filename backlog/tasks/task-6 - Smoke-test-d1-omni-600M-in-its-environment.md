---
id: TASK-6
title: Smoke-test d1-omni-600M in its environment
status: In Progress
assignee:
  - '@yaitorr'
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-04T14:13:31Z'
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
<!-- SECTION:NOTES:END -->
