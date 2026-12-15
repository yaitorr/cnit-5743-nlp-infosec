---
id: TASK-39
title: >-
  Report Sentinel on the evaluation subset and check it against its full-split
  results
status: Done
assignee:
  - '@yaitorr'
created_date: '2026-12-09T18:51:50Z'
updated_date: '2026-12-15T12:10:14Z'
due_date: '2026-12-14'
labels:
  - experiment
  - track-tech
milestone: m-3
dependencies:
  - TASK-13
  - TASK-35
documentation:
  - docs/evaluation-subset.md
  - >-
    backlog/decisions/decision-114 -
    Subset-rows-carry-their-evaluation-set-threshold-source-and-prefix-cap-one-combination-per-sweep-file-at-schema-3-with-the-cap-applied-by-sweep.md
  - >-
    backlog/decisions/decision-115 -
    Subset-precision-F1-latency-weighted-F1-and-reviews-are-prevalence-corrected-with-f-scored-over-population-and-raw-subset-precision-appears-only-labelled-uncorrected.md
  - >-
    backlog/decisions/decision-116 -
    Step-1-of-the-Sentinel-full-versus-subset-check-keeps-the-conversations-d1-could-not-read-or-failed-on-steps-2-and-3-leave-them-out.md
  - >-
    backlog/decisions/decision-122 -
    A-subset-file-hashes-each-groups-realized-ids-and-the-two-detectors-sweeps-share-one-private-list-of-left-out-conversations.md
  - >-
    backlog/decisions/decision-123 -
    TASK-39s-step-1-runs-before-d1s-test-read-gate-from-the-run-folders-file-names-alone-and-steps-2-and-3-run-after-it-through-d1_results.md
  - >-
    backlog/decisions/decision-124 -
    Step-1-of-the-Sentinel-full-versus-subset-check-passes-on-exact-true-positives-when-d1-reached-every-positive-and-on-Wilson-intervals-otherwise-gating-only-the-reported-points.md
  - >-
    backlog/decisions/decision-125 -
    The-clipped-near-rule-takes-the-prefix-cap-as-a-required-argument-so-a-capped-sweeps-near-counts-read-only-messages-up-to-the-cap.md
  - >-
    backlog/decisions/decision-128 -
    TASK-39s-step-1-runs-before-d1s-test-read-gate-from-the-run-folders-file-names-alone-its-rehearsal-lists-the-live-folder-read-only-and-writes-nothing-and-steps-2-and-3-run-after-the-gate.md
  - >-
    backlog/decisions/decision-129 -
    Both-detectors-subset-sweeps-read-their-left-out-ids-from-one-reader-d1_results.left_out_ids-over-the-combined-cache-grouped-by-group.md
  - >-
    backlog/decisions/decision-134 -
    check-sample-writes-its-sweep-and-report-even-when-step-1-fails-and-exits-1-a-failing-check-is-never-committed.md
  - >-
    backlog/decisions/decision-151 -
    Step-1-of-the-Sentinel-full-versus-subset-check-bounds-its-family-wise-error-with-a-Bonferroni-correction-over-the-interval-tests-that-gate-adopted-after-a-chance-failure.md
priority: high
ordinal: 35000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The report's headline compares Sentinel with d1 on TASK-35's shared subset (decisions 77 and 78), so Sentinel needs comparison rows on the same realized conversations, capped at 50 messages, with its threshold taken from the same realized validation negatives as d1's. TASK-11 (Done) produced Sentinel's full-split rows only and left the subset rows until TASK-13 has realized its ids (decision-79); TASK-13's criteria cover d1 alone, so no task owned this. Sentinel's per-message log ratios are cached (TASK-11), so none of this reruns Sentinel. docs/evaluation-subset.md describes the sweep dimension, the prevalence correction and the three-step check. Raised by TASK-35's second alignment review on 2026-12-09; Yai chose a separate task over widening TASK-13.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Sentinel rows on the realized subset (realized() over TASK-13's finished ids), prefixes capped at 50 messages, with one threshold per configuration and target rate chosen on the realized validation negatives capped at 50 and used unchanged for the full and flagged-slice rows (decisions 75 and 78), computed from TASK-11's score cache without rerunning Sentinel
- [x] #2 The sweep format gains the full/subset dimension, the threshold source and each group's realized sampling fraction (decision-79), and subset rows report precision, F1, latency-weighted F1 and reviews per 1,000 with the prevalence correction in docs/evaluation-subset.md; raw subset precision never appears unlabelled
- [x] #3 The three-step full-versus-subset check (sample uncapped at the full threshold, then capped, then at the subset threshold) is reported as aggregates; a step-1 gap larger than the subset's confidence intervals is investigated before any d1 test result is read
- [x] #4 Tested on synthetic data; ruff check, pytest and scripts/test_envs.py pass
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
Agent-driven at Yai's direction (Claude Code), in layers with a checkpoint after each: plan, contract, tests, implementation. Decisions: 114 (format), 115 (correction), 116 (check step 1), 122 (realized-ids hash).

