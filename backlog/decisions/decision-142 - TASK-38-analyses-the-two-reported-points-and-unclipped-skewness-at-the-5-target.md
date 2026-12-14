---
id: decision-142
title: >-
  TASK-38 analyses the two reported points and unclipped skewness at the 5%
  target
date: '2026-12-12T14:50:07Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The sweep has four configurations and four targets. A breakdown of every combination would multiply cells without adding to the questions. The reported points were named before the run (decision-76). TASK-11 found unclipped skewness reaching about twice its validation false-positive rate on test, the largest gap, which AC #3 asks to explain.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Analyse clipped skewness at the 5% and 1% targets (the reported points) and unclipped skewness at 5%. Charts show the headline only (clipped skewness, 5%); the tables show all three.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The top-3 mean configurations and the 2.5% and 10% targets are not broken down; the page says so. Adding a point is a change to ANALYSED and a rerun, and the reconciliation checks it against the sweep.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Every swept combination: many more committed cells for points nobody reports. The reported points only: leaves the largest validation-to-test gap unexplained.
<!-- SECTION:ALTERNATIVES:END -->

