---
superseded_by: decision-113
updated_date: '2026-12-10T03:00:30Z'
id: decision-65
title: >-
  d1's alert score is a weighted sum of its answers, discounted to 60 percent of
  each term when there is no age evidence
date: '2026-12-07T13:44:28Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-25 needs one score per prefix from d1's 15 answers (question-set version 2) that splits by strategy (AC #6), lets age boost but never gate (decision-27), and lets explicit signals count most (decision-26). An alignment review found that a max of the explicit signals and an averaged rest diluted weighted signals and did not split cleanly, and that a capped age multiplier would give a minor case and adult cybersex the same score when the explicit answer is near 1.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
David chose on 2026-12-07: score = sum of w_q * p_q * g over the questions, with g = c + (1 - c) * p_age and c = 0.6, where p_age is q01's probability. A prefix alerts when the score reaches the decision-54 threshold. The rule is written in docs/alert-rule.md; TASK-13 implements it unchanged as D1Detector's combine plus a contributions function. The rule is defined for question-set version 2 only.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Each question's term is its contribution, and the age share of each term can be shown on its own. Age alone adds nothing when no other question fires. The score is not a probability: TASK-17 calibrates it before decision-52's cuts apply, and the calibrated score does not split into contributions. Whether one explicit signal alerts alone depends on the threshold, so TASK-13 checks it on the validation carve-out: the per-question median answers of validation negatives, with one alert-driving question set to 0.9, with and without age evidence. If it misses a threshold, David revises the weights once, before any test result; then the rule is fixed. TASK-25 now depends on TASK-12.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
max(strongest explicit signal, weighted average of the rest): dilutes weighted signals and does not split by strategy. Noisy-OR: probabilistic but not additive. A capped age multiplier: saturates exactly on PAN-2012's hard negatives.
<!-- SECTION:ALTERNATIVES:END -->

