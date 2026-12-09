---
updated_date: '2026-12-09T11:01:57Z'
id: decision-97
title: >-
  For clipped Sentinel scores, a flag counts as near the threshold when a log
  ratio sits within tolerance of the clipping cut-off, or when one is above the
  cut-off and the highest score is within tolerance of the threshold
date: '2026-12-09T10:38:48Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The first full TASK-11 sweep counted 147,276 test negatives as near the threshold for clipped skewness at the 5% target. That threshold sits just above 0, and about 97% of negatives tie at exactly 0. The near count assumed a score moves by at most the tolerance under noise (decision-35, decision-81), but clipping has a jump: a log ratio below 0.1 scores 0, one at or above it scores itself. A conversation whose log ratios are all well below 0.1 scores 0 under any noise within tolerance, so its flag cannot flip however close the threshold is to 0. Measured from the private cache: one test conversation has a log ratio within the tolerance (about 2.4e-6) of 0.1.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
evaluation.sweep requires a NearRule: a name plus a function from the tolerance to a NearTest (record, threshold) -> bool. The sweep builds the test from its own near_tolerance, so the tolerance a row records is the one its near counts used, and every row records the rule's name in near_rule (sweep schema 2). The rule has no default: HIGHEST_SCORE (highest_score) fits a score that moves smoothly, and a score that jumps needs its own, so every caller chooses. A rule with a parameter carries it in its name. For clipped configurations, sentinel_run.clipped_near_rule (clipped_cut_off:0.1) builds near_clipped from the cached log ratios: near at any threshold when a log ratio is within tolerance of the cut-off; judged by the highest score when a log ratio is above the cut-off; never near when every log ratio is below it. One constant, CLIP_CUT_OFF (0.1, Sentinel's default), drives the clipped transform, its near rule and the sweep meta's clip_cut_off. Chosen by Yai at TASK-11 checkpoint 4; the near_rule field at Yai's request.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Clipped near counts at the threshold just above 0 fall from 2,631 positives and 147,276 negatives to 61 and 585 for skewness, and to 0 and 1 for top3_mean, on the full test split. The rule is conservative for skewness, which stays 0 under 10 messages even above the cut-off: such chats still count as near. Unclipped configurations keep the highest-score rule, exact for top-k means and approximate for skewness. Other detectors (d1, the cascade) pass their own NearTest if their scores jump.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep the highest-score rule and explain the tie in the docs and notebook: rejected, since the count would not measure fragility. Shift every log ratio up and down by the tolerance and count flags that differ: exact for monotone aggregators and gave 0 for clipped skewness, but skewness is shift-invariant, so for unclipped skewness it would report no fragility at all.
<!-- SECTION:ALTERNATIVES:END -->

