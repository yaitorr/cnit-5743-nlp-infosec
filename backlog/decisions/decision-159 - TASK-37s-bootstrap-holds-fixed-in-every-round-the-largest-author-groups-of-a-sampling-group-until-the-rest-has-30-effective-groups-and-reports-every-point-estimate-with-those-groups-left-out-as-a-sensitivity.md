---
id: decision-159
title: >-
  TASK-37's bootstrap holds fixed, in every round, the largest author groups of
  a sampling group until the rest has 30 effective groups, and reports every
  point estimate with those groups left out as a sensitivity
date: '2026-12-15T15:20:00Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-152 item 2 lets the bootstrap run only if every sampling group has at least 30 effective author groups ((sum of sizes)^2 / sum of sizes^2); otherwise the method returns to the assignee. TASK-37's preflight on the real data (counts only) found the test negatives at 21.2 effective groups: 6,286 conversations in 4,471 author groups, one of which holds 1,285 of them (plus 1 validation negative). A counts-only diagnosis showed that group is real, not an artifact of the grouping rule: 516 distinct authors, all PAN-2012 anonymized 32-character hex ids, none in any grooming conversation; no single hub (the busiest five are in 374, 146, 129, 120 and 100 of its conversations, and removing them still leaves a joined core of 894); 619 of its conversations have one author. It reads as a community of regulars whose flags are likely correlated. Test positives (50.6) and validation negatives (4,095.6) pass.

Timing: this is decided after the preflight's counts and the diagnosis, and before any flag rate inside or outside the community, any bootstrap round or any paired difference has been computed.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Within each sampling group, author groups are held fixed largest first (ties by group number) until the remaining groups' effective number reaches 30 (decision-152 item 2's bar, unchanged). An author group held fixed in one sampling group is held fixed whole, in every sampling group it reaches. On the PAN-2012 comparison this holds one group: the 1,285 test negatives and 1 validation negative.
2. In every round a held-fixed group's conversations are included exactly once (weight 1); every other author group is resampled as decision-153 says. Both detectors still re-choose their thresholds on the drawn validation negatives each round.
3. The intervals therefore do not include the variation that comes from the held-fixed groups. The results file and the page say so, beside the intervals, with how many conversations were held fixed in each sampling group.
4. Sensitivity: every point estimate at the reported points (both detectors, both targets, both slices) and every paired difference that runs is also computed once with the held-fixed groups left out entirely, thresholds re-chosen on the remaining validation negatives. It is reported beside the main estimate, so a reader sees whether a conclusion rests on that community. It is a point estimate, with no interval and no verdict.
5. The committed diagnostic adds, for each sampling group, the conversations held fixed and the effective number of the remaining groups. Counts only.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- Applies decision-152 item 2 instead of returning to the assignee on every future run: the rule is mechanical and decided before any outcome was seen.
- uncertainty.py: the draw keeps held-fixed groups at weight 1; GroupDiagnostic gains the held-fixed count and the remaining effective number (enough is judged on the remaining); ComparisonUncertainty gains the left-out sensitivity. The file's schema stays 2, since no schema-2 file has been committed.
- decisions 155 and 158 are unchanged. The first-flag test involves positives only, which have no held-fixed group here.
- The leave-out estimates treat the community's chats as if they behaved like the rest of the test negatives when scaling to the test population (decision-115); the page states that.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
(a) Run at 21.2 effective groups: a percentile bootstrap with about 21 effective clusters is unreliable, and lowering the bar after seeing the number is post hoc. (b) Wilson intervals with a design-effect bound for every false-positive quantity, bootstrap for the positive side only: defensible, but two methods and no interval for the paired false-positive test. (c) Drop the busiest authors' links (39.2 effective groups without the top five): discards real links. (d) Hold fixed only the one group named by hand: same effect here, but not a rule that a rerun would apply on its own.
<!-- SECTION:ALTERNATIVES:END -->

