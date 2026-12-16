---
id: TASK-27
title: Consolidate into the single environment
status: To Do
assignee: []
created_date: '2026-12-05T19:40:43Z'
updated_date: '2026-12-16T11:08:47Z'
labels:
  - sentinel
  - d1
  - boilerplate
  - track-tech
milestone: m-1
dependencies:
  - TASK-26
documentation:
  - >-
    backlog/decisions/decision-32 -
    Work-continues-in-environment-B-A-stays-the-reference-and-the-suite-must-pass-in-both-until-TASK-26.md
  - >-
    backlog/decisions/decision-181 -
    Environment-A-is-required-only-for-changes-to-code-or-locked-dependencies-other-changes-need-only-environment-B-superseding-decision-32.md
priority: low
type: chore
ordinal: 26000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Spike B (TASK-8) found Sentinel identical in environment A and in the single environment B (decision-31), and day-to-day work moved to B with A kept as the reference (decision-32). The two-environment setup (sentinel and d1 extras with a uv conflict, .venv-sentinel, .venv-d1, envs/spike-b, two fetch scripts, two REQUIRE switches, version shims) then only costs upkeep. It cannot be removed before TASK-26, because gates 2 and 3 compare A against B. If TASK-26 rejects the single environment, archive this task instead.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 The root project holds one locked stack (B's pins, overrides in the root pyproject.toml); the sentinel and d1 extras, the uv conflicts entry and envs/spike-b are gone
- [ ] #2 src/grooming_eval/compat.py is deleted and each call site uses the sentence-transformers 6 path; scripts/test_envs.py is deleted
- [ ] #3 scripts/fetch_encoder.py and scripts/fetch_d1.py are one fetch script with a model registry and one set of PEP 723 pins
- [ ] #4 GROOMING_REQUIRE_SENTINEL and GROOMING_REQUIRE_D1 are one switch, and tests/test_d1_smoke.py uses tests/expected_env.py instead of its own skip_or_fail
- [ ] #5 README, ONBOARDING, scripts/doctor.py and every script or test docstring describe one environment; no .venv-sentinel or .venv-d1 reference remains
- [ ] #6 The full suite passes in the one environment with both detectors required, and the Spike B result (results/spike_b_gates_1.json) is kept as the record of why
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->
