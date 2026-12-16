---
id: decision-183
title: >-
  The comparison's files are paired by one contract and by the digest of every
  file a derived result names, the page withholds every paired section on a
  mismatch, and a test over the committed results is the guard
date: '2026-12-16T16:47:22Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-42 puts Sentinel and d1 side by side on the subset they both read. The page and the report figures read several committed files (both comparison sweeps, the whole-split sweep, the subset check and its two step sweeps, the uncertainty result, the placement rows); nothing tied them together, so a rerun of one could pair numbers from different samples or thresholds without anyone seeing it.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Two comparison sweeps pair only if both are the COMPARISON evaluation with equal Sampling, one Grid and the same reported targets (evaluation.check_paired, which scripts/comparison_uncertainty.py also calls). Every derived result that names its inputs is checked against the SHA-256 of their committed bytes (pairing.check_sources): the uncertainty result's sources, and the subset check's full, comparison and step sweeps. With the whole subset check committed, both step sweeps are required, since the check cannot be verified without them; without a check they are not read. results/*.json are checked out with LF line endings (.gitattributes) so the byte digests hold on any machine. On any mismatch the page shows a danger callout listing the problems and every paired section shows a Withheld note instead of numbers. A pytest over the committed results fails on the same mismatch, which also covers the report figures drawn outside the notebook.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
A rerun that changes one file without the files derived from it fails CI and blanks the paired sections rather than publishing a mismatched pair. Rerunning a sweep means rerunning what was computed from it. The rule lives in tested code (evaluation, pairing), not the notebook.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Page callout only: the report figures would still draw a mismatched pair. Hiding only the affected section: other sections read the same pair. Checking step sweeps by evaluation alone: a rerun with the same evaluation would pass. Comparing re-serialised text instead of bytes: depends on the writer's formatting staying fixed.
<!-- SECTION:ALTERNATIVES:END -->

