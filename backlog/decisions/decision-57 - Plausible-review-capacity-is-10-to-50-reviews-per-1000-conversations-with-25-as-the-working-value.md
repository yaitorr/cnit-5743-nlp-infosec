---
updated_date: '2026-12-07T13:07:28Z'
id: decision-57
title: >-
  Plausible review capacity is 10 to 50 reviews per 1,000 conversations, with 25
  as the working value
date: '2026-12-07T10:48:52Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-15 and TASK-17 need a review budget to turn into a false-positive rate. No source gives reviews per 1,000 conversations directly. (Recorded 2026-12-07 as decision-51; renumbered the same day because TASK-10's decision-51 reached main first. Content unchanged.)
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
A range of 10 to 50 reviews per 1,000 conversations, working value about 25. Assumes 5 to 7 minutes per chat review, about 70 to 95 reviews per reviewer per 8-hour shift, and 2 reviewers. Chosen by David (policy lead) on 2026-12-05; recorded from docs/review-burden.md, drafted by Claude Code at David's direction.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
At low real-platform prevalence, 25 per 1,000 allows an FPR of about 2.5%. At PAN-2012's 2.4% prevalence a perfect detector would use almost the whole budget on true positives.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Sizing to a large trust-and-safety team (Roblox scale) was set aside: the budget pictures a live small platform with a few reviewers (the current testing stage is an offline evaluation where nobody reviews), and no published reviewer counts exist.
<!-- SECTION:ALTERNATIVES:END -->

