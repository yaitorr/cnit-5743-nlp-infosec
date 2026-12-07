---
superseded_by: decision-30
updated_date: '2026-12-05T12:48:53Z'
id: decision-29
title: >-
  Spike B's single environment is a separate uv project, d1's locked stack plus
  Sentinel, with the newest sentence-transformers
date: '2026-12-05T12:42:32Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-8 AC 1 needs one environment with sentence-transformers>=4 and transformers>=5.15 without modifying the locked sentinel and d1 extras. Sentinel 2.0.0 declares transformers<5 and its sbert extra sentence-transformers<4, so B needs dependency overrides. A uv override-dependencies in the root pyproject.toml applies to every resolution of the project, so it would also change the sentinel extra.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
B is its own uv project in envs/spike-b/ with its own uv.lock. It depends on the repo package with the d1 extra and on Sentinel at the same commit as the root, and overrides two libraries: transformers pinned to exactly what .venv-d1 locks (5.23.0), so B is d1's environment plus Sentinel, and sentence-transformers>=4 left to resolve to the newest (6.3.0 on 2026-12-05). torch 2.15.0 and numpy 1.26.4 are pinned to match A (comparison conditions, decision-23). Decided by Yai on 2026-12-05, before any comparison was run.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The root uv.lock stays byte-identical, so AC 1 is checked by diff. B is locked and reproducible with uv sync --project envs/spike-b --locked. The test is a jump from sentence-transformers 3.4.1 to 6.x, the version a single environment would actually carry, so it is harder to pass than 4.x would be. Two locks now pin torch and numpy and must be kept in step for as long as the spike lasts.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
A third extra in the root project with override-dependencies: rejected, it bends the sentinel extra. A requirements.txt from uv pip compile --override installed into .venv-spike-b: workable but less idiomatic than a lock. The lowest allowed sentence-transformers (4.x): a gentler test of a version we would not ship. Letting transformers float (5.26.0): B would no longer match the d1 environment it is meant to replace.
<!-- SECTION:ALTERNATIVES:END -->