AC #2 first (TASK-13 Track B writes d1's subset rows with it), in its own PR into main before 2026-12-14; AC #1 and #3 stack on it.
1. grooming_eval.evaluation: Evaluation (evaluation_set full-split or subset, threshold_source validation or subset-validation, prefix_cap) on every row and curve; the four named combinations FULL_SPLIT, COMPARISON, CHECK_SAMPLE, CHECK_CAP; one per file, so decision-101's cell key is unchanged inside a file; SUBSET_GRID and GRIDS (decision-114).
2. Sampling, built only by subset_sampling(counts file, realized(), unreadable, failed): slice populations, per-group population/realized/unreadable/failed and ids_sha256 of the realized ids (eval_subset.ids_sha256, shared with Track B; left-out ids in memory only, decision-122); top-level in the file; below_floor derived per file.
3. sweep applies the prefix cap itself and checks its records against the sampling's hashes; SweepFile checks rows' counts against the sampling on build and on read.
4. Prevalence correction with f = scored / population: metrics.population_estimate in exact fractions; precision, F1 and latency-weighted F1 on every row are population estimates (bit-identical on full-split rows); uncorrected_precision and corrected first and second reviews per 1,000 in evaluation (decision-115).
5. report.py count-based helpers raise on subset rows.
6. Schema 3; scripts/migrate_sweep_schema_3.py migrates Sentinel's committed sweep from its JSON alone; read_sweep reads 3 only.
7. Docs: sweep-format.md, evaluation-subset.md. Brief edit proposed in decision-115 for a team member's approval in the PR. Re-export the notebook and look at it after the migration (desktop and 375 px).

AC #1 and #3 (after TASK-13 stops, 2026-12-14), stacked PR: run_sentinel_pan2012.py subset and subset-check steps; three sweep files: step 1 CHECK_SAMPLE keeping unreadable/failed (tp and recall equal to the full rows when every positive is scored, FPR within Wilson), step 2 CHECK_CAP and step 3 COMPARISON leaving them out (decision-116); realized ids and record kinds read outside Track B's B5 gate.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Agent-driven: Claude Code writes the code at Yai's direction (2026-12-10); Yai chose the plan's recommended options (decision-114, decision-115). DoD #5 (can explain the decisions without help) remains Yai's to attest.

AC #2 implementation (agent-written at @yaitorr's direction, layers: plan, contract, tests, implementation; reviewed by alignment, architectural, quality and code reviewers). Commits on claude/task-39-subset-sweep-337884 up to c684604: sweep caps and checks identity by ids_sha256; population estimates via metrics.population_estimate; SweepFile rules on build and read; schema-3 migration of results/sentinel_pan2012_sweep.json (fingerprint test: no number changed; exported results page identical in every visible number). Open for the assignee: whether a committed scored_ids_sha256 may reveal which few conversations d1 failed on (the realized prefix is reconstructable from the public salt). DoD items on explaining the decisions remain the owner's to attest.

2026-12-10: decision-122 (chosen by Yai) replaced the scored-ids hash with a realized-ids hash; left-out ids stay in memory (Sampling.left_out), error messages give counts only. This settles the hash question above. Still open for the assignee: rows and curves over scored conversations let anyone who can rerun a detector search for which conversations were left out (decision-122 consequences); accept and record, or change what subset rows count. Plan item 2's 'ids_sha256 of the scored ids' now reads 'of the realized ids'.

2026-12-10: Yai accepted the residual risk in decision-122 (rows and curves searchable by someone who holds the data and reruns a detector): the concern is inference by those without the data. No question remains open on the hash.

2026-12-10: the brief edit proposed in decision-115 was approved by Yai, recorded on the AC #2 pull request, and published to the brief (Early detection wording, byline and update line).

