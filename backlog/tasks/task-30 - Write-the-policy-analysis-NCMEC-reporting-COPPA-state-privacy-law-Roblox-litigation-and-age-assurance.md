---
id: TASK-30
title: >-
  Write the policy analysis: NCMEC reporting, COPPA, state privacy law, Roblox
  litigation and age assurance
status: Done
assignee:
  - '@dbmn2212'
created_date: '2026-12-07T19:44:28Z'
updated_date: '2026-12-09T10:56:05Z'
labels:
  - track-policy
  - privacy
milestone: m-2
dependencies: []
documentation:
  - docs/policy-analysis.md
  - >-
    backlog/decisions/decision-90 -
    Every-stored-chat-carries-a-deletion-date-text-of-unflagged-and-review-cleared-chats-is-deleted-90-days-after-scoring-or-review-whatever-the-users-ages-and-only-the-moderation-record-is-kept.md
  - >-
    backlog/decisions/decision-91 -
    The-moderation-record-of-a-cleared-flag-is-kept-so-repeated-reviews-can-show-a-pattern-and-is-not-shared-with-the-user.md
  - >-
    backlog/decisions/decision-92 -
    Every-flag-gets-human-review-and-a-report-to-NCMEC-needs-a-second-independent-review-first-except-where-a-child-is-in-imminent-danger.md
  - >-
    backlog/decisions/decision-93 -
    A-person-cleared-after-a-report-is-not-told-a-report-was-made-unless-they-ask.md
  - >-
    backlog/decisions/decision-94 -
    Each-case-follows-the-stricter-of-the-accused-persons-and-the-childs-state-privacy-law-and-the-strictest-applicable-law-when-a-state-is-unknown.md
  - >-
    backlog/decisions/decision-95 -
    The-policy-analysis-adopts-four-safeguards-proposed-in-review-undo-platform-actions-after-a-cleared-report-keep-overturned-reports-out-of-training-prefer-detectors-that-keep-no-example-text-and-re-check-weights-under-age-bands.md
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
- [x] #1 Each legal claim carries a primary or clearly labelled secondary source with the date it was read
- [x] #2 Covers NCMEC reporting and preservation (2258A as amended by the REPORT Act), COPPA retention and consent, a state-by-state privacy comparison, the Roblox litigation, and age assurance
- [x] #3 States what happens to a person wrongly flagged or wrongly reported, and how the design limits that harm
- [x] #4 Draft recommendations are the policy lead's decisions, each marked with who decided and when, and open questions are listed
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 If code changed: ruff check and pytest pass
- [x] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [x] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [x] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [x] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-07: Claude Code drafted docs/policy-analysis.md at David's direction (policy lead); David reviewed it line by line and made every recommendation. Decisions so far: 90-day deletion date for unflagged and review-cleared chat text (record kept); second independent review before any NCMEC report except imminent harm, with a fresh two-reviewer review on disagreement; cleared person not told unless they ask; follow the accused person's state privacy law, or the strictest applicable when unknown. DoD owner attestation (can explain without help) is David's, not the agent's.

