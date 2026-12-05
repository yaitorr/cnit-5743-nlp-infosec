---
id: decision-15
title: >-
  The Sentinel suite runner reports failures with distinct exit codes and labels
  its encoder line as the cache's main ref after the run
date: '2026-11-30T23:53:30Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Decision 14 had the runner exit 1 when the installed package differs from the checkout and 2 when the encoder is not the pin. The adversarial code review on 2026-11-30 showed these overlap pytest's own codes (1 failed, 2 interrupted) and argparse's usage error (2), so a caller could not tell them apart. It also showed the encoder line reads the Hub cache's main ref after the run, which does not prove the suite loaded that copy in this run.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
scripts/run_sentinel_tests.py passes pytest's own exit code through when the suite fails, exits 10 when a precondition fails (missing environment, bad pin, checkout or install mismatch, modified checkout), and exits 11 when the suite passed but the encoder is not the pin. The encoder line is worded as the cache's main ref after the run, and docs/sentinel-environment.md lists the gap. pytest's final line is printed as it is instead of being parsed into counts. Accepted by the assignee on 2026-11-30 (distinct codes, reword and document, drop the summary parser). Keeps everything in decision 14 except its exit numbers.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
A caller can tell a failing suite from a refused run from an unpinned encoder. Nothing in the script proves which encoder copy the process loaded; that needs an offline run against a seeded cache (candidate for Spike B). Printing the raw line means no counts are computed, so the recorded counts are copied from it by hand.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep exit 1 and 2 and drop the claim that 2 is distinct. Detect a stale ref by its write time (unreliable online). Run the suite offline against a cache seeded from the pinned snapshot (stronger, a larger change). Keep and harden the summary parser.
<!-- SECTION:ALTERNATIVES:END -->

