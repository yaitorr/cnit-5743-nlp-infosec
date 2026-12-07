---
id: TASK-22
title: Frame the review burden and operating threshold
status: Done
assignee:
  - '@dbmn2212'
created_date: '2026-11-24T10:36:00Z'
updated_date: '2026-12-07T13:13:22Z'
labels:
  - track-policy
  - pickup-ready
milestone: m-1
dependencies: []
references:
  - docs/review-burden.md
documentation:
  - >-
    backlog/decisions/decision-52 -
    One-missed-grooming-conversation-costs-as-much-as-about-50-unnecessary-reviews-k-50.md
  - >-
    backlog/decisions/decision-57 -
    Plausible-review-capacity-is-10-to-50-reviews-per-1000-conversations-with-25-as-the-working-value.md
  - >-
    backlog/decisions/decision-54 -
    Evaluate-false-positive-rates-of-2.5-5-preferred-and-10-fixed-on-held-out-data-with-1-for-comparison-only.md
  - >-
    backlog/decisions/decision-53 -
    Early-means-within-15-non-empty-messages-so-the-runs-latency-penalty-uses-p-ln3-14.md
type: task
ordinal: 22000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Several tasks need a threshold or a notion of early detection that technical results alone cannot set: false-positive rates are reported at an operating threshold (TASK-15), calibration needs thresholds worth testing (TASK-17), and the early-detection metric weights latency (TASK-10). The policy lead says what a platform could plausibly accept.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Plausible review capacity stated as a range (reviews per N conversations), with assumptions and sources
- [x] #2 Relative cost of a missed positive versus an unnecessary review described, with the reasoning
- [x] #3 Recommendation for what counts as early (how many messages in is early enough), stated as a message count m (non-empty messages) so it can set the latency penalty in TASK-10 via p = ln(3)/(m-1)
- [x] #4 Candidate operating thresholds proposed for TASK-15 and TASK-17 to evaluate, including candidate false-positive rates (for example 1% and 5%) for the TASK-10 detection-rate curve
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Skeleton docs/review-burden.md: review-burden equation, inputs per criterion, each decision left blank with suggested options.
2. Criterion #3 (what counts as early, m) first, since TASK-10 uses it.
3. Criterion #1: review capacity range with sources and stated assumptions.
4. Criterion #2: cost ratio of a missed positive versus an unnecessary review.
5. Criterion #4: candidate operating thresholds and false-positive rates.
6. Record decisions with backlog decision create, then open a PR for review.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Claude Code drafted the structure, arithmetic and evidence in docs/review-burden.md at David's direction (2026-12-05); David made every decision: review capacity 10 to 50 per 1,000 conversations (working value 25; assumptions 5 to 7 minutes per review, 2 reviewers; sources Barrett 2020 and Roblox 2025), cost ratio k = 50 (lowered from 100 for privacy and workload), early anchor m = 15 (p = ln(3)/14, from aggregate counts on the PAN-2012 training split only), and thresholds option B (FPR 2.5%, 5% preferred, 10%, with 1% for comparison only). Acceptance criteria and Definition of Done are not ticked; that is the assignee's call. Still to do: record the decisions with backlog decision create, and open a PR.

2026-12-07: decisions 51-54 recorded from docs/review-burden.md at David's approval (drafted by Claude Code) and linked above. The old 'record the decisions' to-do is done.

