# Sentinel environment (A): how it is verified

Environment A is Sentinel's pinned reference environment (`sentence-transformers<4`,
`transformers<5`, `numpy<2`). The noise floor ([TASK-7]), Spike B ([TASK-8]) and the PAN-2012 run
([TASK-11]) are all compared against it, so it is checked end to end before anything is built on it.
The commands are in the README under "Verifying environment A (Sentinel)"; this page says what each
one shows, how the checks work, and what was measured.

## What each step shows

| Step | Command (see the README) | Shows | Does not show |
|---|---|---|---|
| 1 | `uv sync --extra sentinel --locked` | The locked dependencies install, and `uv.lock` is in step with `pyproject.toml` | The same wheels on another OS or CPU |
| 2 | `scripts/fetch_encoder.py`, then `--check` offline | The encoder is at the pinned revision and loads from disk | That the weights were not altered (the check trusts the recorded download commit) |
| 3 | `tests/test_sentinel_smoke.py` | An index built from synthetic texts scores held-out synthetic texts, and the scores come from the index | Anything about detecting grooming: two far-apart topics (cooking, weather) are separated by any working encoder |
| 4 | `scripts/run_sentinel_tests.py` | Sentinel's own suite passes at the pinned commit, against the installed package | That the suite is complete, or that Sentinel is good at our task |

## The smoke test

`tests/test_sentinel_smoke.py` uses hand-written cooking sentences as the positive class and weather
sentences as the negative class (8 of each in the index, 4 held out), so no real or grooming-like text
is involved. It asserts the embedding shape and unit norm, that every held-out positive outscores every
held-out negative (strictly, and above zero), that swapping the index labels reverses this (the negative
control), and that a saved index reloads and reproduces its scores. Sentinel zeroes any score below
0.1, so weather scores tie at exactly 0.0 and the aggregate `rare_class_affinity_score` carries no
signal on four texts; the assertions are on per-text scores. It also pins two facts that matter for the
privacy comparison: `save()` writes the plaintext corpus (`corpus.json`), and a saved index loads only
from the repository root. It skips itself when `sentinel` or the encoder is missing (or fails instead, where
`GROOMING_REQUIRE_SENTINEL=1` says the environment is expected), and fails if the encoder is present at
the wrong revision. Reasoning: [decision-12].

## The suite runner

Sentinel's installed package ships only `src/`, not its tests, so `scripts/run_sentinel_tests.py`
fetches exactly the pinned commit (read from `pyproject.toml`, the only place it is written) into the
git-ignored `artifacts/sentinel-src/` and runs the suite there with the environment's Python. It
checks two things the suite does not guarantee ([decision-13], [decision-14] and [decision-15]):

- **Which code is tested.** Sentinel's `conftest.py` puts the checkout's `src/` first on `sys.path`,
  so the suite tests the checkout rather than the install. The script requires the two to be
  byte-identical and refuses to run (exit 10) otherwise. A checkout with modified or untracked files
  is refused too, since an extra `conftest.py` would change what runs.
- **Which encoder.** The suite loads `all-MiniLM-L6-v2` by Hub name, which resolves to the Hub's
  current head. After the run the script reads the revision the Hugging Face cache's `main` ref points
  at and exits 11 if it is not the revision pinned in `scripts/fetch_encoder.py`, even when every
  test passed.

A failing suite exits with pytest's own code (1 failed, 2 interrupted, 5 nothing collected), so the
three outcomes can be told apart. The script prints pytest's last line as it is; it does not parse
counts.

`--python` points the script at another environment's interpreter, and package versions are reported,
never asserted, so it can be reused unchanged for Spike B.

## Last verified

2026-11-30, macOS 27.0.1 (arm64), uv 0.11.26, from a fresh clone of the branch for step 1:

| Item | Result |
|---|---|
| Resolved versions | sentence-transformers 3.4.1, transformers 4.57.6, numpy 1.26.4, torch 2.15.0, sentinel 2.0.0 |
| Encoder | `all-MiniLM-L6-v2` at `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`; the Hub's `main` resolved to the same commit |
| Smoke test | 7 passed |
| Sentinel's suite | 114 passed, 0 skipped, 3 warnings |
| Whole project suite in environment A | 186 passed, 4 skipped (the PAN-2012 tests, which need data) |

The 3 warnings are Sentinel's `pytest.ini` options `timeout`, `verbose` and `showlocals`, which pytest
does not recognise without `pytest-timeout`. Its 60 s timeout is therefore not enforced; the suite
finishes in about 5 s, so `pytest-timeout` is not installed.

## Known gaps

- Linux and Windows are untested, and so is a cold uv or Hugging Face cache.
- CI never builds environment A, so steps 3 and 4 run only when a person runs them.
- The suite is not pinned-encoder-by-construction: today the Hub head equals the pin, which the script
  checks on every run.
- Byte-identical code does not mean identical dependencies, and a legitimate wheel could differ from
  `src/` (generated files), which would be reported as a mismatch.
- The encoder line reads the Hub cache after the run. It does not prove which copy the suite
  loaded: a skipped encoder test or another cache location would leave an old value. Pinning by
  construction (an offline run against a seeded cache) is the fix, left for Spike B.
- The smoke test reports "skipped" when the encoder was never fetched; the documented command uses
  `-rs` so the reason is printed, and sets `GROOMING_REQUIRE_SENTINEL=1` so a missing encoder fails
  instead.
- Windows is untested for the runner, including deleting a stale checkout (git's read-only files).

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-12]: <../backlog/decisions/decision-12 - Sentinel-is-smoke-tested-by-a-pytest-test-on-two-neutral-synthetic-topics-skipped-outside-environment-A.md>
[decision-13]: <../backlog/decisions/decision-13 - Sentinels-own-suite-is-run-by-a-script-that-fetches-the-pinned-commit-and-records-the-encoder-revision-its-Hub-name-resolved-to.md>
[decision-14]: <../backlog/decisions/decision-14 - The-Sentinel-suite-runner-requires-the-installed-package-to-equal-the-checkout-and-fails-if-the-encoder-is-not-the-pin.md>
[decision-15]: <../backlog/decisions/decision-15 - The-Sentinel-suite-runner-reports-failures-with-distinct-exit-codes-and-labels-its-encoder-line-as-the-caches-main-ref-after-the-run.md>
[TASK-7]: <../backlog/tasks/task-7 - Measure-Sentinel-noise-floor-in-environment-A.md>
[TASK-8]: <../backlog/tasks/task-8 - Spike-B-compare-Sentinel-in-a-single-environment-against-A.md>
[TASK-11]: <../backlog/tasks/task-11 - Run-Sentinel-on-PAN-2012.md>
