---
updated_date: '2026-12-15T15:54:41Z'
id: decision-160
title: >-
  Decision-159's held-fixed groups are chosen by an order-free rule, the design
  effect compares like with like, and a left-out first-flag difference follows
  decision-158's cutoff
date: '2026-12-15T15:54:22Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-159 holds the largest author groups fixed in TASK-37's bootstrap and reports every estimate with them left out. The architectural, quality and code reviewers of its implementation found three things it does not settle. (1) The design effect, decision-152 item 4's width(fixed)^2 / width(Wilson)^2, compares a bootstrap that no longer varies the held conversations with a Wilson interval that treats all of them as independent draws; on a synthetic world merging 40 test negatives into one community lowered the false-positive design effect from 2.15 to 1.33, so the number reads as milder clustering exactly where clustering is worst. (2) A left-out quantity can be undefined or rest on too little: leaving the held groups out can leave a slice's first-flag difference with fewer than decision-158's 15 shared-catch author groups, or none, and the code reported it anyway or stopped the run with a message about a "round". (3) Holding a group in one sampling group holds it in all it reaches, and the first implementation chose sampling group by sampling group in a fixed order, so the order could change the held set: a reviewer built a case where it held two groups and one sufficed.

Timing: settled after the preflight on the real data (counts only: one group held, 1,285 test negatives and 1 validation negative, the rest 118.3 effective groups) and before any bootstrap round, flag rate inside or outside the held group, or left-out value was computed.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Choosing the held groups (amends decision-159 item 1): a sampling group is a candidate while its resampled groups are below 30 effective groups and holding some number of its largest remaining author groups would bring them to 30. Repeatedly, take the candidate furthest below 30 (ties in Group order) and hold its largest remaining author group (ties by group number), whole and in every sampling group it reaches; stop when there is no candidate. One hold may lower the effective number on the way to 30 (sizes 50, 20, 20 and 30 singletons need all three held), so a hold is judged by whether 30 can be reached, not by the next step. The result does not depend on the order sampling groups are listed in. A sampling group still below 30 at the end sends the method back to the assignee (decision-152 item 2).
2. Design effect (amends decision-152 item 4 when a group is held): the Wilson interval it divides by is computed on the resampled conversations only, the counts without the held ones, so both widths leave the held variation out. The committed count over every conversation, and its Wilson interval, are kept beside it.
3. Left-out values (amends decision-159 item 4): the left-out first-flag difference is computed only where its own shared catches at 5%, with the held groups left out, come from at least 15 author groups (decision-158), and the counts it rests on are stored; otherwise it is not testable. A slice with no positives or no negatives once the held groups are left out stops the run with a message naming the left-out sensitivity.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- On PAN-2012 the held set is the same one community: no positive is held, and its 1,285 test negatives are fewer than either slice's negatives.
- The result fields are renamed from left_out to without_held, since left_out already means unreadable and failed conversations (Sampling.left_out, decision-122). The diagnostic keeps decision-153 item 3's strata and spanning over every author group and adds how many author groups were held and the held conversations per slice.
- The rule in item 1 holds at least as few groups as holding per sampling group in a fixed order could, but is not guaranteed to be the smallest set; finding that is a search no rerun needs.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
(1) Keep sampling-group-by-sampling-group passes in Group order: deterministic, but the order is arbitrary and can hold more than needed. Search for the smallest held set: exact, but combinatorial and harder to explain. (2) Report no design effect for rates that include held groups: loses decision-152 item 4's number on test negatives, where it matters most. Keep it over every conversation with a label: the number would still mislead anyone who reads it alone. (3) Record an undefined left-out value as missing without a cutoff: reports a first-flag mean over too few groups, which decision-158 forbids for the main estimate. Stop the run on any undefined left-out value: a sensitivity would block the main result.
<!-- SECTION:ALTERNATIVES:END -->

