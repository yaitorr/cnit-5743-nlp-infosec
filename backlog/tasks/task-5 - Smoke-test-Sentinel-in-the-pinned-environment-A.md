---
id: TASK-5
title: Smoke-test Sentinel in the pinned environment (A)
status: In Progress
assignee:
  - '@yaitorr'
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-11-30T23:55:17Z'
labels:
  - sentinel
  - boilerplate
  - track-tech
milestone: m-0
dependencies:
  - TASK-4
documentation:
  - >-
    backlog/decisions/decision-12 -
    Sentinel-is-smoke-tested-by-a-pytest-test-on-two-neutral-synthetic-topics-skipped-outside-environment-A.md
  - >-
    backlog/decisions/decision-13 -
    Sentinels-own-suite-is-run-by-a-script-that-fetches-the-pinned-commit-and-records-the-encoder-revision-its-Hub-name-resolved-to.md
  - >-
    backlog/decisions/decision-14 -
    The-Sentinel-suite-runner-requires-the-installed-package-to-equal-the-checkout-and-fails-if-the-encoder-is-not-the-pin.md
  - >-
    backlog/decisions/decision-15 -
    The-Sentinel-suite-runner-reports-failures-with-distinct-exit-codes-and-labels-its-encoder-line-as-the-caches-main-ref-after-the-run.md
type: task
ordinal: 5000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The Sentinel extra was resolved and locked but never installed or run. Environment A is the reference everything else is compared against, so it has to be shown working end to end.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 uv sync --extra sentinel succeeds from a clean checkout
- [x] #2 A small index built with SentinelLocalIndex.from_texts from synthetic texts scores held-out synthetic texts end to end
- [x] #3 Sentinel's own test suite at the pinned commit passes in environment A (result recorded)
- [x] #4 The command sequence is documented in the README
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 If code changed: ruff check and pytest pass
- [x] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [x] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [x] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Layer 1: build environment A from a clean clone (uv sync --extra sentinel), fetch/check the pinned encoder, confirm sentinel imports and the project tests run in env A.
2. Layer 2: tests/test_sentinel_smoke.py (skipped outside env A): from_texts on two neutral synthetic topics, held-out ordering, save/load round trip, negative control.
3. Layer 3: scripts/run_sentinel_tests.py: fetch Sentinel at the pinned SHA into artifacts/sentinel-src/, run its own suite against the installed env-A package, record counts and the resolved encoder revision.
4. Layer 4: README Setup/Checks commands; decisions and notes in Backlog.
5. Layer 5: adversarial quality and code reviewers, ruff/pytest parity, rendered README check, PR.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-11-30 - Written by an agent (Claude) at the assignee's direction, in layers with a checkpoint after each. Scope is environment A only; the Sentinel + d1 same-stack comparison stays in Spike B (TASK-8).

Layer 1 (2026-11-30, macOS 27.0.1 arm64, uv 0.11.26): from a fresh local clone of the branch, UV_PROJECT_ENVIRONMENT=.venv-sentinel uv sync --extra sentinel --locked succeeded (uv cache warm, so the ~1 s is not a cold-install time). Resolved: sentence-transformers 3.4.1, transformers 4.57.6, numpy 1.26.4, torch 2.15.0, sentinel 2.0.0 from 66c69854. scripts/fetch_encoder.py then --check with HF_HUB_OFFLINE=1: OK, shape (384,). Project pytest inside env A: 149 passed, 4 skipped. Not verified: Linux, Windows, a cold uv cache.

Layer 2 (2026-11-30): tests/test_sentinel_smoke.py, 7 tests, all pass in env A (5.9 s); skipped (not failed) in the default dev environment where sentinel is absent. Measured on the synthetic cooking/weather split (8 index + 4 held-out per class): held-out cooking scores 0.18-0.34, held-out weather clamps to exactly 0.0 (Sentinel zeroes scores under min_score_to_consider=0.1), and swapping the index labels reverses this. Mutation checks: building the index with swapped labels fails the ordering test; altering the pin in scripts/fetch_encoder.py errors every Sentinel test. Facts pinned by tests: save() writes corpus.json with the plaintext corpus (for TASK-16); a saved index loads only from the repo root (ValueError "not found"), per decision 10. Not verified: Linux, Windows; not yet reviewed by the adversarial reviewers (Layer 5).