2026-12-08 proposed brief edits (from the alignment review; David agreed to propose them; publishing needs a team member's approval in this PR, decision-55):
1. Section 'Why now'. Now: 'more than 85 federal lawsuits ... consolidated into a single case (MDL 3166)'. Contradicted by: the policy analysis reports about 200 cases plus more than a dozen state and county suits (secondary tracker, Dec 2026). New wording: 'By late 2026, about 200 federal lawsuits over grooming on Roblox and Discord had been consolidated into a single case (MDL 3166), and more than a dozen states and counties had sued Roblox.' Verify the count on the docket before publishing.
2. Section 'The two detectors', closing note. Now: 'every alert goes to a human reviewer; nothing is punished automatically.' Adds David's second-review policy. New wording: '... every alert goes to a human reviewer, and a report to NCMEC needs a second, independent review, except where a child is in imminent danger. Nothing is punished automatically.'
3. Section 'What we'll measure', privacy. Now: asks only what each design needs to keep. Adds David's retention policy. New wording, appended: 'We also set out what the law lets a platform keep (COPPA, the REPORT Act and state privacy law) and recommend a deletion date for every stored chat: 90 days for chats that are not flagged or are cleared at review.'
Also 2026-12-08 (David): stricter of accused's and child's state law applies; four Claude proposals accepted; reviewer deadlock goes to a senior reviewer; benign chats with or without a child get the 90-day date (indefinite adult storage dropped). Tasks 31-34 created for brief items no task covered.

2026-12-08: DoD #5 attested by David (decision card, 05:20 ET), after the walkthrough in project files task-30/dod-walkthrough.md. The agent recorded his attestation; it did not attest. DoD #1: no code changed, ruff and pytest pass. DoD #4: not applicable to a document; sources and read dates stand in.

2026-12-09 (Claude Code, at Yai's direction as reviewer and repo owner, in the PR 34 review): recorded the policy lead's calls as decisions 90 to 95 (deletion date; moderation record kept and unshared; second independent review before a report; cleared person not told; stricter state law; four accepted safeguards), transcribing what David decided on 2026-12-07 and 2026-12-08 without changing it. Ids 85 to 89 are taken on David's TASK-31 to TASK-33 branches. Proposed brief edits 3 and 2 now live in decision-90 and decision-92 (decision-55); edit 1 (the lawsuit count) waits until someone checks the MDL 3166 docket. docs/policy-analysis.md now cites these decisions instead of dated attributions, links every task and decision, and cites TASK-25 for decisions 66, 68 and 83, which are on PR 33 and not yet on main.

2026-12-09 (Claude Code, at Yai's direction): Yai approved brief edits 2 and 3 in PR #34 (decision-55), and they are now published. In 'The two detectors', the closing note now says a report to NCMEC needs a second, independent review except where a child is in imminent danger (decision-92). In 'What we'll measure', the privacy measure now adds what the law lets a platform keep and a 90-day deletion date for chats that are not flagged or are cleared at review (decision-90). The brief's December 9 update line records the change. Edit 1 (the lawsuit count) is not approved and waits for the docket check.

2026-12-09 (Yai's call, written by Claude Code): checking the MDL 3166 docket is optional. Proposed brief edit 1 already gives the count as approximate ('about 200'), so it needs only a team member's approval, not a docket check first. The policy analysis cites the tracker's figures as approximate.

2026-12-09 (Claude Code, at Yai's direction): Yai approved brief edit 1 in PR #34 (decision-55), and it is now published. 'Why now' now reads 'By late 2026, about 200 federal lawsuits over grooming on Roblox and Discord had been consolidated into a single case (MDL 3166), and more than a dozen states and counties had sued Roblox.', followed by the existing sentence on age checks. The count comes from the case tracker and is given as approximate; no docket check (optional). The brief's December 9 update line records it. All three proposed brief edits are now published.

2026-12-09 (Claude Code, at Yai's direction): David checked decisions 90 to 95 in PR #34 and confirmed that each says what he decided, so their accepted status stands.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Wrote the policy analysis (docs/policy-analysis.md). Claude Code drafted it at David's direction; David reviewed it line by line and made every recommendation. Covers NCMEC reporting and one-year preservation (a sent report cannot be withdrawn), what happens to people wrongly flagged or reported, COPPA retention and consent (chat text is personal information; the consent exceptions do not cover it), a 17-state privacy comparison, the Roblox litigation and age assurance. David's policy calls are decisions 90 to 95: every stored chat carries a deletion date (90 days for unflagged and review-cleared chats; only the moderation record kept, unshared); human review of every flag and a second independent review before any NCMEC report except imminent harm (deadlock to a fresh pair, then a senior reviewer); a cleared person is not told unless they ask; the stricter of the accused's and the child's state law applies; four safeguards accepted from review. All three proposed brief edits are approved and published: edits 2 and 3 from decisions 92 and 90, and edit 1, the lawsuit count, given as approximate. Follow-ups: the open questions in section 6, the primary-source checks before the report (TASK-34), and TASK-31 to TASK-34 for brief items no task covered.
<!-- SECTION:FINAL_SUMMARY:END -->
