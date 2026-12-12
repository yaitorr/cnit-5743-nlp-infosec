---
id: decision-124
title: >-
  Step 1 of the Sentinel full-versus-subset check passes on exact true positives
  when d1 reached every positive and on Wilson intervals otherwise, gating only
  the reported points
date: '2026-12-10T11:42:34Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-116 and docs/evaluation-subset.md give step 1's criteria for a run that reached every positive: true positives and recall equal the full split's exactly, the false-positive rate within its Wilson interval. Groups advance at equal shares of their targets (decision-77), so the run reaches every positive only if it reaches nearly its whole target, which decision-106 does not promise. Step 1 has 4 configurations x 4 false-positive targets x 2 slices = 32 cells; at 95 percent each, a chance miss somewhere is likely.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. When the run reached every positive, step 1's true positives and recall equal the full split's exactly; otherwise recall must fall within its 95 percent Wilson interval of the full split's. The false-positive rate must fall within its 95 percent Wilson interval in either case.
2. Only the reported points (decision-76: clipped skewness at the 5 and 1 percent targets, both slices) decide pass or fail. The other cells are reported beside them and do not gate.
3. Step 1 also requires its thresholds, selection counts, near tolerance and near rule to equal the committed full-split rows, so a drift in the cache or noise floor fails as itself, not as an unexplained gap.
4. Corrected precision is reported beside the full split's and does not gate (it has no interval yet).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
A pass or a failure is defined for a run that stops short of every positive, the likely case. Reported points carry the gate, so a chance miss in a secondary cell does not force an investigation on the afternoon of 2026-12-14. Wilson intervals reuse report.Rate.wilson; TASK-37 still owns justifying the interval method for the reported comparison.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Exact equality only (undefined for a partial run). A Bonferroni or Holm correction over all 32 cells (wider intervals, weaker check on the reported points). 99 percent intervals on every cell.
<!-- SECTION:ALTERNATIVES:END -->

