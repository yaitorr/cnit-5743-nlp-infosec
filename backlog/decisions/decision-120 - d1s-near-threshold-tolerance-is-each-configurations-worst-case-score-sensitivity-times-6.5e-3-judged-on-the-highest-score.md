---
id: decision-120
title: >-
  d1's near-threshold tolerance is each configuration's worst-case score
  sensitivity times 6.5e-3, judged on the highest score
date: '2026-12-10T03:46:50Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Sweep rows count conversations whose flag noise could flip, in each configuration's score units (decision-81). d1's rerun noise at batch size 1 was never measured; decision-20 measured up to about 6.5e-3 between batch sizes on MPS float16. No machine time is free to measure it. Chosen by Yai on 2026-12-09 (Track B plan, choice 4).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
near rule highest_score; tolerance = 6.5e-3 times the configuration's bound on how far the score moves when every answer moves by one unit, 1.4 times the sum of its term weights (each term w*g, plus the age term at most 0.4 times the sum): alert-rule 6.58 (about 0.043), q02-promoted 7.0, q08-raised 6.86, no-booster 4.7 (c = 1: the bound is the sum of weights).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The 6.5e-3 is borrowed from a different noise source (between batch sizes, not reruns) and the bound assumes every answer moves the same way at once, so the near counts overstate rather than understate. The rows say so.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Tolerance 0: claims batch size 1 is deterministic, which was not measured. Measuring rerun noise at batch size 1: needs machine time the run is using.
<!-- SECTION:ALTERNATIVES:END -->

