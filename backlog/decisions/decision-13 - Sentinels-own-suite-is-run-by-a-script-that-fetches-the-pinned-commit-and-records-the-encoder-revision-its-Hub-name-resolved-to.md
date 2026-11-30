---
id: decision-13
title: >-
  Sentinel's own suite is run by a script that fetches the pinned commit and
  records the encoder revision its Hub name resolved to
date: '2026-11-30T21:44:52Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-5 AC 3 needs Sentinel's own test suite at the pinned commit to pass in environment A. The installed package ships only src/, not tests/, so the suite must come from a checkout. Its tests load the encoder by Hub name (all-MiniLM-L6-v2), which resolves to the Hub's current head, not our pinned revision; Sentinel cannot take a revision (decision 10). Measured 2026-11-30: 114 passed, 0 skipped, 3 warnings; the cache's refs/main was 1110a243, equal to our pin.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
scripts/run_sentinel_tests.py reads the Sentinel commit from pyproject.toml (the only place it is written), shallow-fetches exactly that commit into git-ignored artifacts/sentinel-src/, runs the suite with the Python of the environment under test (default .venv-sentinel, replaceable with --python), and reports the pytest summary, package versions, and the revision the Hugging Face cache resolved for the Hub name. The suite runs as Sentinel ships it; we record the resolved revision instead of forcing the pinned snapshot into the cache.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The result is only as pinned as the Hub is stable: today the Hub head equals our pin, so the record is faithful, but the suite is not pinned-encoder-by-construction. Needs network on the first run. Sentinel's pytest.ini options (timeout, verbose, showlocals) are unknown without pytest-timeout and give 3 warnings; its 60 s timeout is not enforced, and pytest-timeout is not added because the suite passes in about 5 s without it. Windows is untested.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
README commands only (nothing checks the checkout is at the pin). Reuse uv's git cache (depends on its layout, may lack tests/). Force the pinned snapshot by seeding a throwaway HF_HOME with refs/main (stronger, but a hand-built cache layout).
<!-- SECTION:ALTERNATIVES:END -->