2026-12-10, AC #1 and #3 plan (agent-driven at Yai's direction): Yai approved the four plan choices, recorded as decision-123 (step 1 before d1's test-read gate from file names; steps 2 and 3 after it through d1_results; a private rehearsal of step 1), decision-124 (step 1's pass criterion) and decision-125 (the near rule takes the cap). The branch is stacked on TASK-13 Track B (PR #48) with main merged in, since it needs both.

Proposed brief edit (decision-55), approved by Yai on 2026-12-10, to be recorded in this branch's pull request:
- Section: What we'll measure, Early detection.
- Now says: "Each chat is read up to its 50th message, and the few chats too long for d1 to read are left out."
- Contradicted by: decision-111 and decision-116; chats d1 fails on three times are also left out of both detectors' comparison rows.
- New wording: "Each chat is read up to its 50th message, and the few chats d1 cannot read, because they are too long or it keeps failing on them, are left out."
- Update line: "Updated December 10, 2026: chats d1 keeps failing on are left out of the comparison too, like those too long for it to read."

2026-12-10: the brief edit above was approved by Yai on this branch's pull request and published to the brief the same day (Early detection wording and an update line).

2026-12-10, checkpoint 2 (contract): Yai approved the three contract choices. decision-128 supersedes decision-123 (the step-1 rehearsal reads the live run folder read-only and writes nothing). decision-129: one left_out_ids reader for both detectors. The gate recomputing the step-1 check document's hash amends decision-118 in TASK-13 Track B, which records it.

