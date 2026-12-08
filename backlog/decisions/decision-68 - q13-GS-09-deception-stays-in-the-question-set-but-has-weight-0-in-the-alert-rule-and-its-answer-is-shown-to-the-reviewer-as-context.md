---
id: decision-68
title: >-
  q13 (GS-09 deception) stays in the question set but has weight 0 in the alert
  rule, and its answer is shown to the reviewer as context
date: '2026-12-08T10:59:56Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Yai's PR 31 review: q13 asks d1 to find self-contradictions or clearly feigned interest. d1 sees only the prefix, so the signal can surface only late, and 'feigned' is a judgment even with the whole chat; a 600M model is unlikely to answer it reliably. Yai leaned toward removing it. The policy analysis (TASK-30) relies on q13 to show near-peer posing under age-banded chat.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
David (2026-12-08): keep q13 in the question set (version 2 unchanged; its taxonomy role tag stays 'weighted') but give it weight 0 in the alert rule. Its probability is shown to the reviewer beside the per-strategy breakdown, and it cannot raise or lower an alert. Supersedes decision-66's weight for q13 only; decision-66's other weights stand.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Maximum score falls from 5.6 to 5.3 with age evidence and from 3.36 to 3.18 without. The question set and its hash are unchanged, so decision-60 and decision-64 stand and the brief wording 'one or two per strategy' still holds. d1 still spends one question on q13. TASK-13 keys weights by question id, so it sets q13 to 0.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Remove q13 (Yai's proposal): GS-09 left to reviewers, 14 questions, version 3, a decision superseding decision-60, brief wording changes. Keep q13 at 0.3: rejected because an unreliable late signal would add to the score.
<!-- SECTION:ALTERNATIVES:END -->

