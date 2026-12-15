---
id: TASK-37
title: Report uncertainty and a paired test for the Sentinel versus d1 comparison
status: In Progress
assignee:
  - '@yaitorr'
created_date: '2026-12-08T15:09:29Z'
updated_date: '2026-12-15T18:58:21Z'
labels:
  - experiment
  - track-tech
  - pickup-ready
milestone: m-3
dependencies:
  - TASK-35
documentation:
  - >-
    backlog/decisions/decision-152 -
    TASK-37-uses-Wilson-intervals-on-every-row-an-author-group-bootstrap-that-re-chooses-thresholds-at-the-reported-points-and-six-Bonferroni-corrected-paired-tests-at-the-5-percent-target.md
  - >-
    backlog/decisions/decision-153 -
    TASK-37s-bootstrap-stratifies-author-groups-by-the-set-of-sampling-groups-each-touches-forms-groups-only-from-the-conversations-both-detectors-rows-keep-and-computes-with-numpy-as-a-direct-dependency.md
  - >-
    backlog/decisions/decision-155 -
    A-TASK-37-bootstrap-round-in-which-a-quantity-is-undefined-stops-the-run-instead-of-being-dropped.md
  - >-
    backlog/decisions/decision-158 -
    TASK-37s-first-flag-paired-test-runs-on-a-slice-only-if-the-positives-both-detectors-catch-at-the-5-percent-target-come-from-at-least-15-author-groups-below-that-it-is-reported-as-not-testable-and-the-family-stays-at-k-6.md
  - >-
    backlog/decisions/decision-159 -
    TASK-37s-bootstrap-holds-fixed-in-every-round-the-largest-author-groups-of-a-sampling-group-until-the-rest-has-30-effective-groups-and-reports-every-point-estimate-with-those-groups-left-out-as-a-sensitivity.md
  - >-
    backlog/decisions/decision-160 -
    Decision-159s-held-fixed-groups-are-chosen-by-an-order-free-rule-the-design-effect-compares-like-with-like-and-a-left-out-first-flag-difference-follows-decision-158s-cutoff.md
  - >-
    backlog/decisions/decision-161 -
    Decision-160s-design-effect-compares-the-fixed-threshold-width-over-the-resampled-conversations-with-their-Wilson-width-left-out-rates-carry-their-own-counts-and-a-left-out-first-flag-value-is-reported-only-where-the-main-test-runs.md
  - >-
    backlog/decisions/decision-162 -
    A-design-effect-whose-resampled-rate-is-undefined-in-some-round-is-reported-as-undefined-with-that-number-of-rounds-and-the-run-goes-on.md
  - >-
    backlog/decisions/decision-163 -
    A-bootstrap-round-weights-its-scored-conversations-back-to-the-known-population-sizes-even-when-the-round-draws-more-of-a-label-than-the-population-holds.md
  - >-
    backlog/decisions/decision-164 -
    TASK-37-writes-no-private-per-conversation-outputs-decision-152-item-7-lists-what-would-stay-private-if-kept-and-the-bootstrap-replicates-regenerate-from-the-recorded-seed-numpy-version-and-bit-generator.md
  - >-
    backlog/decisions/decision-165 -
    Clustering-by-author-does-not-enter-the-subset-checks-step-1-so-decision-152s-consequence-that-docs-evaluation-subset.md-reports-a-measured-design-effect-there-is-withdrawn.md
  - >-
    backlog/decisions/decision-166 -
    TASK-37-reports-the-first-flag-difference-with-d1s-flags-moved-up-to-Sentinels-skewness-floor-as-a-sensitivity-with-a-95-bootstrap-interval-and-no-verdict.md
  - >-
    backlog/decisions/decision-167 -
    d1s-post-hoc-question-check-calls-a-question-separating-when-its-Wilson-interval-on-grooming-clears-both-harmless-groups-intervals-with-no-minimum-gap.md