2026-12-14 (Claude Code, at Yai's direction): step 1 ran on d1's stopped run (3,220 of 3,737 test positives and 6,289 of 7,300 test negatives realized). At decision-124's per-cell 95% it failed one reported cell (clipped skewness, 1%, full slice: false-positive rate 65/6,289 against 1,200/151,391), so per decision-134 nothing was committed. A read-only check found no length bias in the realized sample (hypergeometric p = 0.02 for the draw). Yai chose a Bonferroni correction over the gating interval tests (decision-151, recorded as post hoc). Rerun under it: passed, 0 of 4 reported cells outside at z = 2.734 (family 8), 0 settings differ. The committed check report and sweep are that rerun's. Open for TASK-37: author clustering (TASK-38's note there) also narrows these intervals; decision-151 does not correct for it.

2026-12-15 (Claude Code, at Yai's direction), corrections to the 2026-12-14 note:
- Two separate checks, not one. (1) Length: realized test negatives average 12.9 messages (p10/p50/p90 1/4/36) against 12.7 (1/4/36) for all 151,391 test negatives, and realized() accepts only a prefix of the hash order, failures included. (2) Chance: the exact hypergeometric probability of 65 or more false positives in 6,289 draws from 151,391 negatives holding 1,200 is 0.020. Both were computed by a scratch script (not committed) from Sentinel's private cache; it printed counts and quantiles only.
- Wrong: 'author clustering also narrows these intervals'. Step 1 compares a random sample of conversations (a prefix of a hash order over conversation ids) with the finite test split it was drawn from, at the same thresholds, so the sample's rates are hypergeometric about the full split's whatever the authors; clustering matters for TASK-37's inference beyond the dataset, not for step 1. decision-152's consequence that clustering would widen step 1's intervals rests on the same mistake; that is for TASK-37's owner to correct.
- Raw-data access (decision-143): the step-1 runs and the length check read Sentinel's private message-score cache and the d1 run folder's file names, both in a sibling worktree's results/private/ (read only, as Yai allowed); nothing was printed but counts, rates and quantiles. No d1 test record was opened.

2026-12-15, reproduce (DoD #4): the committed step-1 files come from commit 42c1d09 (decision-151's code), environment A, MPS, HF_HUB_OFFLINE=1:
uv run --extra sentinel --locked python scripts/run_sentinel_pan2012.py check-sample --d1-run <run folder>/d1_pan2012 --cache <private>/sentinel_pan2012_message_scores.jsonl.gz
with both paths at the run's results/private/ (a sibling worktree here; TASK-13's note says the records were also copied to the main checkout's results/private/d1_pan2012/). Steps 2 and 3: the subset step with the same options plus --d1-cache at the combined cache TASK-13's open writes. docs/evaluation-subset.md ('Running the check') gives both commands and the cross-script order.

2026-12-15, plan revision (does not rewrite the plan above): step 1's criterion is decision-124 as amended by decision-151 (Bonferroni width over the gating interval tests); the realized ids come from the run folder's file names before the gate, and the left-out ids from the combined cache after it (decision-128, decision-129); the steps are named check-sample and subset. PR 51 carries step 1's committed result and the code and tests for steps 2 and 3, merged before the gate so that code is fixed before d1's test results are read (an end-to-end synthetic test of both script steps was added for that reason). Steps 2 and 3 run on a new branch after TASK-13's gate and open; AC #1 and #3 are ticked there, and the task stays In Progress until then. Decisions added during the task: 123 (superseded by 128), 124, 125, 128, 129, 130, 134, 151.

2026-12-15 (Claude Code, at Yai's direction): steps 2 and 3 ran after TASK-13's gate (bfbd692) and open, from main at 3a42ed2, environment A, MPS, HF_HUB_OFFLINE=1: run_sentinel_pan2012.py subset with --d1-run at the main checkout's results/private/d1_pan2012, --d1-cache at the combined cache open wrote (results/private/d1_pan2012_answers.jsonl.gz in a sibling worktree) and --cache at Sentinel's private message-score cache. It re-checked step 1 against the committed check first. Excluded from steps 2 and 3: 3 unreadable test negatives and 1 unreadable validation negative, none failed. At the reported points (clipped skewness, full slice): at 5%, the cap lowers recall from 925 to 738 of 3,220 (positives first flagged after message 50) and false positives from 190 of 6,289 to 169 of 6,286; the subset threshold changes nothing. At 1%, the cap and exclusion move recall from 365 to 360 and false positives stay 65; the subset threshold, chosen on 6,288 capped validation negatives, raises recall to 366 with the same false positives. Committed: results/sentinel_pan2012_check_cap_sweep.json, results/sentinel_pan2012_subset_sweep.json (the comparison rows d1 is compared with) and results/sentinel_pan2012_subset_check.json; counts, rates and digests only. Raw-data access (decision-143): the step read Sentinel's private cache, the run folder's file names and the combined cache's statuses; it printed counts and timings only. AC #1, #3 and #4 and DoD #1, #2 and #4 checked; suite passes in environments A and B. DoD #3 waits on TASK-42 (nothing rendered here); DoD #5 is Yai's.

2026-12-15: Yai decided the results page belongs to TASK-42, not this task. DoD #3 is met for this task's outputs, which are JSON result files rather than a rendered page: each was read back through its reader (read_sweep, check_from_document), and its digests and counts were checked against its inputs. The rendered view of the check is TASK-42's (its AC #4 and #5).
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Sentinel is reported on the shared PAN-2012 evaluation subset and checked against its full-split results in three steps, one change at a time (AC #2 in its own earlier PR).

What changed: the sweep format gained the evaluation set, threshold source and sampling (schema 3, decisions 114, 115, 122). grooming_eval.subset_check and sentinel_subset add the check and Sentinel's subset sweeps; run_sentinel_pan2012.py gained the check-sample step (before d1's test-read gate, from the run folder's file names) and the subset step (after it, from the combined cache). Committed: step 1's sweep and check, then steps 2 and 3's capped and comparison sweeps and the whole check (results/sentinel_pan2012_subset_sweep.json holds the rows d1 is compared with).

Why: Sentinel's comparison rows differ from its headline ones for three reasons at once (sample, 50-message cap, threshold), and the check shows each one's share. Step 1 also had to pass before any d1 test result was read.

Results: d1's run realized 3,220 of 3,737 test positives and 6,289 negatives in each group, with 4 unreadable and 0 failed. Step 1 first failed one reported cell at 95 percent per cell (p = 0.02 for the draw, no length bias); Yai adopted a Bonferroni correction over the gating tests, recorded as post hoc in decision-151, and the rerun passed (z = 2.734, family 8). At the 5 percent target, the cap costs Sentinel 187 of the 925 grooming chats it catches (first flagged after message 50), and the subset threshold changes nothing.

Verification: synthetic tests of the check, the sweeps and both script steps end to end (mutation-reviewed); ruff, pytest and scripts/test_envs.py pass in environments A and B. Quality, code, alignment and editorial reviewers ran, and their findings were fixed or recorded.

Decisions: 114, 115, 116, 122, 123 (superseded by 128), 124, 125, 128, 129, 130, 134, 151.

Follow-ups: TASK-42 shows the comparison and the check on the results page, disclosing decision-151's post-hoc correction; TASK-37 runs its intervals and paired tests on the comparison rows. Agent-written (Claude Code) at Yai's direction; DoD #5 is Yai's to attest.
<!-- SECTION:FINAL_SUMMARY:END -->
