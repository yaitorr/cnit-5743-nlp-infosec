---
updated_date: '2026-12-16T10:57:02Z'
id: decision-181
title: >-
  Environment A is required only for changes to code or locked dependencies;
  other changes need only environment B, superseding decision-32
date: '2026-12-16T10:48:41Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-32 made every change pass the suite in both environments until TASK-26 settles Spike B. TASK-26 stays open at Low past the end of the tech track (2026-12-16), so that rule would last for good. The remaining work is mostly the report, slides, notebooks, docs and Backlog, which cannot change what either environment computes. Environment A still matters: every committed Sentinel sweep records "environment": "A" in its pins, and Spike B checked only that B gives identical scores on 200 synthetic texts (gates 1a and 1b), not identical flag decisions at TASK-11's operating thresholds (gates 2 and 3, TASK-26). A is therefore the only environment shown to reproduce the reported Sentinel scores.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. A change that touches src/, scripts/, tests/, pyproject.toml, envs/spike-b/pyproject.toml, a uv.lock or .python-version must pass the suite in both environments: uv run --no-project scripts/test_envs.py.
2. Any other change (docs, notebooks, report/, backlog/, results/, README and other markdown) needs only environment B: uv run --no-project scripts/test_envs.py --env B. No test runs the notebook or the figures in either environment (neither installs the notebooks group); their checks are CI's figures workflow, the Pages export and a look at the rendered page.
3. Everything else in decision-32 stands: day-to-day work happens in B, A stays the reference until TASK-26, and version bridges live only in src/grooming_eval/compat.py.

Agreed by Yai on 2026-12-16.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- Pull requests that change no code skip A: its run (about 40 to 50 seconds, measured on 2026-12-16) and, for a contributor without it, building .venv-sentinel and fetching the encoder first.
- A can still break only through a code, dependency or interpreter change, and those are still checked against it, so A keeps reproducing the reported Sentinel scores.
- AGENTS.md ("Environments"), README.md and the docstring of scripts/test_envs.py say which changes need A.
- No brief edit: environments are a technical matter.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- Keep decision-32 as it is: every change runs A, including the ones that cannot affect it.
- Run A only on demand: simpler, but a code change could break A unnoticed until someone tries to reproduce a number.
- Require no local run for non-code changes, since CI runs pytest in the default environment on every pull request: B is still wanted because it is the day-to-day environment with both detectors, and a local run catches a failure before the pull request.
- Retire A (TASK-26, then TASK-27): A is the only environment shown to reproduce the reported Sentinel scores, and the work does not fit report week.
<!-- SECTION:ALTERNATIVES:END -->

