---
superseded_by: decision-15
updated_date: '2026-11-30T23:53:36Z'
id: decision-14
title: >-
  The Sentinel suite runner requires the installed package to equal the checkout
  and fails if the encoder is not the pin
date: '2026-11-30T21:44:53Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Sentinel's conftest.py puts the checkout's src/ first on sys.path, so its suite exercises the checkout, not the installed environment-A package. Measured 2026-11-30: the two are byte-identical today. A passing run against a different encoder revision would not describe environment A.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
scripts/run_sentinel_tests.py compares the installed sentinel against the checkout's src/sentinel byte for byte (ignoring bytecode caches) before running, and exits 1 if they differ. After the run it exits 2 if the revision the Hub name resolved to is not the one pinned in scripts/fetch_encoder.py, even when every test passed. Accepted by the assignee on 2026-11-30.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
A drifted install or a moved Hub head fails loudly instead of producing a misleading pass. The cost is that a Hub update to the encoder, even a harmless one, blocks the script until the pin is deliberately bumped (edit scripts/fetch_encoder.py and the README row; a test keeps them in step). Comparing bytes proves the code is the same, not that its dependencies are.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Trust the install and only print both paths. Warn instead of failing on an encoder mismatch. Rewrite Sentinel's sys.path insert so the install is tested directly (modifies a third-party test setup).
<!-- SECTION:ALTERNATIVES:END -->

