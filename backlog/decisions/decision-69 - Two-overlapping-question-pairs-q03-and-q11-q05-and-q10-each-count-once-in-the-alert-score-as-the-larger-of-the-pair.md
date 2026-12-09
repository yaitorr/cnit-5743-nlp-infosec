---
id: decision-69
title: >-
  Two overlapping question pairs (q03 and q11, q05 and q10) each count once in
  the alert score, as the larger of the pair
date: '2026-12-08T11:01:13Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Yai's PR 31 review: q03 (GS-01 implicit) and q11 (GS-07), and q05 (GS-03) and q10 (GS-06 implicit), can answer yes on the same evidence because the taxonomy entries overlap. Both questions in each pair are weighted 0.3, so a sum counts one piece of evidence twice, and it shows as two strategies in the reviewer breakdown (TASK-25 AC #6). The questions carry the taxonomy faithfully (decision-61), so the fix belongs in the rule.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
David (2026-12-08): each pair forms one term, max(p) of the pair at weight 0.3, discounted by g like every term. In the breakdown the term goes to the question with the larger answer and the other is shown as overlapping and not counted. Refines decision-65's sum; decision-65 otherwise stands.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Maximum score 4.7 with age evidence, 2.82 without (with q13 at 0, decision-68). Contributions stay exact, since max is taken before weighting. A conversation with both behaviours on separate evidence is undercounted by up to 0.3 per pair. TASK-13 compares sharper no-criteria for these pairs on validation before the wording freezes (note on TASK-13).
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Sum (double count). Average the pair (halves a real single signal). Change the question wording now (unknown whether d1 follows exclusions; tested in TASK-13 instead).
<!-- SECTION:ALTERNATIVES:END -->