2026-12-07 (Claude Code, at Yai's direction as repo owner, after TASK-10 merged): decision-51 here was renumbered to decision-57, content unchanged, because TASK-10's decision-51 reached main first. decision-54's "fixed on train" became "fixed on held-out data": Sentinel's index is built from train, so its threshold comes from a validation carve-out (decision-48; the carve-out moves to TASK-11 in a separate housekeeping PR). docs/review-burden.md and the final summary were updated where they described TASK-10 as still to change: TASK-10 is done, keeps Vogt's default p (decision-41), and the runs apply m = 15. David's values are unchanged.

2026-12-07, later the same day (Claude Code, at Yai's direction): Yai chose the validation carve-out for both detectors' thresholds, so decision-54, the doc and the summary no longer say 'train for d1'.

2026-12-07, review of PR #27 (Claude Code, at Yai's direction as reviewer): fixed references, not David's values. The held-out-threshold citation now points to decision-58 (was decision-48) in the doc and decision-54; decisions 52 and 54 name decision-57 and decision-52 instead of the drafting labels A and B; decision-53 is retitled to say the runs (not TASK-10's default) use p = ln(3)/14 and carries the proposed brief edit for the Vogt reference (decision-55); the doc's Terms no longer say every score runs from 0 to 1 (Sentinel's is a log-ratio); the PANC passage notes decision-47; the 1% row says 'not an operating candidate'. Four questions on the reasoning are left for David in the PR review.

2026-12-07: Yai approved decision-53's proposed brief edit in the PR #27 review (decision-55), and it was published to the brief: the Vogt et al. entry now says latency-weighted F1 is reported at Vogt's penalty setting and at ours (half credit at message 15), and the brief's December 7 update line says so.

2026-12-07: David answered Yai's PR 27 review (Claude Code edited at his direction): testing stage = current offline evaluation on PAN-2012, full deployment much later after tailoring parameters and working through policy, legal, moral and ethical constraints; accept the marginal-vs-total rewording and add a k = 25 comparison cut (k stays 50); the cuts apply to the combined score, with a prevalence caveat; cascade final alert rates are 2.5/5/10% and each stage reports its own rate, the Sentinel screen set in TASK-18. decisions 52 and 54 clarified to match.

2026-12-07, second review round on PR #27 (Claude Code, at Yai's direction): consistency fixes after David's answers, no change to his decisions. Section 2 no longer says section 4 takes the stricter of the k cut and the budget threshold (it tests both; a live platform would take the stricter); the ROC-slope formula is labelled unnecessary reviews per extra catch, the unit k is defined in; decision-57's alternatives say the budget pictures a live small platform, matching section 1; one long line rewrapped; main merged in.

2026-12-07: Final Summary updated by Claude Code at Yai's direction to include David's round-2 answers (combined-score cuts with the prevalence caveat, the k = 25 comparison, the cascade's final alert rates).
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Framed the review burden and operating threshold in docs/review-burden.md, and recorded the decisions as decisions 57, 52, 53 and 54:
- Review capacity for a live small platform is 10 to 50 per 1,000 conversations, with a working value of 25 (decision-57).
- One missed positive costs as much as about 50 unnecessary reviews, k = 50 (decision-52). If the combined score the reviewer sees (TASK-25's output) is a calibrated probability, that is a cut of about 0.02; k = 25 (about 0.04) is reported for comparison. Both cuts are calibrated at PAN-2012's prevalence and must be rescaled before they are used at any other prevalence.
- Early means within m = 15 non-empty messages, so p = ln(3)/14, based only on counts from the training split (decision-53).
- The candidate false-positive rates are 2.5%, 5% (preferred) and 10%, each fixed on held-out data (a validation carve-out of train, for every detector), with 1% for comparison (decision-54). Rates above 2.5% go past decision-57's budget; that is fine because the current testing stage is an offline evaluation where nobody reviews anything. For the cascade (TASK-18) they are its final alert rates, each stage also reports its own rate, and TASK-18 chooses the Sentinel screen.

David made every decision. Claude Code drafted the structure, arithmetic and records at David's direction, and the review fixes at Yai's. The brief's Vogt et al. entry was updated after Yai approved the edit in PR #27 (decision-55). For follow-up: the runs (TASK-11, TASK-13) pass p = p_from_anchor(15) and say so; TASK-10's default stays Vogt's m = 90 for comparison (decision-41). Time to warning in minutes is an open suggestion that hasn't been decided. At David's choice, the duration count reads a single midnight wrap in the HH:MM stamps as the next day (1,047 two-author positives with usable times, median 25 minutes); no decision changes.
<!-- SECTION:FINAL_SUMMARY:END -->
