---
id: decision-177
title: >-
  TASK-28 builds author groups over validation and test together as decision-153
  does, and greys and intervals each share by its own denominator
date: '2026-12-16T00:55:54Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-176 left two points open, found in the architectural re-check of TASK-28's contract.
- Author groups are transitive components over shared authors, so their count depends on which conversations they are built over. TASK-37 (decision-153 item 2) built them over validation and test together, as the comparison rows keep them.
- decision-176 item 4 greyed "a share" when fewer than report.MIN_N true positives are measured, but the unforced share's denominator (measured minus forced) can be below MIN_N while the measured count is not, most likely for Sentinel at the 1% target; and it did not say whether the unforced share gets an interval.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Restates decision-176, with items 3 and 4 made precise.
1. Under a prefix cap, a true positive whose first labelled message lies past the cap is beyond reach, left out of the share and the baseline.
2. No restricted full-split row: Sentinel on the full split is reported as it is, and the comparison with d1 is on the shared subset.
3. Each share carries a Wilson interval labelled as assuming independence, and the number of distinct author groups among its measured true positives. Author groups are built as decision-153 item 2 builds them: over the evaluation's validation and test conversations together (uncertainty.author_group_of). No significance test against the baseline.
4. Each share, the share and the unforced share alike, is greyed when its own denominator is below report.MIN_N (10), as report.Rate does, and each carries its own Wilson interval.
5. Beside the share and the baseline, the same two over the measured true positives that are not forced.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- "Author groups" means one partition across the page: TASK-37's diagnostics and TASK-28's counts use the same rule.
- The script builds Rate(n_at_or_after, n_measured) and Rate(n_at_or_after - n_forced, n_measured - n_forced) and lets Rate grey and interval each.
- The consequences of decision-176 (group keys and the explicit cap in the metric; d1 at 5% shown with its n; groups at most predators) still hold.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- Groups over the whole test split, or over the measured true positives alone: a different partition from TASK-37's on the same page.
- Grey both shares by the measured count: differs from what Rate shows for the unforced share.
<!-- SECTION:ALTERNATIVES:END -->