priority: medium
ordinal: 31000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The report's headline compares Sentinel and d1 on the same conversations (TASK-35's shared subset), but no task attaches uncertainty to the numbers. At the subset's size recall is known to about plus or minus 1.6 percentage points and false-positive rate to about 0.5, so gaps of one or two points between detectors may be noise, and TASK-24 asks for conclusions without overclaiming. Both detectors judge identical conversations, so a paired test uses that pairing and is more sensitive than comparing two separate intervals. Raised by TASK-35's alignment review on 2026-12-08. The method is core metric logic: its design is the assignee's to own and explain.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Every rate in both detectors' comparison sweeps (recall, false-positive rate, flag rates) has a 95% Wilson interval computed from the row's counts when read, labelled as assuming independent conversations and a fixed threshold
- [x] #2 At the reported points (5% and 1% targets, both slices), recall, false-positive rate, latency-weighted F1, corrected precision and reviews per 1,000 carry intervals from a bootstrap that resamples author groups within each sampling group and re-chooses both detectors' thresholds on the same resampled validation negatives in each round; a run with thresholds held fixed reports the measured design effect
- [x] #3 At the 5% target on both slices, a paired test says whether Sentinel and d1 differ beyond chance in catching positives within 50 messages, in flagging negatives, and in the message at which each first flags the positives both catch; the family of 6 and its correction are fixed in a decision committed before d1's test results are read, and McNemar's counts and p-value are reported beside the bootstrap verdicts
- [x] #4 Tested on synthetic data with known answers; intervals and tests computed only from committed aggregates or private per-conversation results, never shown per conversation
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 If code changed: ruff check and pytest pass
- [x] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [x] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [x] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Decisions: method (decision-152), strata, group formation and numpy (decision-153). Done.
2. Count-level kernels in metrics (threshold_from_maxima, speed_from_counts, population_estimate_from_counts, reviews_per_thousand) that the sweep's functions now call, so the bootstrap uses the sweep's own rules. Done.
3. grooming_eval.uncertainty: author groups and their diagnostic, PairedSample (checked against the sampling), the stratified bootstrap with re-chosen and fixed thresholds, McNemar, the committed file's writer and reader. Done, with tests on synthetic data.
4. A script that builds the PairedSample from both detectors' sweep inputs (Sentinel's subset record selection from sentinel_subset, d1's from d1_results through the test-read gate), the author groups from the loaders, runs bootstrap and writes results/pan2012_comparison_uncertainty.json. Done (scripts/comparison_uncertainty.py).
5. Results page: Wilson intervals on the comparison rows (report.Rate), the bootstrap intervals and the six verdicts; rendered at desktop and 375 px. Editorial review before the PR. Done, with three figures (comparison-caught-against-random, d1-question-yes-share, comparison-paired-differences) and the report's and slides' passages.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-09 (Claude Code, at Yai's direction, from TASK-35's second alignment review; left to this task's owner): decision-78 gives this task the uncertainty of the threshold itself (at 1% on 7,300 validation negatives only about 73 sit above it), which AC #1 to #4 do not mention. The paired test also needs Sentinel's subset rows, which TASK-39 produces.

2026-12-10 (Claude Code, at Yai's direction, from TASK-39's AC #1/#3 alignment review): AC #5 added. Corrected precision weights each sampled group back to its population (decision-115), so its uncertainty comes from both groups' sampling; decision-115 left it with no interval, and TASK-39's check (decision-124) reports it without gating on it. Also: the paired test (AC #3) and the latency-weighted F1 interval (AC #2) need per-conversation first-flag positions, which the committed COMPARISON files cannot give. This task recomputes Sentinel's from its private cache, the shared left-out list (decision-122) and the COMPARISON thresholds, and d1's from its gated cache (decision-118).

Proposal from TASK-38 (2026-12-12), for the assignee to accept or decline; the acceptance criteria are not changed. Conversations by the same author are flagged together, so treating conversations as independent draws makes every Wilson interval somewhat too narrow, on validation and on test alike. The design effect 1 + (m - 1)rho depends on how many conversations each author has (m) and how alike their flags are (rho), not on the number of conversations. Proposed addition: an interval that resamples by author (a cluster bootstrap), or a stated reason why per-conversation intervals suffice, for the rates the report quotes. The results page's "How far a 5% target carries" section already says intervals are too narrow and points here. Priority, if accepted: medium-high, since every interval the report quotes depends on it.

2026-12-14 (Claude Code, at Yai's direction; plan stage, task not claimed): acceptance criteria rewritten with Yai. Changes: AC #1 computes Wilson intervals from each row's counts when read, so the sweep format does not change (schema 3 stays); bootstrap and paired results go in a separate committed results file with its own typed reader and writer, since a paired result spans two detectors' sweeps. AC #2 adds author-group resampling (TASK-38's proposal, accepted), threshold re-selection in each round (decision-78 assigns that uncertainty here), corrected precision and reviews per 1,000 (decision-115: no task gave them an interval, and the report states its trade-offs in reviews per 1,000), and resamples by realized sampling group instead of 'all positives', since d1 reached 3,220 of 3,737. AC #3 adds the brief's how-early question as a paired outcome (first-flag message among positives both detectors catch) and limits the tested family to the 5% target (decisions 54 and 76 make 1% comparison only; 1% keeps its intervals and is labelled not tested). Yai agreed to hold d1's test-read gate until this task's method decision is committed. An alignment review of the plan ran before these choices; its corrections (realized sizes, design effect as a squared width ratio from a fixed-threshold run, cluster-count stop rule) are in the decision.

2026-12-14: Yai clarified that the only thing holding d1's test results is TASK-13 Track B, which reads them after decision-152 is committed; there is nothing to wait on from David. decision-152 drafted as proposed for Yai's review.

2026-12-14 (Claude Code, at Yai's direction): implemented steps 2 and 3 of the plan. Claude Code wrote the module, the kernels and the tests; Yai set the design (decisions 152 and 153). An architectural review of the contract, then a quality review of the tests and a code review of the module ran; their findings were applied (fixed family and levels, NamedTuple keys, NaN refusal, a weighted round checked against the sample with each conversation repeated, spanning author groups, a flagged slice smaller than the full one). The suite passes in environments A and B. Open: (1) a round in which no positive is caught by both detectors raises rather than being dropped, since dropping the rounds where a detector does worst would bias the interval; Yai to confirm. (2) The real run (plan step 4) needs PR 51 merged and d1's comparison sweep. DoD #5 (Yai can explain the decisions without help) is Yai's to attest; the agent does not tick it.

2026-12-15: Yai confirmed that a bootstrap round in which a quantity is undefined stops the run rather than being dropped (decision-155). Open item (1) of 2026-12-14 is settled.

2026-12-15 (Claude Code, at Yai's direction): checked AC #4 (94 synthetic-data tests in tests/test_uncertainty.py pass in environments A and B; the committed result type holds counts, rates and settings only), DoD #1 (ruff clean, full suite passes in A and B) and DoD #2 (no file under data/, artifacts/ or results/ in the branch's diff; hygiene tests pass). The task stays In Progress: AC #1 to #3 and DoD #3 and #4 need the comparison sweeps (PR 51 merged, TASK-13's d1 sweep), then the run script, the results-page section and the editorial review. DoD #5 is Yai's.

2026-12-15 (Claude Code, at Yai's direction, from TASK-39's pull-request review; for this task's owner): (1) The 2026-12-10 note's 'AC #5' predates the 2026-12-14 rewrite; corrected precision's interval is now in AC #2. (2) Sentinel's comparison rows (results/sentinel_pan2012_subset_sweep.json) come from TASK-39's subset step, which runs after TASK-13's gate, not when PR 51 merges: plan step 4 should wait on that step, and TASK-39 may belong among this task's dependencies. (3) decision-152 says clustering would widen step 1's intervals. Step 1 compares a random sample of conversations with the finite split it was drawn from, so clustering by author does not enter it; that consequence may need a correcting decision.

2026-12-15 From TASK-13's test read (Claude Code, at Yai's direction): d1, with question set version 4 and the frozen alert rule, catches 51 of 3,220 grooming conversations (1.6%) at 4.0% false alarms at the 5% target on the shared subset, fewer than random flagging would; no ablation beats random. Results: results/d1_pan2012_sweep.json. For this task: inputs are complete (d1's sweep on PR 63 and Sentinel's subset sweep on main share realized_ids_sha256 and the 6,288 validation negatives). Under independence only about 12 grooming conversations (full slice) or 20 (flagged slice) are caught by both at 5%, so the paired first-flag test has little power, and a bootstrap round with no shared catch stops the run under decision-155. Check that count as an aggregate before running; the family is fixed by decision-152, so any change now is post hoc.

2026-12-15 (Claude Code, at Yai's direction): decision-158 records the first-flag cutoff (15 shared-catch author groups per slice, not testable below, k stays 6), agreed by Yai before the preflight computed any shared-catch count. Step 4 adds subset_records (sentinel_subset), comparison_selection and comparison_records (the two detectors' scripts), preflight and sweep_mismatches (uncertainty) and scripts/comparison_uncertainty.py.

2026-12-15 (Claude Code, at Yai's direction): three choices settled by Yai after the second review pass. (1) A paired test's outcome is a three-state Verdict (beyond chance, within chance, not testable) instead of a bool that could be None, so no falsy check reads a test that could not run as no difference (decision-158). (2) The uncertainty file's schema is 2: decision-158 changed its shape, and no schema-1 file was ever committed. (3) decision-152 item 7 lists what stays private if kept, not outputs the task must write: the script writes no per-conversation paired flags, group assignments or bootstrap replicates, since the replicates regenerate from the recorded seed, numpy version and bit generator.

2026-12-15 (Claude Code, at Yai's direction): the open points of the 2026-12-15 notes are settled. Choice (3), no private outputs, is now decision-164; note (3), decision-152's consequence on the subset check, is withdrawn by decision-165; note (2): TASK-39 stays off this task's dependencies, since TASK-37 reads the committed comparison sweeps, not TASK-39's output.

2026-12-15 (Claude Code, at Yai's direction): the run and what landed. Decisions 159 to 166 were settled with Yai during step 4: the held community (159, 160), the design effect over the resampled conversations (161), an undefined design effect recorded rather than stopping the run (162), a round weighted to the known population sizes even when its scored count exceeds it, found by the first real run (163), no private per-conversation outputs (164), clustering kept out of the subset check's step 1 (165), and the first-flag gap with d1's flags moved up to Sentinel's floor as a sensitivity (166).

Reproduce: uv run --project envs/spike-b --locked python scripts/comparison_uncertainty.py run --data data/pan2012 --cache results/private/sentinel_pan2012_message_scores.jsonl.gz --d1-run results/private/d1_pan2012 --d1-cache results/private/d1_pan2012_answers.jsonl.gz (environment B; about 62 s). 20,000 rounds, seed 37, numpy's PCG64; the numpy version and bit generator are recorded in results/pan2012_comparison_uncertainty.json, and docs/evaluation-subset.md ('Uncertainty of the comparison') gives the command and the preflight. The rerun after decision-166 reproduced every earlier number.

Result: all six paired tests are beyond chance at 99.17%. Sentinel catches 21.3 points more grooming on all test chats [17.6, 25.1] and 47.0 on the flagged slice [43.3, 51.3]; it flags 1.3 points fewer harmless chats overall [-2.7, -0.3] and 4.4 more on the flagged slice [1.3, 6.7]; d1 flags the 26 shared catches (21 author groups, the same on both slices) 12.2 messages earlier [6.6, 18.5], 8.2 [4.3, 12.8] with d1 held to message 10. Design effects at 5%: Sentinel recall 3.33, false alarms 1.66; d1 recall 4.42, false alarms 1.29.

Page, figures and drafts: the results page's comparison section; three figures in grooming_eval.figures and report/README.md, added at Yai's request (comparison-caught-against-random, comparison-paired-differences, and d1-question-yes-share, which draws TASK-13's post-hoc check); and the report's and slides' passages, which Yai asked to replace the placeholders. This scope grew during the task at Yai's direction. Rendered pages checked at desktop and 375 px.

Authorship: Claude Code wrote the code, tests, page, figures and drafts at Yai's direction; Yai set the design in decisions 152 to 166. Reviews: architectural, quality (with mutation testing), code and two editorial passes; their findings were applied, except where a finding is left to Yai (TASK-43's framing on slide 6, and an owner for d1's lines on sentinel-how-early and sentinel-review-cost). DoD #5 (the owner can explain the decisions without help) is Yai's to attest to; Claude Code does not tick it.

Figure 6 and its narrative, at Yai's direction (2026-12-15), act on points 2-5 of David's comment on PR 63 about d1's per-question yes shares: a grey tick for harmless validation chats, and the page's 'Where the rule fails' bullets computed from grooming_eval.d1_results.question_findings so they follow the committed file. The separating rule is decision-167 (intervals apart, no minimum gap), chosen by Yai after an agent's 10-point proposal; it revises TASK-13's reading that q03, q11 and q12 separate: q03, q05 and q11 separate from both harmless groups, q12 only from harmless test chats. The report's d1 paragraph now gives the narrower reason the check rules out a pipeline fault (swapped labels or misattached answers would erase or reverse the gaps); that wording is a draft for Yai to refine. It also fixes two mislabels (q03's numbers were called personal-information probing; 'meet or move apps' was q12 alone) and the claim that q13 is weighted. A hand-written note on the page that contradicted the computed bullets was removed. David's point 1 (Sentinel and one-author chats) and his alert-rule paragraph's 0.9 cut-off are left for his own follow-up. Scope: this grew TASK-37 again, at Yai's direction. Agent-written (Claude Code), with code, quality and editorial reviews applied; a third editorial pass.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
What changed: grooming_eval.uncertainty gives every comparison rate a Wilson interval and, at the reported points, intervals from an author-group cluster bootstrap (B = 20,000, seed 37) that re-chooses both detectors' thresholds each round, with the held-fixed design effect reported. Six paired tests at the 5% target (Bonferroni, 99.17%), with McNemar beside them (decisions 152-166), are committed in results/pan2012_comparison_uncertainty.json. Results: all six differences are beyond chance. Sentinel catches 21.3 points more grooming over all test chats and 47.0 more on longer chats; d1 flags 4.4 points fewer harmless chats on longer chats and flags 12.2 messages sooner on the 26 grooming chats both catch (8.2 with d1 held to message 10). The results page, report and slides carry the comparison, with three figures: caught against random flagging, d1's per-question yes shares (with harmless validation chats as context), and each paired test drawn as a lead for whichever detector comes out ahead. Scope grew at Yai's direction to the figures and to David's review of the per-question check; decision-167 sets the separating rule and revises TASK-13's reading (q03, q05 and q11 separate; q12 only from harmless test chats). Verification: ruff, pytest in environments A and B and the project env (2,140 passed), build_figures --check clean, the page inspected at desktop and 375 px; code, quality and editorial reviews applied. Risks and follow-ups: the Wilson intervals treat chats as independent and are too narrow; the report's sentence on why the check rules out a pipeline fault is a draft for Yai; David's PR-63 point 1 (Sentinel and one-author chats) and his alert-rule paragraph's 0.9 cut-off are his to follow up. Agent-written (Claude Code) at Yai's direction; DoD #5 is Yai's to attest.
<!-- SECTION:FINAL_SUMMARY:END -->
