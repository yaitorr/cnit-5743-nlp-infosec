---
id: TASK-35
title: Fix a shared, seeded PAN-2012 evaluation subset that d1 can afford
status: Done
assignee:
  - '@yaitorr'
created_date: '2026-12-08T15:05:34Z'
updated_date: '2026-12-09T19:21:42Z'
due_date: '2026-12-09'
labels:
  - track-tech
  - experiment
milestone: m-1
dependencies: []
documentation:
  - >-
    backlog/decisions/decision-77 -
    d1-and-Sentinel-are-compared-on-every-PAN-2012-test-positive-plus-7300-test-and-7300-validation-negatives-taken-in-a-salted-hash-order-with-prefixes-capped-at-50-messages.md
  - >-
    backlog/decisions/decision-78 -
    Sentinel-and-d1-comparison-rows-take-both-thresholds-from-the-same-realized-validation-negatives-capped-at-50-messages-and-d1-is-reported-on-the-subset-only.md
priority: high
ordinal: 29000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
d1 answers every question on every prefix of a conversation, and its cost grows with prefix length (docs/early-detection-harness.md, d1 section; docs/d1-environment.md). Measured token counts on PAN-2012 test (155,128 conversations, 2,058,781 messages) put the full split at roughly 1,700 MPS hours for the 15 questions of PR 31, far past the 2026-12-14 cut-off (decision-59). TASK-13 therefore needs a subset of test, and d1 needs a sample of the validation carve-out negatives to set its threshold (decision-58), both fixed in advance from aggregate counts only, never from scores. TASK-11 caches a Sentinel score per test conversation in results/private/, so Sentinel can be reported on the same subset at no extra cost: the comparison is paired, and Sentinel full versus subset shows how representative the subset is. Yai chose on 2026-12-08 to cap scoring at the first 50 messages of each conversation (a flag at message 50 earns about 4% of full latency credit at p = ln(3)/14, decision-53) and to score negatives in a fixed hash order, so a stopped or resumed run still leaves a random sample. Sentinel's subset results are TASK-11's sweep work (noted there), not this task's.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 The subset holds every test positive, plus test negatives and validation negatives each taken in a stable hash order with a target of 7,300 and a floor of 3,650, sized from confidence-interval half-widths at FPR 2.5%, 5% and 10% (1% for comparison, decision-54) on the full split and the flagged slice (decision-56), and from d1 cost measured with batching on MPS float16 at 15 questions with prefixes capped at 50 messages; only lengths, labels and slice flags are used, never detector scores
- [x] #2 A Backlog decision records, before any detector result on the subset is seen: the membership rule and order, the salts and the rule that fixed them (no trying several), the target and floor, the 50-message cap, and that a run stops by clock or budget and never by results, the reported subset being what finished in hash order
- [x] #3 Membership and order are pure functions of the conversation id and a salt using hashlib: deterministic across processes, independent of input order, and nested (the first n of a longer order equal a shorter one); tested on synthetic conversations only
- [x] #4 Aggregate counts of the chosen subset by label and slice (conversations, messages, prefixes under the cap; no ids) committed under results/
- [x] #5 A doc describes the evaluation-set sweep dimension (full, or subset with the 50-message cap applied to both detectors and to validation), the prevalence correction of precision, latency-weighted F1 and reviews per 1,000 using realized sampling fractions (raw subset precision never shown unlabelled), and the Sentinel full-versus-subset check
- [x] #6 A decision clarifies decisions 56 and 58 for the subset: d1 is reported on the subset only, both detectors' comparison rows take thresholds from the same validation sample, Sentinel's full-split results keep the threshold from the whole carve-out; it carries the proposed brief edit for a team member to approve in the pull request (decision-55)
- [x] #7 ruff check, pytest and scripts/test_envs.py pass in environments A and B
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
2026-12-08 (agent, at Yai's direction): Claude Code drives this task for Yai (decision-11); Yai sets direction and makes every design call, and the Definition of Done items about explaining the decisions are Yai's to attest. An alignment reviewer checked the plan before it was proposed (decision-38). Sizing inputs measured with d1's tokenizer on PAN-2012 as per-stratum totals only (no text, no ids). Follow-up: TASK-11's validation carve-out helper and this task's subset helper should share one hash primitive once both exist; TASK-11's files are owned by its own session.

2026-12-08 (agent, at Yai's direction via the TASK-11 session): TASK-11's side of the evaluation-set dimension lives in draft PR #37 (branch yai/task-11-sentinel-pan2012); its sweep format is SweepFile, Grid and SweepRow in src/grooming_eval/evaluation.py. This branch does not edit TASK-11 or that module. Any change here that TASK-11 needs (subset definition, the 50-message cap, the validation-negative sample for subset thresholds) goes to the TASK-11 session or into this task's PR description with a link to PR #37.

2026-12-08 (Yai, schedule): due the morning of 2026-12-09. TASK-13 cannot start until this helper gives it the order, and every hour after that comes off the PAN-2012 sample.

2026-12-08 (agreed with the TASK-11 session): tests/test_eval_subset.py and PR 37's tests/test_hash_order.py both test hash_order. Whichever of the two PRs merges second moves this task's hash_order tests (known answer with a non-ASCII id, input order, permutation, nesting, repeat, salts, not id order) into tests/test_hash_order.py and drops the overlapping ones there.

2026-12-09 (Claude Code, at Yai's direction): main merged in after TASK-11 (#37). This branch merged second, so the general hash_order tests moved into tests/test_hash_order.py. Counts committed (results/pan2012_eval_subset_counts.json, scripts/count_eval_subset.py): 18,337 conversations at the target, 216,430 prefixes under the cap; the carve-out has 8,995 validation negatives (decision-103). group_of now holds the split-and-label rule. Second alignment review, with Yai's choices: the floor point keeps decision-77's interleaving, so it holds 1,868 positives (Yai); Sentinel's subset rows and the full-versus-subset check go to a new task, TASK-39 (Yai); gaps in TASK-13, TASK-15, TASK-18 and TASK-37 are noted on those tasks. Brief edit: TASK-11's proposed edit (2026-12-08) and decision-78's touch the same sentence and neither was published, so this PR proposes them as one (Yai). Section 'What we'll measure', Early detection. Now: 'How many messages into a predatory conversation does each approach first flag it, at a fixed low false-positive rate? Data: PAN-2012.' What contradicts it: thresholds are set on held-out training chats for a target rate (decisions 54, 72 and 75), and d1 cannot read every test chat before 2026-12-14, so the detectors are compared on a sample read up to message 50 (decisions 77 and 78). Proposed: 'How many messages into a predatory conversation does each approach first flag it, at a threshold fixed on held-out training chats for a target false-positive rate (5% preferred; 2.5%, 10% and 1% alongside), reporting the rate it reaches on test? Data: PAN-2012. d1 is too slow to read every test chat before our deadline, so we compare the two detectors on every grooming conversation plus a random sample of harmless ones, each read up to its 50th message, with both thresholds set on the same held-out harmless chats. Sentinel is also reported on the whole test set.' This replaces the wording in decision-78 and in TASK-11's note; a team member approves it in this PR.

2026-12-09 (Claude Code, at Yai's direction, before the PR): evidence for each item. AC #1: decision-77 records the groups, target 7,300 and floor 3,650 sized from interval half-widths at 1%, 2.5%, 5% and 10% on the full split and the flagged slice, and d1 cost timed on MPS float16 with 15 questions at batch sizes 1, 4 and 16 and the 50-message cap; only lengths, labels and slice flags were used. AC #2: decision-77 was accepted before any detector result exists on the subset, with the order, salts, target, floor, cap and clock-or-budget stop. AC #3: hash_order and evaluation_order are pure functions of id and salt over hashlib; a known-answer test pins the formula (so no process-dependent hashing), and property tests cover input order and nesting, all on synthetic conversations. AC #4: results/pan2012_eval_subset_counts.json, counts only. AC #5: docs/evaluation-subset.md. AC #6: decision-78, whose brief edit this PR now proposes combined with TASK-11's (note above), for a team member to approve. AC #7 and DoD #1: ruff passes; scripts/test_envs.py passes at d6fb6a7, environment A 1,038 passed, B 1,064 passed, none failed. DoD #2: tests/test_repo_hygiene.py passes; nothing under data/, artifacts/ or results/private/ is committed beyond the placeholders, and the reviewers saw code, plans and aggregates only. DoD #3: the counts file was read as a table and the doc rendered to HTML and checked (one h1, h2 sections, four tables with consistent widths). DoD #4: uv run python scripts/count_eval_subset.py --data data/pan2012; salts and version in decision-77; question-set and d1 pins are TASK-13's to record per run. DoD #5: Yai attested on 2026-12-09 that they can explain the decisions without help, and asked Claude Code to tick it on his behalf; ticked at Yai's word.

2026-12-09 (Claude Code, at Yai's direction): Yai approved the combined brief edit; the approval is recorded on PR 44 (https://github.com/yaitorr/cnit-5743-nlp-infosec/pull/44#issuecomment-7562912951), posted from Yai's account at their request. Published to the brief the same day, with a line in its December 9 update note. This supersedes the pending wording in decision-78 and in TASK-11's note of 2026-12-08.

2026-12-09 (Claude Code, at Yai's direction): proposed brief edit (decision-55), from TASK-35's second alignment review, for a team member to approve in PR 44. Section 'Where we stand'. What contradicts it: TASK-11 (the Sentinel run on PAN-2012) is merged and its results are published, and TASK-35's shared sample is fixed, but the brief still lists the run's design as in review and Sentinel's first results as next.
- 'Done' bullet. Now ends: '...and the threat model of how grooming escalates. The remaining work is ranked by what the report needs.' Proposed: '...and the threat model of how grooming escalates. Sentinel's first results on PAN-2012 are in, on the whole test set, and so is the random sample of test chats on which Sentinel and d1 are compared. The remaining work is ranked by what the report needs.'
- 'In review' bullet. Now: 'The design of the Sentinel run on PAN-2012, the trustworthy-computing analysis, and the plan for the report and video.' Proposed: 'The trustworthy-computing analysis, and the plan for the report and video.'
- 'Next, before the report' bullet. Now begins: 'Sentinel's and d1's first results on PAN-2012;' Proposed: 'd1's results on PAN-2012, and both detectors compared on the shared sample;'
- Update note, added to December 9: '"Where we stand" now lists Sentinel's first results and the shared sample as done.'

2026-12-09 (Claude Code, at Yai's direction): Yai approved the 'Where we stand' brief edit; the approval is recorded on PR 44 (https://github.com/yaitorr/cnit-5743-nlp-infosec/pull/44#issuecomment-7562993542), posted from Yai's account at their request. Published to the brief the same day, with a line in its December 9 update note.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
The shared PAN-2012 evaluation subset that d1 can afford, on which Sentinel and d1 are compared: every test positive (3,737) plus 7,300 test and 7,300 validation negatives (floor 3,650 each), each group in a salted SHA-256 order (hash_order, shared with the carve-out, decision-80), the groups advanced at the same share of their targets, prefixes capped at 50 messages, and a run stopped by clock or budget, never by results (decision-77). decision-78 sets how thresholds and reporting work on it. Code: grooming_eval.data.eval_subset (group_of, interleave, evaluation_order, realized), tested on synthetic data with known-answer and property tests checked against deliberately wrong implementations. Counts: results/pan2012_eval_subset_counts.json, 18,337 conversations and 216,430 prefixes under the cap at the target; at the floor point only 1,868 positives are scored, which Yai kept. Doc: docs/evaluation-subset.md (the sweep dimension, the prevalence correction, the Sentinel full-versus-subset check, expected precision). The suite passes in environments A and B. Follow-ups: a team member approves the combined brief edit in this PR; TASK-39 adds Sentinel's subset rows and the check; TASK-13 needs a resumable runner and a policy for a conversation d1 cannot score; question-set version 3 has not been re-timed. Claude Code wrote the code, tests, doc and Backlog entries at Yai's direction; Yai made every design call and attested DoD #5.
<!-- SECTION:FINAL_SUMMARY:END -->
