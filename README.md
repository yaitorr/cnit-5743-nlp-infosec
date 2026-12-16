# Catching grooming early, and what it costs kids' privacy

Purdue CNIT 57400 group project. We run two different detectors, Roblox Sentinel and
Liquid AI d1-omni-600M, on the same chat data and ask how early each
one catches grooming, who it wrongly flags, and what it has to retain about children's chats.

New contributor, or working with an AI agent? Start with [`ONBOARDING.md`](ONBOARDING.md): it checks
your tools, walks through the project, and helps you pick a first task from the Backlog.

## Setup

Sentinel and d1 need incompatible dependency versions (Sentinel pins `transformers<5` and
`numpy<2`; d1 needs `transformers>=5.15`), so each lives in its own extra and its own virtualenv.
Both are resolved together in one `uv.lock`.

```bash
# Shared code + Sentinel
UV_PROJECT_ENVIRONMENT=.venv-sentinel uv sync --extra sentinel

# Shared code + d1
UV_PROJECT_ENVIRONMENT=.venv-d1 uv sync --extra d1

# Run tests in either environment
UV_PROJECT_ENVIRONMENT=.venv-sentinel uv run pytest
```

### Verifying environment A (Sentinel)

Environment A is the reference everything else is compared against, so check it end to end after
building it. Run these from the repository root; the first run needs network access.

```bash
# 1. Build environment A (fails if uv.lock is out of date)
UV_PROJECT_ENVIRONMENT=.venv-sentinel uv sync --extra sentinel --locked
```

```bash
# 2. Fetch the pinned encoder into artifacts/models/, then check it offline
uv run --no-project scripts/fetch_encoder.py
HF_HUB_OFFLINE=1 uv run --no-project scripts/fetch_encoder.py --check
```

```bash
# 3. Smoke test: build an index from synthetic texts and score held-out synthetic texts.
#    GROOMING_REQUIRE_SENTINEL=1 makes a missing package or encoder fail instead of skip.
GROOMING_REQUIRE_SENTINEL=1 UV_PROJECT_ENVIRONMENT=.venv-sentinel uv run pytest -rs tests/test_sentinel_smoke.py
```

```bash
# 4. Sentinel's own test suite at the pinned commit, against the installed package
uv run --no-project scripts/run_sentinel_tests.py
```

What each step shows and does not show, how the checks work, and the last verified result are in
[`docs/sentinel-environment.md`](docs/sentinel-environment.md).

### Verifying environment B (d1)

d1 runs its own code (`trust_remote_code`), so it is checked, and the code read, before experiments
depend on it. Run these from the repository root; the first run needs network access and about
2.4 GB of disk.

```bash
# 1. Build environment B (fails if uv.lock is out of date)
UV_PROJECT_ENVIRONMENT=.venv-d1 uv sync --extra d1 --locked
```

```bash
# 2. Fetch the pinned snapshot into artifacts/models/, then check it (the check uses no network)
uv run --no-project scripts/fetch_d1.py
uv run --no-project scripts/fetch_d1.py --check
```

```bash
# 3. Smoke test: load the model and answer yes/no questions on synthetic text, with the network
#    refused. GROOMING_REQUIRE_D1=1 makes a missing package or snapshot fail instead of skip.
GROOMING_REQUIRE_D1=1 UV_PROJECT_ENVIRONMENT=.venv-d1 uv run pytest -rs tests/test_d1_smoke.py
```

```bash
# 4. Latency on CPU float32 and MPS float16 (Apple silicon), synthetic text only
HF_HUB_OFFLINE=1 UV_PROJECT_ENVIRONMENT=.venv-d1 uv run python scripts/time_d1.py
```

The remote-code review, what each step shows and does not show, and the measured results are in
[`docs/d1-environment.md`](docs/d1-environment.md).

### Measuring Sentinel's noise floor (Spike B, step 0)

Scores 200 neutral synthetic texts at batch size 1 and 32 and writes aggregates only to
`results/sentinel_noise_floor.json`. Run it in environment A with the encoder fetched; the recorded value
and what it gates are in [`docs/spike-b-tolerances.md`](docs/spike-b-tolerances.md).

```bash
HF_HUB_OFFLINE=1 UV_PROJECT_ENVIRONMENT=.venv-sentinel uv run python scripts/measure_sentinel_noise_floor.py
```

### Comparing Sentinel in A and in the single environment B (Spike B, gates 1a and 1b)

Environment B is its own uv project in `envs/spike-b/` (environment at `envs/spike-b/.venv`). Each
environment scores the same synthetic texts into `artifacts/spike-b/`; the comparison writes
aggregates only to `results/spike_b_gates_1.json`. The result is in
[`docs/spike-b-tolerances.md`](docs/spike-b-tolerances.md).

