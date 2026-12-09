---
id: TASK-25
title: Define how strategy signals combine into a conversation-level alert
status: Done
assignee:
  - '@dbmn2212'
created_date: '2026-12-05T11:13:40Z'
updated_date: '2026-12-09T10:20:08Z'
due_date: '2026-12-13'
labels:
  - d1
  - track-both
milestone: m-1
dependencies:
  - TASK-21
  - TASK-12
references:
  - docs/grooming-taxonomy.md
documentation:
  - >-
    backlog/decisions/decision-65 -
    d1s-alert-score-is-a-weighted-sum-of-its-answers-discounted-to-60-percent-of-each-term-when-there-is-no-age-evidence.md
  - >-
    backlog/decisions/decision-66 -
    The-alert-rules-weights-are-set-by-hand-from-the-taxonomy-roles-before-any-result-explicit-1.0-weighted-0.3-meeting-and-app-switch-0.1-direct-age-and-location-asks-0.md
  - >-
    backlog/decisions/decision-67 -
    The-alert-rule-requires-no-co-occurrence-or-order-between-strategy-signals.md
  - docs/alert-rule.md
  - >-
    backlog/decisions/decision-68 -
    q13-GS-09-deception-stays-in-the-question-set-but-has-weight-0-in-the-alert-rule-and-its-answer-is-shown-to-the-reviewer-as-context.md
  - >-
    backlog/decisions/decision-69 -
    Two-overlapping-question-pairs-q03-and-q11-q05-and-q10-each-count-once-in-the-alert-score-as-the-larger-of-the-pair.md
  - >-
    backlog/decisions/decision-83 -
    The-alert-rule-reports-a-third-ablation-media-progression-q08-at-weight-0.3-instead-of-0.1-because-age-banded-chat-may-make-app-and-media-switching-a-stronger-signal.md
  - >-
    backlog/decisions/decision-84 -
    If-the-one-weight-revision-still-leaves-an-explicit-signal-unable-to-alert-alone-the-alert-rule-stays-as-it-is-and-the-miss-is-reported-as-a-finding.md
