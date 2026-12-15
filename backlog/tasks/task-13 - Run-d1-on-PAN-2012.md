---
id: TASK-13
title: Run d1 on PAN-2012
status: Done
assignee:
  - '@yaitorr'
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-15T14:33:52Z'
due_date: '2026-12-14'
labels:
  - d1
  - experiment
  - track-tech
  - pickup-ready
milestone: m-1
dependencies:
  - TASK-9
  - TASK-10
  - TASK-12
  - TASK-22
  - TASK-25
  - TASK-35
  - TASK-40
documentation:
  - >-
    backlog/decisions/decision-108 -
    The-d1-PAN-2012-run-reads-each-prefix-whole-with-no-window.md
  - >-
    backlog/decisions/decision-109 -
    The-d1-runner-writes-one-atomic-file-per-conversation-in-TASK-11s-record-format-saves-Pyes-and-input-tokens-per-prefix-and-takes-any-ordered-list-of-conversations.md
  - >-
    backlog/decisions/decision-110 -
    A-conversation-whose-d1-state-exceeds-d1s-context-is-recorded-as-unreadable-and-left-out-of-both-detectors-comparison-rows.md
  - >-
    backlog/decisions/decision-111 -
    A-conversation-d1-fails-on-three-times-is-recorded-as-failed-and-the-run-continues-failed-conversations-are-retried-once-when-the-order-is-done.md
  - >-
    backlog/decisions/decision-112 -
    The-d1-PAN-2012-run-starts-only-from-a-clean-committed-tree-after-a-throwaway-smoke-run-on-the-first-20-validation-negatives.md
  - >-
    backlog/decisions/decision-113 -
    The-d1-alert-rule-for-question-set-version-4-is-decision-65s-weighted-sum-with-age-discount-and-decision-66s-weights-with-q13-at-0-and-the-two-overlapping-pairs-counted-once.md
  - >-
    backlog/decisions/decision-117 -
    The-alert-rule-is-an-AlertRule-value-in-grooming_eval.alert_rule-whose-ablations-are-copies-with-one-value-changed-and-a-test-pins-its-fingerprint-so-the-frozen-rule-cannot-change-unseen.md
  - >-
    backlog/decisions/decision-118 -
    PAN-2012-test-records-are-read-only-through-a-gate-that-requires-the-stopped-run-the-frozen-rules-fingerprint-and-TASK-39s-reported-sample-check-and-the-runs-files-are-combined-only-after-it-opens.md
  - >-
    backlog/decisions/decision-119 -
    The-alert-alone-check-revises-on-a-miss-at-2.5-5-or-10-percent-counts-a-near-miss-as-a-miss-and-reports-how-often-each-explicit-question-reaches-0.9-on-validation-negatives.md
  - >-
    backlog/decisions/decision-120 -
    d1s-near-threshold-tolerance-is-each-configurations-worst-case-score-sensitivity-times-6.5e-3-judged-on-the-highest-score.md
  - >-
    backlog/decisions/decision-121 -
    For-TASK-30-q01-answers-yes-in-a-conversation-when-its-Pyes-at-the-last-prefix-up-to-message-50-is-at-least-0.5.md
  - >-
    backlog/decisions/decision-126 -
    The-d1-run-frees-MPS-memory-after-every-attempt-restarts-its-process-every-2-hours-and-retries-each-failed-conversation-once-at-the-start-of-the-next-session-or-at-the-end-of-the-order.md
  - >-
    backlog/decisions/decision-130 -
    The-test-read-gate-also-requires-the-committed-Sentinel-sample-check-file-to-match-the-SHA-256-the-gate-file-records.md
  - >-
    backlog/decisions/decision-150 -
    A-scored-d1-record-with-no-non-empty-message-is-left-out-of-the-alert-alone-checks-medians-and-the-age-share-and-counted-beside-them-and-stays-in-thresholds-and-the-sweep-as-never-flagged.md
  - >-
    backlog/decisions/decision-154 -
    The-alert-rules-one-weight-revision-raises-q14-to-1.19-the-smallest-weight-at-which-coercion-alerts-alone-at-the-5-percent-threshold-with-certain-age-by-more-than-its-rules-near-tolerance-q06-and-q09-stay-at-1.0.md
  - >-
    backlog/decisions/decision-156 -
    For-now-the-report-recommends-Sentinel-with-its-index-controlled-by-stated-policy-since-d1-with-our-question-set-and-alert-rule-did-not-detect-grooming-on-PAN-2012.md
  - >-
    backlog/decisions/decision-157 -
    The-test-read-gate-opens-only-on-a-committed-step-1-check-that-passed-a-failing-check-with-attested-investigation-no-longer-opens-it.md
