---
updated_date: '2026-12-16T19:19:46Z'
id: decision-179
title: >-
  TASK-16, TASK-17, TASK-18 and TASK-43 close unrun at the end of the tech
  track; the cascade is estimated from the paired counts instead, amending
  decision-106 item 4
date: '2026-12-16T10:12:23Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The tech track ends on 2026-12-16 and the authors move to the report and video (TASK-34). Four Medium tasks were still To Do. decision-106 item 4 already ranked TASK-17 and TASK-18 to drop first if the week ran short; decision-156 already left embedding inversion (TASK-16) as an open question; TASK-43 was conditional on TASK-13 finishing. TASK-13 then found that d1, with question set version 4 and the frozen alert rule, catches 51 of 3,220 grooming conversations (1.6%) at the 5% target on the shared subset, fewer than random flagging would. Each task was weighed against the report and slides drafts and the committed results, aggregates only (results/pan2012_comparison_uncertainty.json, results/d1_pan2012_question_share.json, results/sentinel_pan2012_subset_sweep.json); no raw data was read.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. TASK-18 (cascade) is not run; it is bounded instead. This amends decision-106 item 4, which would have dropped TASK-18 with nothing in its place. From TASK-37's committed paired results at the 5% target on the shared subset: Sentinel catches 738 of 3,220 grooming conversations and flags 169 of 6,286 harmless ones; d1 catches 51 and flags 250; both catch 26 (the first-flag test's both_caught) and both flag 16 (169 minus McNemar's 153 flagged by Sentinel only). A cascade, in which d1 reads only what Sentinel has flagged and an alert needs both, therefore catches at most 26 (0.8%) and flags at most 16 (0.25%) at d1's own threshold. In these counts d1 agrees with 3.5% of Sentinel's catches and 9.5% of its false alarms; that difference is not tested. The cascade alerts no earlier than Sentinel, so it gives up d1's earlier flags (12.2 messages sooner on the 26 both catch). For comparison at a similar or lower false-alarm load, Sentinel alone at its 1% target catches 366 with 65 false flags (results/sentinel_pan2012_subset_sweep.json). A threshold set for d1 as a second stage alone is not tried, and the drafts say so.
2. TASK-17 (calibration) is not run, for time and because calibrating d1 adds little at about 1% adjusted precision. Reviews per 1,000, second reviews, reports sent and reviewer-hours at the operating points we ran are already reported (TASK-11's results page and the report's review-threshold section). One consequence: decision-52's probability cuts (0.02 at k = 50, 0.04 at k = 25) assume calibrated scores, and Sentinel's skewness score is not a probability, so those cuts stay untested; the review threshold rests on the target false-alarm rates of decision-54 instead. David's request for the number of conversations kept under the 90-day and one-year rules (item c of his 2026-12-07 note on TASK-17) is left for him to accept or reassign in the pull request.
3. TASK-16 (embedding inversion) is not run and stays an open question in the report and video, consistent with decision-156. It needs an inversion model nobody has validated and possibly a separate environment, too much risk for the last day.
4. TASK-43 (Sentinel's misses by strategy) is not run. Its premise, d1's yes answers as strategy labels, does not hold: several questions say yes more often on harmless chats than on grooming (q01: 51% of grooming, 63% and 79% of the two harmless groups, at yes >= 0.5; results/d1_pan2012_question_share.json). Whether Sentinel misses tactics unlike its index stays answered only by TASK-38's verbatim-overlap result, which is about repeated lines, not tactics.
5. All four are archived, unrun, with a note pointing here, as TASK-14 was.

Agreed by Yai on 2026-12-16. David is asked to confirm items 2 and 3 in the pull request.

David confirmed items 2 and 3 on 2026-12-16, in PR #70's conversation because #68 had merged. On item 2 he asked that the report name the untested probability cuts as a limitation, and will write that sentence himself. On item 3 he added that inversion is also a consideration for any future deployment and testing. He took the retention count (his item c of 2026-12-07) for his policy section, derived from the review-cost figures already in the report. He approved the proposed brief edit there with that addition on the inversion line, and it was published on 2026-12-16.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- The report and slides state the cascade as a bound from paired counts, not a run, and keep calibration and inversion as limitations.
- No new result file: the figures come from results/pan2012_comparison_uncertainty.json and results/sentinel_pan2012_subset_sweep.json; the one subtraction is cited as Claude's arithmetic.
- README, docs and the results page stop describing these four tasks as planned.
- Proposed brief edit, for a team member to approve in the pull request that carries this decision (decision-55); not published until then. Each item gives the section, what it says now, what contradicts it, and the new wording.
  - Diagram at the top. Now: a Cascade row with a placeholder marker, also named in the diagram's description. Contradicted: the cascade was not run, so no marker can be measured. New (recommended): drop the Cascade row and the cascade from the description.
  - "The two detectors", closing note. Now: "We'll also test a cascade: Sentinel screens everything, and d1 takes a closer look at what Sentinel flags." Contradicted: not run. New: "We also planned a cascade, in which d1 takes a closer look at what Sentinel flags. We did not run it: on our data, the two detectors' paired results show it would catch fewer grooming conversations than either alone."
  - "What each design exposes". Now: "Whether an embeddings-only index or a leaked embeddings file can be turned back into text (Vec2Text) is a stretch goal; if we don't run it, the report names it as an open question." Contradicted: not run. New: "Whether an embeddings-only index or a leaked embeddings file can be turned back into text (Vec2Text) we did not test; the report names it as an open question."
  - "Where the two halves meet". Now: "calibration sharpens this if time allows." Contradicted: calibration was not run. New: "We did not get to calibration."
  - Suggested roles, Yai. Now: "Metrics: ... calibration, and false-positive rates by group." and "the embedding-inversion test as a stretch goal". These record the plan as it was; keep them as history.
  - Milestones. Milestone 3 alongside: "the embedding-inversion test as a stretch goal" (keep as history). Final alongside, now: "calibration and cascade results if time allows." Contradicted: neither was run. New: drop that clause.
  - "Where we stand". Now, an item "If time allows.": "The embedding-inversion test, calibration, and the cascade." Contradicted: experiments have ended. New: rename the item "Not done." and make it "The embedding-inversion test and calibration, named in the report as open questions, and the cascade, bounded from the two detectors' paired results instead of run."
  - Update line: "Updated December 16, 2026: the cascade, calibration and the embedding-inversion test closed unrun at the end of experiments; the cascade is bounded from the two detectors' paired results."
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- Run TASK-18 as specified: costs a day of plumbing across environments for a result the paired counts already bound.
- Run TASK-16 on synthetic text only: the one result that could change the privacy story, but the inversion model is unvalidated and the environment untested; too risky on the last day.
- Run TASK-17 for d1 and Sentinel: little to add at d1's precision, and Sentinel's score is not a probability.
- Run TASK-43 after a per-question diagnostic: the diagnostic already exists (d1_pan2012_question_share.json) and undercuts the premise.
- Leave the four tasks To Do: the board would show work nobody plans to do.
<!-- SECTION:ALTERNATIVES:END -->

