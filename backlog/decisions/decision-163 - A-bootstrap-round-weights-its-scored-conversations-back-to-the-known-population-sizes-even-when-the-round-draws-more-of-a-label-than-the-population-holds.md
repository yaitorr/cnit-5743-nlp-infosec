---
id: decision-163
title: >-
  A bootstrap round weights its scored conversations back to the known
  population sizes, even when the round draws more of a label than the
  population holds
date: '2026-12-15T16:52:18Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Corrected precision, F-latency and reviews per 1,000 weight each scored conversation of a label back to the population as population / scored (decision-115, decision-92). The shared kernels refuse a scored count above the population, a check written for an observed sample. A bootstrap round draws author groups with replacement, so its weighted count of a label can exceed the population: on PAN-2012 the first run on the real data stopped when a round weighted 3,802 positives against a population of 3,737 (the largest positive author group has 256 conversations). The synthetic test worlds never reached it, since their populations are far larger than their samples.

Timing: settled after a run on the real data stopped at that check, before any result was written or seen.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Each round keeps the observed formula: tp x population / scored per label, with that round's weighted counts. The population sizes are known exactly, so every round is calibrated to them and the interval does not vary them (a ratio estimator).
2. A round's weighted scored count may therefore exceed the population; the kernels accept it only when the caller says the counts are a resampled round. For an observed sample the check stays: a scored count above the population is still an error.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- reviews_per_thousand and population_estimate_from_counts take a keyword marking resampled counts; TASK-37's bootstrap rounds pass it, the observed facts and the sweep do not.
- A label with no scored conversation is still an error in either case.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Fix the sampling fraction at the observed one in every round (Horvitz-Thompson weights): the estimated population size would rise and fall with how many conversations a round draws, widening the intervals with variation that is not there, since the sizes are known. Cap the weighted count at the population: biases the rounds that draw most.
<!-- SECTION:ALTERNATIVES:END -->