priority: high
type: task
ordinal: 13000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
First early-detection results for the typed-question decision model, on the same splits and thresholding protocol as Sentinel so the comparison is fair.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Per-question probabilities saved for every evaluated prefix (private results only)
- [x] #2 The alert rule from TASK-25 is applied unchanged, and it was fixed before any test result was seen
- [x] #3 Same split and threshold-setting protocol as Sentinel; aggregate results committed under results/
- [x] #4 A stopped d1 run resumes where it left off, losing at most the conversation in progress: each finished conversation's per-question answers (prefixes 1 to 50) are saved under results/private/ before the next starts, a restart rebuilds TASK-35's order and skips saved ids, and a test on synthetic data stops a run and checks the resumed output matches an uninterrupted one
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
Serves the brief's first question (how early), and feeds the second (who is wrongly flagged: TASK-15) and the third (TASK-24). Later tasks reuse the saved per-prefix P(yes) (TASK-17, TASK-18, TASK-28), the realized ids (TASK-39) and the runner (TASK-15, CONDA).

Track A, before the machine starts (decision-106: start the night of 2026-12-09):
A1. Tokenizer-only length check: every conversation in TASK-35's order, capped at 50 messages, rendered whole (decision-108); counts over D1Detector's limit, counts only.
A2. Runner (decision-109), in layers with a checkpoint after each: contract, tests on synthetic data with a fake model (stop and resume equals an uninterrupted run, AC #4), implementation. D1Detector exposes usage (architectural review). Two stops: end of the order, noon EST 2026-12-14 (decision-106). Provenance: question-set version and hash, d1 revision, device, dtype, batch size 1, window, render, subset version, cap, commit, library and OS versions.
A3. Real-model smoke run on a few validation negatives, then the run from a committed SHA under caffeinate with a supervisor; logs show counts and throughput only.

Track B, while it runs, from saved answers only:
B1. combine and contributions per docs/alert-rule.md (question-set version 4, decision-107).
B2. Alert-alone check on all realized validation negatives (afternoon of 2026-12-14, decision-106); David revises the weights once if needed (decision-65, decision-84); then the rule is frozen.
B3. Test records stay unread until the rule is frozen and TASK-39's check has passed.
B4. Thresholds from realized validation negatives (decision-75, decision-78), subset rows with the prevalence correction (decision-77), three ablations (decision-83), q01 yes-share for TASK-30; aggregates under results/.

Open: over-length policy (after A1); near rule and tolerance for d1; how the B3 gate is enforced. Gap no task covers: TASK-17 has no validation positives to calibrate on.

Revised 2026-12-09 after the architectural review of the runner contract (decisions 109-111):
- Unreadable conversations (state over the limit) are saved as unreadable records and left out of both detectors' comparison rows (decision-110).
- A conversation that fails 3 attempts is saved as failed and the run goes on; failed ones are retried once when the order is done, while the clock allows; 5 failed conversations in a row stop the run, as a broken machine rather than bad data (decision-111, the stop confirmed by Yai).
- Each prefix records P(yes) per question, state_tokens (before any cut, shows no cut) and d1's input_tokens (cost) (decision-109).
- Scoring provenance is derived from the detector, the cap and a hash of the order; a resume refuses any difference; commit and library versions are recorded only.
- One process per output folder (lock file); ids differing only in case are refused.
- combine_run moves to Track B.

Track B revised 2026-12-09 (agreed with Yai after the alignment review; decisions 113 and 117-121), replacing B1-B4 above:
B1. The rule as code: AlertRule in grooming_eval.alert_rule (score, contributions, combine for D1Detector, fingerprint); MAIN is decision-113, ablations are one-value copies (decision-117).
B1b. combine_run writes the run's files into one private cache, after the gate opens (decision-118).
B2. Alert-alone check on realized validation negatives only, triggers and near misses per decision-119, plus each explicit question's 0.9 share; committed aggregate.
B3. David's one weight revision if it misses (decision-84).
B4. Freeze: a decision naming the fingerprint and commit; a test pins it (decision-117).
B5. Test-read gate (decision-118): the run stopped, the frozen fingerprint, TASK-39's step-1 check reported.
B6-B7. Sweep on the realized subset in TASK-39's subset format (decisions 114, 115): MAIN and three ablations, thresholds from realized validation negatives capped at 50, near tolerance per decision-120, decision-106 item 2 labels.
B8. q01 share for TASK-30 (decision-121).
Layers: contract, tests (quality reviewer), implementation (code reviewer), each a checkpoint with Yai. B2 onward run on real records only after the run stops on 2026-12-14.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-06 (agent, at Yai's direction): report aggregate results in the sweep file format TASK-11 sets, so notebooks/overview.py can compare detectors on the same grid (decision-39).

2026-12-07 (from TASK-10's alignment review, agreed with Yai): 'same threshold-setting protocol as Sentinel' (#3) means d1's operating threshold is chosen on the same validation carve-out of train (decision-58), never on train or test, even though d1 is not built from train; reuse TASK-11's helper. Take p and the max_fpr values from TASK-22, and report on the full split and on the flagged slice (decision-56).

2026-12-07, from TASK-12 (David's choice, written by Claude Code): save grooming_eval.questions.load().version with each run's results, so every result traces to the exact question wording and tags. Each version is pinned to a content hash (decision-64); version 2 is current.

2026-12-08, from the PR 31 review (Yai and David): before the question wording freezes, compare two wordings on the validation carve-out. Version 2 (current) against sharper 'no' criteria for the overlapping pairs: q03 adds to 'no' "or a request that the other go somewhere private or be alone, rather than a question about when they are"; q11 adds "or only asking when the other is alone or supervised, without asking them to be alone"; q05 adds "or calling the relationship special only because it is kept secret". Measure whether the share of prefixes where both questions in a pair answer yes goes down without lowering recall. Version 2 stays unless the comparison shows a benefit; adopting the new wording means version 3 and a new hash (decision-64).

2026-12-08, from TASK-12 (decision-82): the question set is now version 3 and frozen for the run. The pair-wording comparison (sharper no-criteria for q03/q11 and q05/q10) is built on version 3 and must finish before scoring starts, or be dropped. q04, q07, q13 and q15 need conversation history, so a short window weakens them; say so if a window is chosen.

2026-12-08 (Claude Code, at Yai's direction): the pair-wording comparison above (sharper no-criteria for q03/q11 and q05/q10) is dropped for this run. It needs two d1 runs on the validation carve-out, and scoring starts on 2026-12-09 with version 3 frozen (decision-82). If it is revisited after the run, adopting the wording would mean version 4, not version 3 as the earlier note says.

2026-12-08 (agent, at Yai's direction, from TASK-35): d1 is scored on the shared evaluation subset TASK-35 fixes (every test positive, test and validation negatives in a stable hash order, prefixes capped at 50 messages), not on the full test split. Score validation and test negatives in that hash order and save after each conversation, so a stopped run resumes and what finished is still a random sample; stop by clock or budget, never by results.

2026-12-08 (Yai, schedule): start by the morning of 2026-12-09 to reach decision-77's target, and by the evening of 2026-12-10 at the latest for its floor. Due 2026-12-14: the run stops by the clock when report writing starts. It needs TASK-12's question set (PR 31) merged and TASK-35's order by the start. TASK-25's alert rule is due 2026-12-13, not before the start, on the condition that this run saves every question's P(yes) for every prefix, so the rule can be applied after scoring. The rule is frozen before any PAN-2012 test result is read.

2026-12-08 (Yai): Yai runs this with the agent later on 2026-12-08. Before the run can start (checked 2026-12-08, evening):
- Question set v2 (TASK-12, PR 31): open, review required. d1 needs it frozen.
- Validation carve-out (decision-72, TASK-11, PR 37): carve_out is still a stub. The subset's validation negatives come from it, so this blocks the start.
- Evaluation order (TASK-35): implemented and tested on yai/task-35-eval-subset (evaluation_order, realized), not merged yet.
- Resumable runner: none exists. It should reuse TASK-11's cache format (sentinel_run write_cache/read_cache, private_io.private_path) with an append mode instead of a second format (asked of the TASK-11 session). It passes only messages 1 to 50 to prefix_answers, saves each conversation before the next, and on restart skips saved ids, with realized() checking the result.
- Configuration to record: MPS float16, batch size 1 (decision-77), question-set version, d1 snapshot revision, TASK-35's subset version.
- The Mac stays awake and on power for the whole run; claim this task when the run starts.

2026-12-09, from TASK-30 (Yai's call, written by Claude Code): report, as an aggregate, the share of positive and of negative conversations where q01 (age evidence) answers yes, from the answers the run already saves. In PAN-2012's positives the 'child' is an adult decoy, so a stated age may mark a sting log rather than a minor; this share explains the no-booster ablation's result. No separate count over chat text.

2026-12-09 (Claude Code, at Yai's direction, from TASK-35's second alignment review; left to this task's owner): status of the start list of 2026-12-08. Question set version 3 is frozen and merged (decision-82); the carve-out is merged with TASK-11 (decision-103: 8,995 validation negatives); TASK-35's order (evaluation_order, realized) reaches main with TASK-35's PR; no resumable runner exists yet. Cost: TASK-35 timed question-set version 2, whose prompts are about 9% shorter than version 3's, and version 3 has not been re-timed. From TASK-35's committed counts and TASK-36's per-conversation rates (an estimate, not a measurement), the target is about 102 machine-hours, not 111, because validation has fewer flagged-slice negatives than test (17% against 25%); the floor point is reached after about 51 hours, with about half the positives scored. realized() refuses a gap, so a conversation d1 cannot score stops the run: what to do with one (retry, or a recorded skip policy) is this task's decision before the run starts.

2026-12-09 (agent, at Yai's direction, from TASK-40): the run uses question-set version 4, not 3 (decision-107). Version 3 was cut by d1 (q01, q07, q08 lost their ends). Version 4 moves each question's criteria into d1's criteria field; ids, tags, roles and order are unchanged, and the alert rule applies unchanged (docs/alert-rule.md). Revisiting the overlapping-pair wording would now be version 5. Record QuestionSet.version (4) with the d1 snapshot revision.

2026-12-09 (Claude Code, at Yai's direction): Yai asked the agent to drive this task. Claude Code writes the plumbing and the core logic at Yai's direction, with Yai setting each design choice at checkpoints; DoD #5 (can explain the decisions without help) remains Yai's to attest. Decisions so far: decision-108 (whole prefix), decision-109 (storage, records, scope); batch size 1 from decision-77.

2026-12-09 (Claude Code, A1): scripts/check_d1_state_lengths.py counted d1's longest state per conversation in TASK-35's order with d1's tokenizer (results/d1_state_lengths.json). Positives: max 941 tokens. 6 negatives over the 15,360 limit (3 test, 3 validation); policy in decision-110. Runtime about 25 s.

2026-12-09 A2 (runner) done, written by an agent at @yaitorr's direction in three checkpointed layers: contract, tests (quality-reviewed), implementation (code-reviewed). src/grooming_eval/d1_run.py implements decisions 108-111. One addition to the approved contract: each record carries attempts (tries made, the end-of-order retry included), so a resumed run never retries a failed conversation twice. Verified: 71 runner tests, 1,201 tests in environments A and B, and seven deliberate breakages of the runner (gap check, clock check, retry-once, lock, streak reset, unreadable-in-streak, retry clock) each caught by a test. Open: the code reviewer's suggestion to add a first_suspicious property to Conversation (a core data type, the assignee's call). Remaining in Track A: the PAN-2012 runner script, the A3 smoke run on validation negatives, and the supervised start (deferred to later tonight). DoD #5 stays the owner's to attest.

2026-12-09 A3 smoke run (decision-112), agent-run at @yaitorr's direction: scripts/run_d1_pan2012.py smoke on the first 20 validation negatives with the real d1 (MPS float16, question set v4, batch size 1). Session 1 (--stop-in 1) stopped on the clock after 7 conversations; session 2 resumed with 7 already done, scored 13 and ended at the end of the order, so all 20 were scored, with none unreadable, failed or partial. Time: 173 s over both sessions against 178 s from TASK-35's fit (0.325 ms per input token per question). Writing the script, its tests caught a bug: d1_specs is a method, and the script had passed it uncalled; fixed before any real run. Remaining in Track A: the supervised start of the real run (scripts/run_d1_pan2012.py run), deferred by Yai to later tonight; it refuses a dirty checkout.

2026-12-09 Track B contract (Claude Code, at @yaitorr's direction): Yai accepted the plan's choices 1-10 (decisions 117-121); choice 11 is TASK-39's decision-115. Contract committed with bodies as NotImplementedError: grooming_eval.alert_rule (AlertRule, contributions, score, combine, fingerprint with FORMULA_VERSION), grooming_eval.d1_results (the PAN-2012 test-read gate bound to the run folder and order hash, validation_records, test_records, combine_pan2012; STOP_AT moved here from the script), grooming_eval.d1_eval (alert-alone check, age share, sweep inputs, first flags for TASK-28, per-prefix contributions for TASK-17), and in d1_run: order_sha256, lock_free, retry_pending, read_run(ids=...), combine_records, read_combined, public record_to_json/record_from_json. The architectural review's findings were folded in. Open for Yai: retry_pending opens every record file, test ones included, reading status and attempts only; the combined cache is read without a live gate.

2026-12-10 (agent, at @yaitorr's direction): the run's process leaked MPS memory. It scored its first 676 conversations with no failure; from 06:19 UTC on, 16 to 19 conversations an hour failed all 3 attempts with a torch RuntimeError (84 by 11:30 UTC, almost all long ones, from all three groups), and the rate fell from about 290 to 135 an hour. The process footprint was 44 GB (42 GB GPU) on a 32 GB machine. Three failed conversations scored in a fresh process on CPU and MPS through the run's own code. Restarted the process at 11:44 UTC (1,208 records kept, none partial). Fix per decision-126 (supersedes decision-111): empty_cache after every attempt, 2-hour sessions under scripts/supervise_d1_pan2012.sh, failed conversations retried once at the start of the next session, and one fresh process after 5 failures in a row before stopping. The quality review's findings were applied; removing the start retry is now caught by 4 tests. TASK-41 investigates the leak after the run.

2026-12-10 Track B tests (Claude Code, at @yaitorr's direction): Yai accepted both gate recommendations (decision-127; first numbered 126 before PR 47's run fix took that number). Tests for alert_rule, d1_results and d1_eval on synthetic records, written against the contract; they fail until the implementation lands (14 pass now: the rule's values, the stop time, and the guard that only d1_results reads or combines the PAN-2012 run). The quality review's findings are fixed: broken-rule cases that tested duplicates instead of their property, thresholds pinned to threshold_at_fpr on every prefix, a near miss isolated from a plain miss, the fingerprint's canonical form checked byte for byte, test files overwritten with unreadable bytes so any read before the gate fails, and the caller guard extended to attribute calls, module level and notebooks. MAIN_FINGERPRINT in tests/test_alert_rule.py is set when the implementation lands. Open with TASK-39 (Yai decides at its checkpoint 2): realized_order taking expect, recorded_provenance, left_out_ids replacing d1_eval.excluded_ids, and the gate checking the sample-check document's hash.

2026-12-10 Track B (Claude Code, at @yaitorr's direction): Yai approved TASK-39's d1_results proposals at TASK-39's checkpoint 2 (decision-129) and the gate's sample-check hash (decision-130). Track B now carries TASK-39's d1_results stubs word for word (realized_order taking expect, recorded_provenance, left_out_ids), drops d1_eval.excluded_ids, adds GateFile.check_sample_sha256, open_gate's check_sample, CHECK_SAMPLE and COMBINED_CACHE, and updates the tests. The changed tests have not had a quality review yet; implementation waits on Yai's yes.

2026-12-11 Track B implementation (Claude Code, at @yaitorr's direction): alert_rule, the d1_run reading helpers, d1_results (gate and readers) and d1_eval are implemented; all 1,239 tests pass. MAIN's fingerprint is pinned at 4fb2ae07b6acea73ba033d7e65b7d9495fb95271d5c3d2b1f384f217a923ea18 and changes only by decision-84's one revision. Contract changes: recorded_provenance takes the order (file names do not say which ids are validation), approved by Yai on 2026-12-11 in TASK-39's session; d1_run.saved_ids is new and public, replacing d1_results' use of a private name. The code review found no path that reads a test record's answers before the gate; its findings fixed: an unreadable gate file now closes the gate, age_share's decile edges are compared directly (int(p*10) put values just under 0.9 in the top bin), a group with nothing scored shows n_scored 0, d1_run.saved is in the caller guard, read_run with no ids returns the expected provenance. Not changed, for Yai to weigh: integrity errors (mixed provenance, a gap) name a conversation id in their ValueError, as d1_run and eval_subset already did; a GatePass can still be built by hand. Remaining Definition of Done items about explaining the code are Yai's to attest.

2026-12-11 Checkpoint 4: Yai approved the Track B implementation ("all looks good") and chose to keep integrity errors as they are, naming a conversation id but never an answer or a score ("no need" to change them to counts only).

2026-12-11 Pre-stop preparation (Claude Code, at @yaitorr's direction): main merged into Track B (sweep schema 3). scripts/d1_pan2012_results.py runs each post-stop step as one command (check, gate, open, sweep, age-share), rebuilding the order and expected provenance from the data and code; its review's findings are fixed (see the commit). Safety choices made in it, for Yai to confirm: check refuses before the stop and will not replace its output without --force; gate refuses a second gate file, a missing check document, or an alert-alone check for another rule; sweep and age-share refuse a cache whose gate file names another rule. The sweep reports MAIN at 5% and 1%, as Sentinel's does. Read-only rehearsal on the live run's folder (Yai's permission, 2026-12-11): expected provenance and order match; 2,405 scored validation negatives, none left out; nothing written, no outcome shown. Suite passes in environments A and B.

2026-12-11 Yai chose to keep the post-stop steps' order by discipline: scripts/d1_pan2012_results.py enforces only the stop (decision-106) and the test-read gate (decisions 118, 127, 130). The script's own extra refusals were removed. Reported points stay MAIN at 5% and 1%.

2026-12-14 (agent, at @yaitorr's direction): the real PAN-2012 d1 run is done. It started 2026-12-10 02:37Z and stopped on the clock at 17:00Z on 2026-12-14 (noon EST, decision-106), with 15,798 of the 18,337 conversations in TASK-35's order saved (86%) and 2,539 not reached: 15,794 scored, 4 unreadable (decision-110), 0 failed. The first process leaked MPS memory and 85 conversations failed all three attempts; under decision-126 (from 12:01Z on 2026-12-10, scripts/supervise_d1_pan2012.sh with 2-hour sessions) each was retried once in a fresh process and all 85 scored, and no attempt failed afterwards. The memory stayed at about 3 to 6 GB per session after the fix. The rate settled at about 155 to 165 conversations per hour, against about 174 needed to finish the order by the stop, so the run ended on the clock as decision-106 allows; what finished is a prefix of the salted-hash order. Sessions recorded commit c88fdfe, then 2d57ea7 after main was merged on 2026-12-11; the commit is a recorded-only key and neither change touched the order, d1 or the script. Two short lid closures (about 1 and 3 seconds) paused nothing measurable. The records were copied to the main checkout's results/private/d1_pan2012/ (git-ignored), with the log beside them; per-file SHA-256 and the record count match the worktree original, and Track B's post-stop steps read that copy with --out. A gap found after the stop: a conversation with no non-empty messages gives no prefixes, and the runner saves it as scored with zero rows (3 validation negatives); the runner has no status for nothing to score, so the post-stop steps must handle it, and the CONDA run will meet the same case. Remaining from the run: TASK-41 (the leak's cause).

2026-12-15 Revision (Claude Code, at @yaitorr's direction; decision-154): David answered on PR 48: raise q09 and q14 only, try candidates on validation, pass at 5% with certain age. Candidates tried, all on the validation negatives only with the test set sealed:
- grid 1: q09 and q14 each 1.00 to 3.00 in steps of 0.05; for each q09 the smallest passing q14 was kept. The smallest pairs: (1.00, 1.05), (1.05, 1.10), (1.10, 1.10), (1.15, 1.15).
- grid 2: q09 1.00, q14 1.00 to 1.30 in steps of 0.01. q14's margin over the 5% threshold with certain age: -0.016 at 1.00 (near), +0.0002 at 1.05 (first pass), +0.019 at 1.10, +0.044 at 1.18 (first above the near tolerance, 0.044), +0.081 at 1.30. q09 passes throughout (+0.12 at 1.00, +0.05 at 1.30).
Yai chose q14 = 1.18: the smallest weight passing by more than the near tolerance. q09 and q06 stay at 1.0. The check is rerun once on the revised rule, and the rule is frozen.

2026-12-15 Correction (Claude Code): q14 = 1.18 in the note above was the agent's misreading of grid 2. Its margin, +0.0438, is just under its own rule's tolerance, 0.0444. A code reviewer caught it after the check had been rerun once on 1.18; that rerun was never committed. Yai chose 1.19 (margin +0.0465, tolerance 0.0445), the first weight in grid 2 that clears its own tolerance. The check ran on 1.19, and the rule is frozen (decision-154, fingerprint 38173e692bd4...). Report.md's weight table and rule paragraph were updated to match; Yai is giving David a heads-up on Teams.

2026-12-15 Ticked before merging PR 48 (Claude Code, at @yaitorr's direction):
- AC #1: every evaluated prefix's P(yes) per question is saved under results/private/ (the 2026-12-14 run note).
- AC #4: the resumable runner and its stop-and-resume test landed with PR 47, and the real run resumed across 2-hour sessions with nothing lost.
- DoD #1: ruff check and pytest pass, in environments A and B.
- DoD #2: the hygiene test passes; only aggregates are committed.

Open until the test-read steps run (gate, open, sweep, age-share), on a branch from main after the merge:
- AC #2: the rule is frozen before any test read, but not yet applied to test.
- AC #3: aggregate test results are not yet committed.
- DoD #3: the sweep's output has not been inspected yet.
- DoD #4: the post-stop commands are not yet recorded as run.

DoD #5 is Yai's to attest. The task stays In Progress.

2026-12-15 Gate fix (Claude Code, at @yaitorr's direction), on yai/task-13-test-read: the gate now opens only on a check document that records a passing step-1 check, as decision-134 assumed. d1_results.require_passing_check reads it with subset_check.check_from_document, which recomputes the verdict from the counts. The gate command checks it before writing a gate file and hashes the same bytes it checked. open_gate re-checks it at every open and is the enforcement point. The committed results/sentinel_pan2012_check_sample.json passes. Quality and architectural reviews: findings fixed (read once, every unmet condition named, overflow and recursion caught, no path in messages, a whole SubsetCheck and a hand-edited verdict refused, mutants killed). Open for Yai: record the condition as a decision amending decision-130 (decision-134 assumes it, 130 does not state it); whether the gate should also tie the document to this run (realized_ids_sha256, the sweeps' digests) or leave that to the attestation; moving the reader into subset_check, shared with run_subset, as a TASK-39 follow-up. A change to the check document's format closes an attested gate until step 1 is rerun.

2026-12-15 Test read (Claude Code, at @yaitorr's direction), on yai/task-13-test-read (PR 63).

Gate (bfbd692), attested by Yai: rule frozen at 3545e7a (decision-154, fingerprint 38173e692bd4...), TASK-39's passing step-1 check (SHA-256 a85a78bb...). open combined 15,798 records once: 3 test negatives and 1 validation negative unreadable, 0 failed. sweep and age-share wrote results/d1_pan2012_sweep.json and results/d1_pan2012_age_share.json (42ff9c2); aggregates only, hygiene test passes.

Ticked:
- AC #2: the rule applied is MAIN at the fingerprint the gate pins, frozen before any test record was read.
- AC #3: thresholds come from the realized validation negatives (decisions 75 and 78), as for Sentinel; aggregates are committed under results/.
- DoD #4: reproduce steps are recorded below.

Result: d1 does not separate the groups. MAIN at 5%: recall 51/3,220 (1.6%) at FPR 250/6,286 (4.0%); at 1%: 6/3,220 at 50/6,286. AUC over each conversation's highest score is 0.42; labels were checked. The ablations do not change this (no-booster at 5%: 2.0%).

Reproduce. d1 revision 02b55d7076f15129e59ab3f94783f32c4b088674, MPS float16, batch size 1, question set version 4, TASK-35's salted-hash subset order, prefixes capped at 50. The run used scripts/supervise_d1_pan2012.sh (scripts/run_d1_pan2012.py run, 2-hour sessions, decision-126) at commit c88fdfe, then 2d57ea7, stopping at STOP_AT (2026-12-14 noon EST). Then, with --data at the PAN-2012 folder and --out at the run folder:
1. uv run python scripts/d1_pan2012_results.py check --out <run> --data <data>
2. uv run python scripts/d1_pan2012_results.py gate --attested-by <handle> --rule-commit <commit>
3. uv run python scripts/d1_pan2012_results.py open --out <run> --data <data>
4. uv run python scripts/d1_pan2012_results.py sweep --data <data>
5. uv run python scripts/d1_pan2012_results.py age-share --data <data>

Still open: DoD #3 (inspected as rows and aggregates; a results-page view is not built yet) and DoD #5 (Yai's to attest).

2026-12-15 Results page (Claude Code, at Yai's direction): Yai chose to add d1's section to the results page in TASK-13 rather than wait for TASK-42; TASK-42 refines it. It shows the reported points (MAIN at 5% and 1%) in Sentinel's layout, the three ablations, and q01's share per group. On subset rows, precision and false alarms per catch show the population estimate labelled 'adjusted' (decision-115), greyed when it rests on fewer than 10 catches; the review-cost and calibration placeholder now names TASK-42 and TASK-17. The editorial reviewer's findings were applied: the notes state only what was measured (d1 ranks harmless chats above grooming; q01 fires about equally in both groups) and leave the cause unmeasured, and they say d1's thresholds and sample differ from Sentinel's. Rendered at desktop width and 375 px. Left for others: report.md still says d1 was not run (lines ~163, 376, 518, 645-659); decision-149 rests on 'TASK-13 did not run', now false; both are Yai's and David's call.

2026-12-15 Report and recommendation (Claude Code, at Yai's direction): Yai asked to carry d1's results into the report draft and the video slides (898018e), including David's sections (privacy, policy recommendations, trustworthy computing), and to replace decision-149. decision-156 was proposed by Yai, approved by David in PR 63 with two wording edits, and accepted (7aa7aca); decision-149 is superseded. The brief was checked: it names no preferred detector, so no brief edit. Review fixes from the second alignment and editorial reviews: the d1 claims are scoped to our question set and alert rule, the ablation and age-question wording states only what was measured, Sentinel's subset row (22.9% at 2.7%) is in 'd1 on the Subset', and review costs compare like with like (39 vs 33.5 first reviews per 1,000). d1's reported points (MAIN at 5% and 1%) follow decision-54. DoD #5 for David's sections is David's to attest.

2026-12-15 Post-hoc per-question diagnostic (Claude Code, at Yai's direction, after the second alignment review): d1's pipeline never met a grooming conversation before the test read (d1's validation holds negatives only), so a below-chance result could be a fault. scripts/d1_pan2012_question_share.py writes results/d1_pan2012_question_share.json (aggregates only; the rule is unchanged). Labels match groups and every row has 15 answers. Questions whose content should differ do, in the right direction (q03 53% vs 34% of harmless test, q12 91% vs 80%, q11 12% vs 6%), which rules out a direction or alignment fault. The alert-driving questions do not separate (q06 38% vs 40%, q09 12% vs 13%, q14 43% vs 51%), and q01 fires more on harmless chats (51% vs 63% at any prefix). Shares are of conversations whose highest P(yes) reaches 0.5. Run: cd scripts && uv run python d1_pan2012_question_share.py --data <PAN-2012 folder>. The agent read results/private/d1_pan2012_answers.jsonl.gz and data/pan2012 (the order) to compute it; nothing raw was printed.

2026-12-15 DoD #5: attested by Yai (@yaitorr) in the session on 2026-12-15, that Yai can explain the decisions without help; ticked by Claude Code at Yai's instruction. David's sections of the report (privacy, policy recommendations, trustworthy computing) remain his to attest. Final checks: ruff clean; scripts/test_envs.py A ok, B ok (1,972 passed in A).
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
d1 ran on PAN-2012's shared subset under the frozen alert rule (question set version 4; q14 raised once to 1.19, decision-154), and its test answers were read only through a gate that opens on a passing step-1 check (decision-157, amending 118 and 130). Result: at the 5% target d1 catches 51 of 3,220 grooming conversations (1.6%) at 4.0% false alarms, fewer than random flagging would; no ablation beats random; Sentinel catches 22.9% at 2.7% on the same subset. A post-hoc per-question check rules out a pipeline fault: questions that should separate do (q03, q11, q12), while the alert-driving ones (q06, q09, q14) fire as often on PAN-2012's adult sexual chat as on grooming. Committed aggregates: the gate file, the sweep, q01's age share and the per-question share. The results page, report draft and video slides carry the result; the report's recommendation changed to Sentinel under stated controls (decision-156, approved by David, superseding decision-149). Dependent tasks were noted, and TASK-15 and TASK-42 gained criteria for the per-question finding. Follow-ups: TASK-37's paired comparison once this merges; TASK-42's page refinements; d1 figures in the report. Code and text written by Claude Code at Yai's direction.
<!-- SECTION:FINAL_SUMMARY:END -->
