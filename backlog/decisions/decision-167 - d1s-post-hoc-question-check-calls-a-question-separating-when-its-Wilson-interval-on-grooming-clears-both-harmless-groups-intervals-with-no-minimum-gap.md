---
id: decision-167
title: >-
  d1's post-hoc question check calls a question separating when its Wilson
  interval on grooming clears both harmless groups' intervals, with no minimum
  gap
date: '2026-12-15T18:54:54Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-37 turned the post-hoc per-question check (TASK-13, results/d1_pan2012_question_share.json) into findings the results page and report state: which questions separate grooming from harmless chats, which separate only from harmless test chats, and which say yes on almost everything. Those labels need a rule, and any rule here is chosen after the test read. An agent first proposed requiring a 10-point gap as well as intervals apart; with it only q03 separates, without it q03, q05 and q11 do, and Figure 6 shows q11 clearly apart.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
A question separates grooming from harmless chats when the lower end of its 95% Wilson interval on grooming test chats is above the upper end of both the harmless test and the harmless validation chats' intervals, with no minimum gap; the text gives each gap's size in numbers rather than drawing a line. Shares are compared as exact fractions. A question says yes on almost everything when it does so on at least 80% of both harmless groups and no more often on grooming than on harmless test chats. These are descriptive labels for a check run after the test read: they test nothing and change nothing in the frozen rule (decision-154).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
On PAN-2012, q03 (probes supervision), q05 (gifts or flattery) and q11 (asks to be alone) separate, q03 by far the most; q12 (proposes meeting) separates from harmless test chats but not from validation; q10, q13 and q15 say yes on almost everything. The Wilson intervals treat chats as independent and are too narrow, so 'separates' is generous: it says the gap is not noise at that width, not that it is large. The page computes the labels from the committed file (grooming_eval.d1_results.question_findings), so a rerun updates them.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Intervals apart and a gap of at least 10 points: only q03 separates, but the 10 points is a cut-off chosen after seeing the data and would have to be defended. A relative gap such as a ratio: favours rare questions like q05, whose 4% against 2% doubles. No labels, only the figure: the page and report would make no claim the reader could check against a rule.
<!-- SECTION:ALTERNATIVES:END -->

