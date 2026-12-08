---
id: TASK-30
title: >-
  Write the policy analysis: NCMEC reporting, COPPA, state privacy law, Roblox
  litigation and age assurance
status: In Progress
assignee:
  - '@dbmn2212'
created_date: '2026-12-07T19:44:28Z'
updated_date: '2026-12-08T10:03:28Z'
labels:
  - track-policy
  - privacy
milestone: m-2
dependencies: []
documentation:
  - docs/policy-analysis.md
priority: high
type: docs
ordinal: 29000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The project brief gives the policy lead the policy analysis (COPPA, the Roblox litigation, age-assurance mandates, NCMEC reporting) and asks what a review threshold means for kids, for the people wrongly flagged, and under the law. This task writes that analysis in docs/policy-analysis.md: the legal pressure on platforms, what reporting and preservation require, what happens to someone wrongly flagged, retention under COPPA and state privacy law (state-by-state), age assurance, and draft recommendations. It serves the brief's three questions (how early, who is wrongly flagged, what is retained). The final report reuses it; TASK-24 builds the index-vs-d1 privacy comparison on the same retention analysis.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Each legal claim carries a primary or clearly labelled secondary source with the date it was read
- [ ] #2 Covers NCMEC reporting and preservation (2258A as amended by the REPORT Act), COPPA retention and consent, a state-by-state privacy comparison, the Roblox litigation, and age assurance
- [ ] #3 States what happens to a person wrongly flagged or wrongly reported, and how the design limits that harm
- [ ] #4 Draft recommendations are the policy lead's decisions, each marked with who decided and when, and open questions are listed
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-07: Claude Code drafted docs/policy-analysis.md at David's direction (policy lead); David reviewed it line by line and made every recommendation. Decisions so far: 90-day deletion date for unflagged and review-cleared chat text (record kept); second independent review before any NCMEC report except imminent harm, with a fresh two-reviewer review on disagreement; cleared person not told unless they ask; follow the accused person's state privacy law, or the strictest applicable when unknown. DoD owner attestation (can explain without help) is David's, not the agent's.

2026-12-08 proposed brief edits (from the alignment review; David agreed to propose them; publishing needs a team member's approval in this PR, decision-55):
1. Section 'Why now'. Now: 'more than 85 federal lawsuits ... consolidated into a single case (MDL 3166)'. Contradicted by: the policy analysis reports about 200 cases plus more than a dozen state and county suits (secondary tracker, Dec 2026). New wording: 'By late 2026, about 200 federal lawsuits over grooming on Roblox and Discord had been consolidated into a single case (MDL 3166), and more than a dozen states and counties had sued Roblox.' Verify the count on the docket before publishing.
2. Section 'The two detectors', closing note. Now: 'every alert goes to a human reviewer; nothing is punished automatically.' Adds David's second-review policy. New wording: '... every alert goes to a human reviewer, and a report to NCMEC needs a second, independent review, except where a child is in imminent danger. Nothing is punished automatically.'
3. Section 'What we'll measure', privacy. Now: asks only what each design needs to keep. Adds David's retention policy. New wording, appended: 'We also set out what the law lets a platform keep (COPPA, the REPORT Act and state privacy law) and recommend a deletion date for every stored chat: 90 days for chats that are not flagged or are cleared at review.'
Also 2026-12-08 (David): stricter of accused's and child's state law applies; four Claude proposals accepted; reviewer deadlock goes to a senior reviewer; benign chats with or without a child get the 90-day date (indefinite adult storage dropped). Tasks 31-34 created for brief items no task covered.
<!-- SECTION:NOTES:END -->
