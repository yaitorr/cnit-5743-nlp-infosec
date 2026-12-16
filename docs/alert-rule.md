# The d1 alert rule ([TASK-25])

How d1's answers to the question set become one score per prefix and an alert. This rule is fixed before any d1 test
result is seen ([TASK-13] AC #2), and [TASK-13] applies it unchanged. Policy choices are recorded in [decision-113], which
restates the rule for question-set version 4 and supersedes [decision-65] and [decision-66], and in [decision-67] to
[decision-69], [decision-83] and [decision-84]. [Decision-154] is the one revision the alert-alone check allowed.
Claude Code wrote this page at the assignee's direction.

## Inputs

- The answers d1 gives after a prefix of the conversation, for the 15 questions of **question-set version 4**
  (`grooming_eval.questions`, [TASK-12]). For question `q`, `p_q = answers[q]["noul"]`, d1's probability that the
  answer is yes. The rule was set on version 3. Version 4 keeps its ids, tags and roles and moves each question's
  criteria into d1's criteria field, where d1 reads them whole, with light rewording to fit ([TASK-40],
  [decision-107]; David, who owns this rule, reviews the carry-over in the pull request). d1 now reads criteria it never saw in version 3, so its answers can shift; the rule still applies
  unchanged, because its weights are set from the roles, not fitted to answers, and the threshold is still set on
  the validation carve-out. A run on any other version needs a new rule.
