---
id: decision-17
title: >-
  The fetch scripts share their download and pin-check code in
  scripts/_hf_pin.py
date: '2026-12-04T14:50:14Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
fetch_encoder.py (environment A) and fetch_d1.py (environment B) need the same download and "is every file at the pinned commit" logic. They cannot be one script today: each check() imports a different model stack, so their PEP 723 headers pin different huggingface_hub majors (0.36.2 and 2.4.0 in uv.lock). The shared functions work with either major (round-trip test passes against both).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The two functions live in scripts/_hf_pin.py, imported lazily from each script; each script keeps its constants and its own check(). The hygiene tests run for both scripts. Merging the scripts and unifying the pins is deferred until Spike B (TASK-8) decides whether one environment is adopted.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
No duplicated plumbing, and merging later is easy. Touches the merged TASK-4 script (behaviour checked end to end, existing tests unchanged). The helper is two plain functions, not the dataclass first planned, so the scripts keep the module constants that run_sentinel_tests.py and the Sentinel smoke test already read.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Copy fetch_encoder.py and note the duplication: smallest change, two scripts to keep in step. One parameterised script: cannot declare two dependency sets in one PEP 723 header. Put the helper in src/grooming_eval: the scripts run under uv run --no-project, so the package is not installed.
<!-- SECTION:ALTERNATIVES:END -->