```bash
uv sync --project envs/spike-b --locked
HF_HUB_OFFLINE=1 UV_PROJECT_ENVIRONMENT=.venv-sentinel uv run --extra sentinel --locked \
    python scripts/spike_b_compare.py score --label A
HF_HUB_OFFLINE=1 uv run --project envs/spike-b --locked python scripts/spike_b_compare.py score --label B
uv run python scripts/spike_b_compare.py compare
```

**Day-to-day work happens in B** ([decision-32]); A stays the reference until [TASK-26] settles gates 2
and 3, since A produced the reported Sentinel scores. A change to `src/`, `scripts/`, `tests/`, a
`pyproject.toml`, a `uv.lock` or `.python-version` must pass in both; any other change (docs, notebooks,
`report/`, `backlog/`, `results/`) needs only B ([decision-181]). Missing detectors fail instead of skipping:

```bash
uv run --no-project scripts/test_envs.py                         # A, then B: code changes
uv run --no-project scripts/test_envs.py --env B                 # B only: everything else
uv run --no-project scripts/test_envs.py --env B -- -k spike_b   # one environment, pytest args
```

Code that bridges the two library versions goes only in `src/grooming_eval/compat.py`, so [TASK-27] can
remove it in one place.

Sentinel's own suite in B (the path must be absolute or relative to the repo root):
`uv run --no-project scripts/run_sentinel_tests.py --python envs/spike-b/.venv/bin/python`.

## Checks

Every pull request, whatever its base branch, runs `.github/workflows/ci.yml` on Linux:
`uv sync --locked`, `ruff check`, `ruff format --check`, and `pytest`. To run the same checks locally:

```bash
uv sync --locked && uv run ruff check . && uv run ruff format --check . && uv run pytest -q
```

**What CI does not cover.** It installs only the shared and dev dependencies, so:

- Windows is not covered: CI runs on Linux only, so the Windows onboarding path stays untested until someone runs it.
- The Sentinel and d1 environments are never built or run in CI (they are large, and d1 downloads model weights).
  So `tests/test_sentinel_smoke.py` and `tests/test_d1_smoke.py` are skipped there, and Sentinel's own suite
  (`scripts/run_sentinel_tests.py`), `scripts/time_d1.py` and `scripts/measure_sentinel_noise_floor.py`
  run only when a person runs them. The skips are silent, so on a machine that has the environment set
  `GROOMING_REQUIRE_SENTINEL=1` (the Sentinel smoke test and the noise-floor test) or
  `GROOMING_REQUIRE_D1=1` (the d1 smoke test): a missing environment then fails those tests instead of
  skipping them. CI sets neither. Other tests that need a fetched snapshot still skip.
- Nothing that needs data runs: CI has no datasets. The hygiene test only checks that none are tracked.
- Model behavior and experiment results are not checked, only the code around them.
- `scripts/doctor.py` is covered by its unit tests, not by running its real tool checks on the runner.
- The results-site export is built by the Pages workflow on pushes to `main`, not on pull requests.
- The report is never built: CI has no pandoc or TeX, so `scripts/build_report.py` runs only when a person
  runs it. `tests/test_references.py` checks only that the report's citation keys, `references.bib` and
  `docs/references/README.md` agree.

## Layout

| Path | Purpose |
|---|---|
| `src/grooming_eval/data/` | Dataset loaders behind one interface (PAN-2012; PANC is not expected, [decision-47]) |
| `src/grooming_eval/detectors/` | Sentinel and d1 behind one detector interface (`docs/early-detection-harness.md`) |
| `src/grooming_eval/harness.py` | Scores every prefix of a conversation and finds the first flagging message |
| `src/grooming_eval/metrics/` | Latency-weighted F1 and detection-rate curves (`docs/latency-metrics.md`) |
| `data/` | Raw datasets. **Git-ignored**; see `data/README.md` |
| `artifacts/` | Indexes, embeddings, scores. **Git-ignored** |
| `results/` | Aggregate results only (per-conversation output goes in `results/private/`) |
| `notebooks/` | Analysis notebooks |
| `report/` | The final report's draft, figures and export settings (`report/README.md`) |
| `docs/references/` | The project's bibliography, `references.bib`, and notes on each source |
| `dist/` | Exported deliverables, named `YYYY-MM-DD_<ids>_CNIT-57400_<work>.<ext>` (`<ids>` as in `AGENTS.md`) |

## Data handling

