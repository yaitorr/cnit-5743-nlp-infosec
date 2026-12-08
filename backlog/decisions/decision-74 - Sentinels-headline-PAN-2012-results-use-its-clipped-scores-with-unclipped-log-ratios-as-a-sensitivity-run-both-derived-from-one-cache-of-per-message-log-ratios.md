---
id: decision-74
title: >-
  Sentinel's headline PAN-2012 results use its clipped scores, with unclipped
  log ratios as a sensitivity run, both derived from one cache of per-message
  log ratios
date: '2026-12-08T14:49:07Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-24 withdrew the note that TASK-11 chooses its threshold on unclipped scores and left the choice to TASK-11. Sentinel as shipped clips twice: a log ratio at or below 0 scores 0.0, and a score below min_score_to_consider (0.1) becomes 0.0. TASK-11 AC #2 asks for the default skewness run. Chosen by Yai, 2026-12-08.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The run scores every message once with the log-ratio similarity_formula and min_score_to_consider=-inf, and caches the per-message log ratios in results/private/. Clipped scores, as Sentinel ships them, are derived from the cache and are the headline (the default run of AC #2). Unclipped log ratios are reported as a sensitivity run. A test checks the derived clipped score equals Sentinel's own. Aggregators and thresholds are applied afterwards, so no model is re-run.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The headline is Sentinel as deployed; the sensitivity run shows what the clip hides. The sweep doubles to cover both. With clipped scores many chats tie at 0.0, so the validation rate reached can sit well under the target; it is reported. With unclipped scores, skewness's 0.0 below 10 messages lies inside the score range, so a threshold at or below 0 would flag every short chat at message 1; the sweep reports any such threshold.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Clipped only: fewer rows, but the clip's effect stays invisible. Unclipped only: no ties, but not Sentinel's default, and the skewness floor misbehaves.
<!-- SECTION:ALTERNATIVES:END -->