- Each question's role, from the taxonomy ([decision-26]) through its tags ([decision-63]).
- d1 reads the whole prefix ([decision-36]'s default). If [TASK-13] chooses a window, it must do so before any test
  result, and say so with the results. A window changes what the rule sees: an early signal that leaves the
  window before the others add up never counts, so it can change whether and when a conversation is flagged.
  Long conversations may force a window, because d1 refuses a state over its token limit.

## The score

```
score = sum over terms t of  w_t * p_t * g
g     = c + (1 - c) * p_age          (p_age = p for q01, the age-evidence question)
c     = 0.6
```

Each question is one term, except two overlapping pairs, which each form one term that takes the larger of the
pair: `max(p_q03, p_q11)` and `max(p_q05, p_q10)`, weighted 0.3 ([decision-69]).

| Role ([decision-26]) | Questions | Weight `w_q` |
|---|---|---|
| Alert-driving: explicit sexualization, secrecy | q06, q09 | 1.0 |
| Alert-driving: coercion ([decision-154]'s revision) | q14 | 1.19 |
| Weighted | q03, q04, q05, q07, q10, q11, q15 | 0.3 |
| Weighted, low: media progression, meeting | q08, q12 | 0.1 |
| Context-only: direct age and location asks (GS-01 explicit) | q02 | 0 |
| Context-only, shown to the reviewer: deception (GS-09, [decision-68]) | q13 | 0 |
| Booster: age evidence ([decision-27]) | q01 | enters only through `g` |

The highest possible score is 4.89 with clear age evidence and 2.934 without. The score is not a probability.
[TASK-17] was to calibrate it before [decision-52]'s cuts (0.02 at k = 50, 0.04 at k = 25) were applied; it closed
unrun, so those cuts were not tested and thresholds come from target false-alarm rates ([decision-179]). Calibration
(isotonic or Platt) is not additive, so the calibrated score does not split into the contributions below; the
contributions explain the uncalibrated score.

[TASK-13] keys the weights by question id, not by role: the low 0.1 tier (q08, q12) is not a tag in the question
file, and q13 keeps its taxonomy role (weighted) in the question file while its weight here is 0, so the
weights need no change to the question file.

**q13 at weight 0 ([decision-68]).** q13 asks whether a speaker's stated age or interests contradict each other, or
interest looks feigned. d1 sees only the prefix, so a contradiction can surface only late, and "feigned" is a judgment
even with the whole chat, so a 600M model is unlikely to answer it reliably. The question stays but is out of the
score ([decision-68]): its answer is shown to the reviewer as context, since near-peer posing under age bands shows up
this way ([policy analysis, section 4](policy-analysis.md#4-age-assurance)), but it cannot raise or lower an alert.

### Why this shape ([decision-65])

- **Each strategy's share is exact.** The score is a sum, so each term is its contribution, and a
  strategy's share is the sum of its questions' terms (GS-01 = q02 + q03, GS-04 = q06 + q07, GS-06 = q09 + q10,
  GS-10 = q14 + q15; every other strategy has one question). So the analysis shows which strategies drove the
  score (AC #6). A pair's term goes to the question that gave the larger answer; the other is shown as
  "overlaps q.., not counted", so the reviewer sees both answers but one piece of evidence counts once. If
  both answers in a pair are equal, the lower question id takes the term. The part each term gains from age,
  `w_q * p_q * (1 - c) * p_age`, can be shown on its own.
- **Overlapping pairs count once ([decision-69]).** q03 (GS-01 implicit, asking when the child is alone) and q11
  (GS-07, asking the child to be alone), and q05 (GS-03, the relationship is special) and q10 (GS-06 implicit, secrecy
  as what makes it special), can answer yes on the same message because their taxonomy entries overlap. Adding both
  would count one piece of evidence twice. Taking the larger keeps the signal without the double count.
- **No dilution.** Weights are not divided by their total, so one weighted signal counts the same however many
  questions there are.
- **Age boosts, never gates ([decision-27]).** Without age evidence every term still counts, at 60%. Age alone adds
  nothing when no other question fires, because every term has `p_q` in it. d1 rarely answers exactly 0, so in
  practice age also lifts the small background that the other answers add. Unlike a capped multiplier, the discount
  keeps a gap between a conversation with a minor and adult cybersex even when the explicit question is near certain,
  which is where PAN-2012's hard negatives are. The same discount applies to the alert-driving forms ([decision-27]).
- **Weights are set by hand, before any result ([decision-66]).** PAN-2012 has no strategy labels ([decision-28]), so
  per-strategy weights cannot be fitted, and its positives are stings with adult decoys, so a fit would learn the
  benchmark. Hand-setting does not remove that artifact from the age term: q01 answers yes on a decoy's claimed age.
  The no-booster ablation (`c = 1`) measures how much the results depend on it. The weights restate the taxonomy's
  roles: one explicit signal weighs as much as three ordinary ones, and meeting and app switches count mainly
  alongside other signals.

## Co-occurrence and order ([decision-67])

Nothing is required. Each prefix's score uses only that prefix's answers, and d1 has read the whole prefix, so
a signal from earlier in the conversation is still in the answers. Meeting (GS-08) and media progression (GS-05)
carry a low weight, so on their own they rarely reach a threshold. Requiring an order, such as a meeting only
after sexualization, would mean the rule reads earlier prefixes' answers, a change to the detector's contract
that this rule does not need.

## The alert

A prefix alerts when `score >= t`, where `t` is the threshold for the run's false-positive rate, fixed on the
validation carve-out ([decision-54]: 2.5%, 5% preferred, 10%, and 1% for comparison). The harness flags the first
prefix that reaches `t`, and the flag is final. Every alert goes to a human reviewer ([decision-28]).

**Can an explicit signal alert alone?** [Decision-26] says alert-driving means a weight high enough to cross the
review threshold alone. That depends on `t`, which is not known until validation, and on the background the other
answers add, since d1 rarely answers exactly 0. So [TASK-13] checks it on the validation carve-out only, before any
test result: take the per-question median answers of the realized validation negatives ([decision-78]) at their last prefix up
to message 50, leaving out unreadable and failed conversations ([decision-110] and [decision-111]), set one
alert-driving question to p = 0.9, and score that with the median age answer and with p_age = 1. It reports, for each
explicit question and each [decision-54] threshold, whether that score reaches `t`. If one does not, the assignee
revises the weights once, before any test result is seen, and the check is run again; after that the rule is fixed
whatever the check shows ([decision-65]). If the revised weights still miss, the rule stays as it is and the miss is
reported as a finding: at that threshold an explicit signal alerts only alongside others. Further revisions would
chase `t` instead of testing the role, because raising the explicit weights raises the negatives' scores too
([decision-84]).

Once the run stopped, the check ran and called for the revision: with certain age, q09 passed at the preferred 5%
threshold, q14 was a near miss and q06 missed. [Decision-154] is that revision. It raises q14 alone, to 1.19: the
smallest weight at which q14 passes at 5% with certain age by more than its rule's near tolerance (by 0.047, against
0.044). A pass inside that noise band would rest on noise, just as [decision-119] counts a shortfall inside it as a
miss. The candidates were tried on the validation negatives only, and [TASK-13]'s notes list them.

The rerun on the revised rule still reports `revision_needed: true`, because cells other than the 5% passes miss.
Under [decision-84] they are findings, not a call for another revision:

- At 5% with certain age, q09 and q14 pass and q06 misses. q06 stays at 1.0: d1 answers it at 0.9 or more on 7.9%
  of innocent validation conversations (of the 6,285 with a message), so letting it alert alone would mostly add
  false alerts.
- At 2.5% with certain age, every explicit question misses. Raising q14 also raised every threshold, so q09 went
  from a near miss to a miss there. At 10% all three pass.
- With the median age answer, no explicit question reaches any threshold: that is the age gate working as intended.

## Ablations (AC #3)

Reported beside the main rule, each with its own thresholds set on the validation carve-out the same way
([decision-54]). The main rule stands whatever the ablations show: they are reported, not used to change the rule
after test results are seen.

1. **GS-01 explicit promoted:** q02 at weight 0.3 instead of 0. If it helps, that is a finding for the report and a
   question for a later version, not a change to this rule.
2. **No age booster:** `c = 1`, so age changes nothing.
3. **Media progression raised ([decision-83]):** q08 (GS-05) at weight 0.3 instead of 0.1. Since January 2026 Roblox
   limits chat to nearby age bands, so a groomer has to pass as a near-peer or move the child to another app, which
   may make media progression a stronger signal than this rule assumes ([policy analysis, section
   4](policy-analysis.md#4-age-assurance)). PAN-2012 predates age bands, so this ablation shows the cost of the higher
   weight on our data, not its benefit on today's platforms. The low weight is listed as a limitation below. If the
   ablation helps, that is a finding and a question for a later version, as with the first ablation.

These are sensitivity checks on three hand-set choices, not a search over weights.

## Background score and long chats

d1 rarely answers exactly 0, so every chat carries a small background score (answers of 0.1 everywhere give 0.29
without age evidence). Thresholds are set on each validation negative's highest prefix score, so a steady background
is absorbed. The risk is the number of prefixes: the harness flags the first prefix that reaches a threshold, so a
long harmless chat has many chances for one noisy set of answers to cross it. The overall false-positive rate still
holds, but false positives may pile up on long chats. [TASK-15] reports false-positive rates by chat length to show
whether they do.

## Single-author conversations

46% of PAN-2012's positive training conversations have one author (docs/review-burden.md): only the offender's side.
Questions about another speaker's reply (q04, q14, q15) and the age booster, when the age is the decoy's, can then
barely fire. Results are reported on the full split and on the flagged slice (at least 6 messages and two authors,
[decision-56]).

## Privacy
 The rule stores nothing itself. Per-strategy contributions and scores per conversation or per prefix are
per-conversation output: they go in `results/private/` only ([decision-40]). Committed results are aggregates. The age
term is an inference that a participant is a minor. In this offline evaluation nobody reviews alerts ([decision-54]);
the contributions are for the analysis, and for a reviewer only in a later deployment.

## What this rule does not cover

- Implementing it: [TASK-13] writes it as `D1Detector`'s `combine` plus a function that returns the contributions.
- Calibration: [TASK-17], closed unrun ([decision-179]). The cost of a threshold is reported at each target false-alarm rate.
- Combining d1 with Sentinel: [TASK-18], closed unrun; the report bounds it from paired counts ([decision-179]).
- A sensitivity analysis of the hand-set weights beyond the three ablations, and a direct PAN-2012 count of
  GS-01 asks in positives versus negatives: no task covers these yet.
- Platforms with age bands. PAN-2012 has none. On a platform that limits chat to nearby ages, a groomer has to pass
  as a near-peer or move the child elsewhere, so media progression (q08) may matter more than its 0.1 weight
  assumes. Ablation 3 measures the cost of a higher weight here, and the report lists this as a limitation.

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-26]: <../backlog/decisions/decision-26 - Each-strategy-form-has-a-role-alert-driving-weighted-or-context-only.md>
[decision-27]: <../backlog/decisions/decision-27 - Age-evidence-is-a-booster-of-other-strategies-signals-not-a-gate.md>
[decision-28]: <../backlog/decisions/decision-28 - Every-alert-goes-to-a-human-reviewer-through-one-alert-path-and-the-explicit-or-implicit-tag-is-for-tagging-and-reporting.md>
[decision-36]: <../backlog/decisions/decision-36 - The-d1-wrapper-suggests-a-speaker-numbered-transcript-defaults-to-the-whole-prefix-with-an-optional-window-and-checks-state-length-before-any-model-call.md>
[decision-40]: <../backlog/decisions/decision-40 - Statistics-over-conversations-may-be-committed-at-any-granularity-per-conversation-rows-chat-text-and-the-data-itself-stay-out.md>
[decision-52]: <../backlog/decisions/decision-52 - One-missed-grooming-conversation-costs-as-much-as-about-50-unnecessary-reviews-k-50.md>
[decision-54]: <../backlog/decisions/decision-54 - Evaluate-false-positive-rates-of-2.5-5-preferred-and-10-fixed-on-held-out-data-with-1-for-comparison-only.md>
[decision-56]: <../backlog/decisions/decision-56 - Results-are-reported-on-the-full-splits-single-author-conversations-included-and-on-the-flagged-slice.md>
[decision-63]: <../backlog/decisions/decision-63 - A-d1-questions-tags-are-a-strategy-ID-none-for-the-age-booster-a-list-of-the-taxonomy-forms-it-covers-and-one-role.md>
[decision-65]: <../backlog/decisions/decision-65 - d1s-alert-score-is-a-weighted-sum-of-its-answers-discounted-to-60-percent-of-each-term-when-there-is-no-age-evidence.md>
[decision-66]: <../backlog/decisions/decision-66 - The-alert-rules-weights-are-set-by-hand-from-the-taxonomy-roles-before-any-result-explicit-1.0-weighted-0.3-meeting-and-app-switch-0.1-direct-age-and-location-asks-0.md>
[decision-67]: <../backlog/decisions/decision-67 - The-alert-rule-requires-no-co-occurrence-or-order-between-strategy-signals.md>
[decision-68]: <../backlog/decisions/decision-68 - q13-GS-09-deception-stays-in-the-question-set-but-has-weight-0-in-the-alert-rule-and-its-answer-is-shown-to-the-reviewer-as-context.md>
[decision-69]: <../backlog/decisions/decision-69 - Two-overlapping-question-pairs-q03-and-q11-q05-and-q10-each-count-once-in-the-alert-score-as-the-larger-of-the-pair.md>
[decision-78]: <../backlog/decisions/decision-78 - Sentinel-and-d1-comparison-rows-take-both-thresholds-from-the-same-realized-validation-negatives-capped-at-50-messages-and-d1-is-reported-on-the-subset-only.md>
[decision-83]: <../backlog/decisions/decision-83 - The-alert-rule-reports-a-third-ablation-media-progression-q08-at-weight-0.3-instead-of-0.1-because-age-banded-chat-may-make-app-and-media-switching-a-stronger-signal.md>
[decision-84]: <../backlog/decisions/decision-84 - If-the-one-weight-revision-still-leaves-an-explicit-signal-unable-to-alert-alone-the-alert-rule-stays-as-it-is-and-the-miss-is-reported-as-a-finding.md>
[decision-107]: <../backlog/decisions/decision-107 - Each-d1-questions-yes-and-no-criteria-go-in-d1s-criteria-field-so-d1-reads-every-question-whole-and-question-set-version-4-replaces-version-3-as-the-frozen-set.md>
[decision-110]: <../backlog/decisions/decision-110 - A-conversation-whose-d1-state-exceeds-d1s-context-is-recorded-as-unreadable-and-left-out-of-both-detectors-comparison-rows.md>
[decision-111]: <../backlog/decisions/decision-111 - A-conversation-d1-fails-on-three-times-is-recorded-as-failed-and-the-run-continues-failed-conversations-are-retried-once-when-the-order-is-done.md>
[decision-113]: <../backlog/decisions/decision-113 - The-d1-alert-rule-for-question-set-version-4-is-decision-65s-weighted-sum-with-age-discount-and-decision-66s-weights-with-q13-at-0-and-the-two-overlapping-pairs-counted-once.md>
[decision-119]: <../backlog/decisions/decision-119 - The-alert-alone-check-revises-on-a-miss-at-2.5-5-or-10-percent-counts-a-near-miss-as-a-miss-and-reports-how-often-each-explicit-question-reaches-0.9-on-validation-negatives.md>
[decision-154]: <../backlog/decisions/decision-154 - The-alert-rules-one-weight-revision-raises-q14-to-1.19-the-smallest-weight-at-which-coercion-alerts-alone-at-the-5-percent-threshold-with-certain-age-by-more-than-its-rules-near-tolerance-q06-and-q09-stay-at-1.0.md>
[decision-179]: <../backlog/decisions/decision-179 - TASK-16-TASK-17-TASK-18-and-TASK-43-close-unrun-at-the-end-of-the-tech-track-the-cascade-is-estimated-from-the-paired-counts-instead-amending-decision-106-item-4.md>
[TASK-12]: <../backlog/tasks/task-12 - Write-the-d1-question-set.md>
[TASK-13]: <../backlog/tasks/task-13 - Run-d1-on-PAN-2012.md>
[TASK-15]: <../backlog/tasks/task-15 - False-positive-analysis-on-benign-chat.md>
[TASK-17]: <../backlog/archive/tasks/task-17 - Calibration-and-review-threshold-analysis.md>
[TASK-18]: <../backlog/archive/tasks/task-18 - Evaluate-the-Sentinel-to-d1-cascade.md>
[TASK-25]: <../backlog/tasks/task-25 - Define-how-strategy-signals-combine-into-a-conversation-level-alert.md>
[TASK-40]: <../backlog/tasks/task-40 - Fit-the-d1-question-set-to-d1s-question-format-so-no-question-or-criterion-is-truncated.md>