Layer 3 (2026-11-30): scripts/run_sentinel_tests.py fetches Sentinel at the pin from pyproject.toml into git-ignored artifacts/sentinel-src/, verifies the installed env-A package is byte-identical to the checkout's src/sentinel, runs the suite, and checks the encoder the Hub name resolved to. Result in env A (macOS arm64): 114 passed, 0 skipped, 3 warnings (Sentinel's pytest.ini options timeout/verbose/showlocals are unknown because pytest-timeout is not installed, so its 60 s timeout is not enforced; not added because the suite does not need it). Encoder: refs/main of the HF cache = 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 = our pin. Measured: Sentinel's conftest.py puts the checkout src/ first on sys.path, so the suite tests the checkout, not the install; the script requires them identical and they are. Whole project suite in env A: 173 passed, 4 skipped (all tests/test_pan2012_real_data.py, no local data). Tests: tests/test_run_sentinel_tests.py (17, local git repo as the remote, no network); mutation checks (ignore changed bytes, reuse a modified checkout, fetch the branch tip) each fail a test. Not verified: Windows (default python path is guessed), a cold HF cache (the suite then downloads the encoder at the Hub head, and the script fails if that is not the pin).

Layer 4 (2026-11-30): README gained "Verifying environment A (Sentinel)" under Setup (the four-step sequence, what each step does and does not show, last-verified versions and counts) and a line in Checks that CI skips the smoke test and never runs Sentinel's suite. Rendered through the GitHub markdown API and read as text: one h1, the new heading an h3 under Setup, four code blocks, no stray markup. Decisions 12 (smoke test, accepted), 13 (suite runner and recorded encoder revision, accepted) and 14 (byte-identical install check and exit 2 on an encoder mismatch, PROPOSED: awaiting the assignee) are linked from this task. The README's existing `uv run pytest` line was checked and works unchanged (uv run syncs inexactly, so sentinel stays installed). Still to do: replay the README commands from a fresh clone once committed, adversarial review, PR.

2026-11-30: at the assignee's suggestion the README section was cut to the four commands plus a link, and the explanation, the step-by-step "shows / does not show" table and the last-verified record moved to docs/sentinel-environment.md (README 136 -> 128 lines; AC 4 still satisfied in the README). Decision 14 accepted by the assignee. The docs page was rendered through the GitHub markdown API: one h1, h2 sections, two tables, no stray markup.

Layer 5 (2026-11-30, agent-written at the assignee's direction): three commits, then a replay of the four README commands from a fresh clone of the branch (env A built with --locked; encoder fetched and checked offline; smoke test 7 passed; Sentinel suite 114 passed, 3 warnings, installed package == checkout, encoder main ref == pin). Adversarial reviews: a quality reviewer on tests/test_sentinel_smoke.py and tests/test_run_sentinel_tests.py (mutations of run()'s exit logic had passed unnoticed) and a code reviewer on scripts/run_sentinel_tests.py. Fixed: staged fetch (a failed fetch no longer blocks later runs), refusal of modified or untracked checkouts (a stale one with edits was deleted), clear errors for a missing interpreter or pin, UTF-8 decoding, git-config isolation in tests, a smoke test that fails instead of skipping on a broken install, run()/verdict() tests. Decided with the assignee (decision 15, supersedes 14): distinct exit codes 10/11, encoder line reworded and documented, parse_summary dropped. Not fixed, recorded in docs Known gaps: the encoder revision is read from the cache after the run, so it does not prove which copy the process loaded (offline run against a seeded cache is the fix, for Spike B); Windows, Linux and a cold cache are untested. Measured after the fixes: project suite in env A 186 passed, 4 skipped; default env 179 passed, 11 skipped. Left for the owner: DoD #5 (can explain the decisions without help). The branch keeps the name claude/task-5-50559c, accepted by the assignee although AGENTS.md prefers <name>/task-N-slug.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Environment A is now verified end to end. A fresh clone builds it with uv sync --extra sentinel --locked; tests/test_sentinel_smoke.py builds an index with SentinelLocalIndex.from_texts from synthetic cooking/weather texts and scores held-out ones (strict ordering, label-swap control, save/load round trip); scripts/run_sentinel_tests.py runs Sentinel's own suite at the pinned commit (114 passed, 3 warnings) after checking the installed package is byte-identical to the checkout and that the encoder's Hub-cache main ref equals the pin. Commands are in the README, explanation and the last-verified record in docs/sentinel-environment.md, decisions 12 to 15 in backlog/decisions. Verified: ruff and pytest in the default env (179 passed, 11 skipped) and in env A (186 passed, 4 skipped); mutation checks of the new tests; a replay from a fresh clone. Risks and follow-ups: Linux, Windows and a cold cache are untested; CI never builds env A; the runner does not prove which encoder copy the suite loaded (pin by construction in Spike B, TASK-8); Sentinel's save() writes the plaintext corpus (relevant to TASK-16). DoD #5 is the owner's to attest.
<!-- SECTION:FINAL_SUMMARY:END -->
