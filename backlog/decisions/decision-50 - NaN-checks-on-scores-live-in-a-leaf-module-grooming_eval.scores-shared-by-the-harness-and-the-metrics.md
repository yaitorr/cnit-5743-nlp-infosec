---
id: decision-50
title: >-
  NaN checks on scores live in a leaf module, grooming_eval.scores, shared by
  the harness and the metrics
date: '2026-12-07T10:07:37Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
grooming_eval.metrics imported nan_positions from the harness, which loads the dataset layer on import (checked in sys.modules) and would make a cycle if the harness ever imports the metrics. Raised by the architectural review; Yai chose 2026-12-07.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
nan_positions moves to src/grooming_eval/scores.py, which imports nothing from the project. The harness and the metrics both import it from there; tests/detector_contract.py does too.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Importing the metrics no longer loads the harness or the dataset layer, and the harness may later depend on the metrics. One NaN rule for the whole project.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
A second NaN check inside the metrics: two copies of the rule. Keep the import: a metrics-to-harness-to-data dependency and a latent cycle.
<!-- SECTION:ALTERNATIVES:END -->

