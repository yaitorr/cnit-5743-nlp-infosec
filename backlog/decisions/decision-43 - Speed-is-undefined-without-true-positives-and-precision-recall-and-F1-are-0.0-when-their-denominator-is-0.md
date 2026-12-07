---
id: decision-43
title: >-
  Speed is undefined without true positives, and precision, recall and F1 are
  0.0 when their denominator is 0
date: '2026-12-07T09:58:18Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Vogt et al. (2021) do not say what speed is without true positives, or what precision and recall are with nothing flagged or no positives. Settled with Yai 2026-12-06.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
speed returns None when there are no true positives; f_latency is then 0.0, as F1 is. Precision, recall and F1 are 0.0 when their denominator is 0, the same rule as scikit-learn's zero_division=0. These are project conventions, labelled as such in docs/latency-metrics.md.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
A table shows speed as undefined rather than a number that reads as "every catch infinitely late". Callers must handle None.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
speed = 0.0: always a float, but misleading. NaN: the project refuses NaN everywhere else, since it hides "could not compute".
<!-- SECTION:ALTERNATIVES:END -->