This repository is public. Raw chats, Sentinel indexes, and embeddings are never committed.
`tests/test_repo_hygiene.py` fails if any are tracked.

## Results site

Aggregate results are published as a static marimo export via GitHub Pages
(`.github/workflows/pages.yml`). The datasets cannot be redistributed, so the site never includes them.
Notebooks hide their code by default; see `AGENTS.md`.

To preview the page before merging, marimo is enough:

```bash
uv run --group notebooks marimo run notebooks/overview.py --watch
```

serves it as readers see it (code hidden), reloading on save. For the exact file GitHub Pages
publishes, export with CI's flags and open `site/index.html` (git-ignored) in a browser:

```bash
uv run --group notebooks marimo export html notebooks/overview.py -o site/index.html --no-include-code --watch
```

## License

Code is MIT-licensed (see `LICENSE`). The license covers this repository's code only, not the datasets
or the third-party models and libraries it uses (Sentinel is Apache-2.0; d1 is under the LFM Open License v1.0),
nor `report/pandoc/apa.csl`, the CSL project's APA style, which is CC BY-SA 3.0.

## Pinned third-party artifacts

| Artifact | Pin |
|---|---|
| Roblox Sentinel | `66c69854e806bd9f5c866379b6c75f3fcb4d2e6c` (Apache-2.0) |
| `LiquidAI/d1-omni-600M` | `02b55d7076f15129e59ab3f94783f32c4b088674` (LFM1.0 license; runs its own code via `trust_remote_code`; fetched into `artifacts/models/` by `scripts/fetch_d1.py`) |
| CSL APA 7 style (`report/pandoc/apa.csl`) | `citation-style-language/styles` at `3c6698d791a83016d699f50cbbea857f6ee3d2f8` (CC BY-SA 3.0; the report's citation style) |
| `sentence-transformers/all-MiniLM-L6-v2` | `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` (Apache-2.0; Sentinel's encoder; fetched into `artifacts/models/` by `scripts/fetch_encoder.py`) |

**Why this encoder.** Sentinel's README, tests and `from_texts` default all use `all-MiniLM-L6-v2`
(384-d), so using it keeps environment A faithful to what the library was written and tested against.
Sentinel cannot take a `revision=` and a Hub name resolves to the repo's current head, so the encoder is
pinned by downloading the exact revision into `artifacts/models/` and loading it by path. Run
`uv run --no-project scripts/fetch_encoder.py` once (needs network), then
`HF_HUB_OFFLINE=1 uv run --no-project scripts/fetch_encoder.py --check` to verify the local copy is at the
pinned revision and loads. Saved indexes record that relative path, so load them from the repo root.

An inversion model for this encoder exists (`vec2text/sbert-L6-128-noise-0.00001`, trained against it),
but its model card is blank and its provenance is unverified, so it would need validating on synthetic text
before any privacy claim rested on it; `gtr-t5-base` with the published `ielabgroup/vec2text_gtr-base-st_*`
models is the fallback ([decision-9], [decision-10]). The inversion test ([TASK-16]) closed unrun, and the
report names inversion as an open question ([decision-179]).

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-9]: <backlog/decisions/decision-9 - Sentinel-uses-all-MiniLM-L6-v2-its-own-default-and-TASK-16-validates-the-unvetted-MiniLM-inversion-model-first.md>
[decision-10]: <backlog/decisions/decision-10 - The-encoder-is-pinned-by-a-local-snapshot-at-an-exact-revision-and-loaded-by-path.md>
[decision-32]: <backlog/decisions/decision-32 - Work-continues-in-environment-B-A-stays-the-reference-and-the-suite-must-pass-in-both-until-TASK-26.md>
[decision-47]: <backlog/decisions/decision-47 - Assume-PANC-will-not-be-obtained-PAN-2012-is-the-evaluation-dataset.md>
[decision-179]: <backlog/decisions/decision-179 - TASK-16-TASK-17-TASK-18-and-TASK-43-close-unrun-at-the-end-of-the-tech-track-the-cascade-is-estimated-from-the-paired-counts-instead-amending-decision-106-item-4.md>
[decision-181]: <backlog/decisions/decision-181 - Environment-A-is-required-only-for-changes-to-code-or-locked-dependencies-other-changes-need-only-environment-B-superseding-decision-32.md>
[TASK-16]: <backlog/archive/tasks/task-16 - Embedding-inversion-test-on-Sentinels-index.md>
[TASK-26]: <backlog/tasks/task-26 - Spike-B-evaluate-gates-2-and-3-for-the-single-environment.md>
[TASK-27]: <backlog/tasks/task-27 - Consolidate-into-the-single-environment.md>
