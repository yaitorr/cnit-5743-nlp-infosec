---
id: decision-113
title: >-
  The d1 alert rule for question-set version 4 is decision-65's weighted sum
  with age discount and decision-66's weights, with q13 at 0 and the two
  overlapping pairs counted once
date: '2026-12-10T03:00:27Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Decision-65 defines the score for question-set version 2 and gives a maximum of 5.6; decision-66 lists q13 at 0.3. Later decisions changed both without superseding them: decision-68 sets q13 to 0, decision-69 counts the pairs q03/q11 and q05/q10 once as the larger of each, decision-83 adds a third ablation, and decision-107 moves the run to question-set version 4 with ids, tags and roles unchanged. docs/alert-rule.md states the result. The alignment review of TASK-13 Track B (2026-12-09) found the two older decisions out of date, and Yai agreed to supersede them. This restates accepted choices; it changes no weight.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
For question-set version 4: score = sum over terms t of w_t * p_t * g, with g = c + (1 - c) * p_age, c = 0.6 and p_age the P(yes) of q01. Each question is one term, except max(p_q03, p_q11) and max(p_q05, p_q10), one term each at weight 0.3 (decision-69). Weights: q06, q09, q14 at 1.0; q04, q07, q15 and the two pair terms at 0.3; q08 and q12 at 0.1; q02 and q13 at 0 (decision-68); q01 enters only through g. The highest score is 4.7 with clear age evidence and 2.82 without. Ablations: q02 at 0.3, no booster (c = 1), q08 at 0.3 (decision-83), each with its own thresholds. A prefix alerts when the score reaches the threshold set on validation negatives (decision-54). docs/alert-rule.md is the written rule; David owns it (TASK-25). Supersedes decision-65 and decision-66; decisions 67, 68, 69, 83 and 84 stand.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
TASK-13 implements this rule unchanged and freezes it before any PAN-2012 test result is read. A run on another question-set version needs a new rule. The one weight revision decision-65 allowed after the alert-alone check still applies (decision-84), and would be recorded as a new decision superseding this one.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Edit decisions 65 and 66 in place: loses the history AGENTS.md asks to keep. Leave them as they are: a reader of decision-66 alone would weight q13 at 0.3.
<!-- SECTION:ALTERNATIVES:END -->