priority: high
type: task
ordinal: 25000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
d1 answers one question at a time, and the taxonomy (docs/grooming-taxonomy.md, TASK-21) gives each strategy form a role: alert-driving, weighted or context-only. No task yet defines the rule that turns those per-question probabilities into one conversation-level score and alert. TASK-13 AC #2 needs the rule fixed before test results are seen, and TASK-17 calibrates whatever the reviewer queue sees, so the rule has to exist first. It came out of the PR 17 review; the open questions are listed in the taxonomy's Open questions section and in the comment on TASK-17. This task designs the rule only. Running d1 stays in TASK-13, calibration in TASK-17, and combining Sentinel with d1 in TASK-18. Either author can take it: the policy side decides what may alert alone and what only counts alongside others, the technical side checks the rule can be computed on each prefix of a conversation.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 A written rule states its inputs (per-question probabilities tagged with strategy ID and form, plus the roles from the taxonomy) and its output (a score per prefix and an alert decision), and says which signals can alert alone and which count only alongside others
- [x] #2 The rule says whether co-occurrence or order is required (for example a meeting proposal only after a sexualization or secrecy signal), and how age evidence enters: as a booster of other signals rather than a gate (position from the PR 17 review, for David to confirm), with the reason, including how the explicit alert-driving forms (GS-04, GS-06, GS-10) behave when there is no age evidence, since adult-only chats are PAN-2012's hard negatives
- [x] #3 The rule says that context-only signals never contribute to the score on their own, says whether a signal such as age may change the weight of other signals, and names the ablation (with versus without it) that tests promoting GS-01's explicit form to weighted
- [x] #4 The rule uses only the messages seen so far, so it can be scored on every prefix for TASK-10, and says how weights are set given that PAN-2012 has no strategy labels (set by hand, or fit on train from conversation-level labels)
- [x] #5 The rule is written and committed before any d1 test result is seen, as TASK-13 AC #2 requires, and reviewed by the author who did not write it
- [x] #6 The rule's output exposes each strategy's contribution to the combined score on every prefix (so the rule has to be decomposable), so a reviewer sees the combined score and which strategies drove it
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 If code changed: ruff check and pytest pass
- [x] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [x] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [x] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [x] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Write the rule in docs/alert-rule.md (inputs, score, weights, age discount, alert, ablations, privacy) and record decisions 65-67.
2. David reads it; checkpoint.
3. Yai reviews the rule before any d1 test result (AC #5); open a PR stacked on PR 31.
4. TASK-13 implements it unchanged (combine + contributions) and checks on the validation carve-out whether one explicit signal alerts alone.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-07 (Claude Code at David's direction): plan checked by an alignment reviewer before it went to David. Its findings changed the draft: a capped age multiplier and a max(explicit, averaged rest) shape were dropped; a logistic-fit comparison was dropped (overlaps the threshold set, decision-58); the rule pins question-set version 2, so TASK-25 now depends on TASK-12; whether an explicit signal alerts alone is checked by TASK-13 on validation. David chose: weighted sum with age discount (decision-65), hand-set weights (decision-66), no order (decision-67), rule here and code in TASK-13. Not covered by any task: a wider weight sensitivity analysis; a direct PAN-2012 count of GS-01 asks in positives vs negatives.

2026-12-07 second alignment review (before the PR): decision-67's window claim corrected; rule page clarified (strategy shares, calibration not additive, weights keyed by id, age lifts background, no-booster ablation measures the sting artifact, ablations never change the rule, single-author reporting per decision-56). David chose: realistic alert-alone probe with one revision before test; keep the rule and have TASK-15 report false-positive rates by chat length; uncovered checks (weight sensitivity, GS-01 count) noted only, no new task.

2026-12-08 (David, from Yai's PR 31 review): q13 weight 0, shown to the reviewer as context (decision-68). docs/alert-rule.md updated; maximum score now 5.3 / 3.18.

2026-12-08, from the PR 31 review (Yai and David): q03/q11 and q05/q10 can answer yes on the same evidence, because GS-01 implicit and GS-07, and GS-03 and GS-06 implicit, overlap in the taxonomy. The rule should not count one piece of evidence twice, so each pair counts once as the larger of the two (decision-69), and the per-strategy breakdown (AC #6) shows the uncounted answer as overlapping.

2026-12-09 (Claude Code, at Yai's direction as reviewer and repo owner): ticked AC #1-#6 and DoD #1-#4 on David's behalf, with evidence. AC #1-#4 and #6: docs/alert-rule.md states the inputs and output, which signals are meant to alert alone (checked on validation by TASK-13, decision-84), no co-occurrence or order (decision-67), age as a booster with the explicit forms at 60% without age evidence (decision-27, decision-65), context-only at weight 0 and the GS-01 ablation, prefix-only scoring and hand-set weights (decision-66), and exact per-strategy contributions. AC #5: the rule was committed before any d1 test result, and Yai, who did not write it, reviewed it in PR #33 (two rounds; ablation 3 and the missed-revision rule became decision-83 and decision-84). DoD #1: ruff passes; scripts/test_envs.py passes in environments A and B (653 passed, 4 skipped for missing data). DoD #2: no data or chat text; the hygiene tests pass. DoD #3: the page was rendered with GitHub's markdown renderer: one h1, every decision and task label is a link, no bare labels, the table and score block render. DoD #4: no run yet; the rule's constants, the question-set version (3, hash-pinned) and the thresholds' source are on the page, and TASK-13 records the version with each run. Not ticked: DoD #5 is David's attestation, so the task stays In Progress until he ticks it and marks it Done.

2026-12-09: David attested DoD #5 (can explain the decisions without help) after a walkthrough of decisions 65-69, 83 and 84, the alert-alone probe, the ablations and the limits. Ticked by Claude Code at David's word.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
docs/alert-rule.md defines how d1's 15 yes/no answers combine into one conversation-level alert score: a weighted sum of yes-probabilities (decision-65) with hand-set weights from the taxonomy roles, fixed before any result (decision-66: explicit 1.0, weighted 0.3, meeting and app-switch 0.1, direct age and location asks 0), an age discount to 60% without age evidence (decision-65), no order or co-occurrence (decision-67), q13 at weight 0 shown to reviewers (decision-68), and overlapping pairs counted once (decision-69). TASK-13 checks on validation whether one explicit signal alerts alone; one weight revision is allowed, then the rule is frozen and any miss is reported (decision-84). Three ablations are reported and never change the rule: GS-01 explicit at 0.3, no age discount, media progression at 0.3 (decision-83). Pinned to question set version 3. Limits: background score on long chats (TASK-15 reports false positives by length) and single-author positives. Reviewed by Yai before any test result (AC #5). Written by Claude Code at David's direction; David attested DoD #5.
<!-- SECTION:FINAL_SUMMARY:END -->
