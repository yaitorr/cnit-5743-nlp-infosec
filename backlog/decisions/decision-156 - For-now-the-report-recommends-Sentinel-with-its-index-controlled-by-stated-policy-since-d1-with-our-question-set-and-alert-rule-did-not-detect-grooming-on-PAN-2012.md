---
updated_date: '2026-12-15T14:28:37Z'
title: >-
  For now the report recommends Sentinel with its index controlled by stated
  policy, since d1 with our question set and alert rule did not detect grooming
  on PAN-2012
id: decision-156
date: '2026-12-15T11:58:18Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-149 recommended privacy first (prefer d1, accept any detection gap) because d1 had not run by the report cutoff, so its alternative A (prefer d1 if it detects about as well as Sentinel, else Sentinel under conditions) could not reach an answer. TASK-13 has now run d1, with our question set (version 4) and alert rule, on PAN-2012's decoy conversations: at the 5% target it catches 1.6% of grooming conversations (51 of 3,220) while flagging 4.0% of harmless ones, fewer than random flagging at that rate would catch, and no ablation catches more than random flagging would. Why it scores harmless conversations higher is not measured, so this is a finding about d1 as we configured it, not about d1 as a model. On the same subset Sentinel catches 22.9% at 2.7% (TASK-39); TASK-37's paired comparison is still to run; at a gap this size its direction is not in doubt. The detection gap decision-149 accepted is therefore nearly all of detection. A Sentinel index can be kept as embeddings only (docs/index-retention.md), but whether those embeddings can be inverted is untested (TASK-16 did not run), and there is no time left for new tests.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Alternative A of decision-149, now answerable: the report recommends Sentinel for early detection, on PAN-2012's evidence, with its index controlled by policy the project has already stated rather than by new tests: every stored chat carries a deletion date and the index is rebuilt with overturned cases removed (decision-90, decision-95); the index is saved without text where feasible, as decision-95 prefers, a mitigation whose resistance to embedding inversion is untested; and reviewers see only the assigned case, with explanations off or limited to it (decision-131). The report says plainly that these controls reduce, but do not remove, the central risk: the index is still a store of children's abuse conversations. Privacy first remains the goal, and a design with no stored corpus is the ideal wherever it is feasible, meaning it detects: the recommendation reverts to preferring a detector with no stored corpus once one catches about as much grooming as Sentinel at the same false-alarm rate. Proposed by Yai on 2026-12-15 and accepted the same day after David agreed in PR 63, with two wording edits: scope the d1 finding to our question set and alert rule on PAN-2012, and keep the central risk in view.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The report's recommendation paragraph and policy item 6 describe Sentinel as the recommended detector with those controls, the Trustworthy Computing table scopes d1's result to our configuration, and the inversion question is stated as open; the video slides follow. TASK-24's page, when written, carries this recommendation. The claim rests on PAN-2012, whose 'children' are adult decoys; TASK-37's bootstrap intervals (decision-152) give the size of the gap and its McNemar test its significance. No brief edit is needed: the brief (checked 2026-12-15) names no preferred detector and makes no recommendation; its privacy measure promises only a deletion date, which stands (decision-55).
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep decision-149 (privacy first whatever the gap): rejected, since the measured gap means a platform following it would catch almost nothing. Make the text-free index a precondition: rejected for now, since its privacy benefit depends on an inversion test there is no time to run. Wait for TASK-37 before deciding: rejected as unnecessary for the direction at this gap size; TASK-37 still reports it.
<!-- SECTION:ALTERNATIVES:END -->

