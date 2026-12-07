---
id: TASK-30
title: >-
  Write the policy analysis: NCMEC reporting, COPPA, state privacy law, Roblox
  litigation and age assurance
status: In Progress
assignee:
  - '@dbmn2212'
created_date: '2026-12-07T19:44:28Z'
updated_date: '2026-12-07T19:44:35Z'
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
<!-- SECTION:NOTES:END -->
