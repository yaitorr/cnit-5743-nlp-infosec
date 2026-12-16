---
superseded_by: decision-177
updated_date: '2026-12-16T00:55:54Z'
id: decision-176
title: >-
  TASK-28 counts author groups, not predators, drops the restricted full-split
  row, greys shares under MIN_N and also reports the share and baseline without
  forced cases
date: '2026-12-16T00:51:33Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The architectural review of TASK-28's metric contract found two parts of decision-175 that cannot be carried out as written, and two gaps.
- Distinct predators (item 3): the PAN-2012 loader refuses the test split's predator list on purpose, so no test label can reach an index or threshold (src/grooming_eval/data/pan2012.py, PAN2012.predators). The project's clustering unit is the author group (uncertainty.author_group_of, decision-153), which can be computed over any conversations, the full split included.
- The full split restricted to s <= 50 (item 2) is not on one definition with the capped rows, since its lengths and flags stay uncapped; the Sentinel row on the shared subset is already the like-for-like comparison with d1.
- The plan proposed a new minimum n for greying, while the page already greys rates under report.MIN_N = 10.
- Forced cases (decision-174 item 3) add exactly 1 to both the at-or-after count and the chance expectation, so for Sentinel they push the share and the baseline towards 1 together and hide the gap between them.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Unchanged from decision-175: under a prefix cap, a true positive whose first labelled message lies past the cap is beyond reach, left out of the share and the baseline.
2. No restricted full-split row: Sentinel on the full split is reported as it is, and the comparison with d1 is on the shared subset.
3. Each share carries a Wilson interval labelled as assuming independence, and the number of distinct author groups (conversations sharing any author, transitively) among its measured true positives. No significance test against the baseline.
4. A share is greyed when fewer than report.MIN_N (10) true positives are measured, the page's one rule for small n.
5. Beside the share and the baseline, the same two over the measured true positives that are not forced.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- The metric takes optional opaque group keys and counts groups among the measured true positives, so the script does not repeat the sorting into unmarked, beyond reach and measured.
- The metric takes the evaluation's prefix cap explicitly, from the sweep file, rather than inferring it from the lengths.
- d1 at the 5% target (about 11 measured) is shown with its n, not greyed; d1 at 1% is greyed.
- An author group can join several predators through shared victims or decoys, so the group count is at most the predator count; the report says so.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- Open the test predator list: changes a deliberate loader seam that keeps test labels away from indexes and thresholds.
- Keep the restricted row with a new keyword: adds a row that is still not like for like.
- A separate minimum n for this check: two greying rules on one page.
- Report only the forced count (decision-174): leaves the reader to work out the compressed gap.
<!-- SECTION:ALTERNATIVES:END -->

