---
id: TASK-12
title: Write the d1 question set
status: Done
assignee:
  - '@dbmn2212'
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-09T10:23:41Z'
due_date: '2026-12-09'
labels:
  - d1
  - track-both
milestone: m-1
dependencies:
  - TASK-6
  - TASK-21
references:
  - https://doi.org/10.1016/j.chiabu.2021.105392
  - https://doi.org/10.18653/v1/2025.naacl-long.241
documentation:
  - >-
    backlog/decisions/decision-60 -
    The-d1-question-set-has-one-yes-no-question-per-strategy-two-where-a-strategys-explicit-and-implicit-forms-have-different-roles-plus-one-age-evidence-question.md
  - >-
    backlog/decisions/decision-61 -
    d1-questions-refer-to-any-speaker-and-carry-the-taxonomys-explicit-or-implicit-framing-unchanged.md
  - >-
    backlog/decisions/decision-62 -
    Each-d1-questions-yes-no-criteria-go-into-its-instructions-and-the-test-checks-the-questions-against-a-strategy-list-written-once-in-the-test.md
  - >-
    backlog/decisions/decision-63 -
    A-d1-questions-tags-are-a-strategy-ID-none-for-the-age-booster-a-list-of-the-taxonomy-forms-it-covers-and-one-role.md
  - >-
    backlog/decisions/decision-64 -
    Each-version-of-the-d1-question-set-is-pinned-to-a-hash-of-its-questions-and-tags-so-any-change-needs-a-new-version.md
  - >-
    backlog/decisions/decision-82 -
    The-d1-question-set-moves-to-version-3-taking-the-nine-wording-changes-from-the-TASK-12-answerability-review-and-is-frozen-for-the-PAN-2012-run.md
priority: high
type: task
ordinal: 12000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
d1 answers typed questions with calibrated probabilities, so the questions encode what we treat as warning signs. They target grooming and approach stages (sexualized talk, image requests, secrecy, isolation, checking whether adults are around, pushing to meet or change apps) following Ringenberg et al. (2022). Age and location questions are context-only: An et al. (2025, §3.1) label the personal-information stage non-risky because it can occur in regular dialogues, but they do not measure how common these asks are in benign chat. The one exception is that age evidence acts as a booster of other strategies' signals (decision-27); TASK-25 sets how much, and its ablation tests whether promoting these questions to weighted inputs helps, in which case AC #2 would need rewording. The policy lead owns the explicit-versus-implicit framing (docs/grooming-taxonomy.md).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Question set versioned in the repo with type (yes/no, choice or score) and criteria per question
- [x] #2 Context-only questions are marked per taxonomy form and never contribute to the score on their own; the age question is marked as the booster, whose use TASK-25 defines
- [x] #3 Each question traces to a strategy ID and form in the grooming-strategy taxonomy
- [x] #4 Explicit-versus-implicit framing decided by David as policy lead and written down, and Yai has reviewed that every question is answerable by d1 in its declared type (yes/no, choice or score)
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
1. Contract: design calls (decisions 60, 61), question wording and yes/no criteria per question, metadata (strategy, form, role). David decides; Yai checks answerability (AC #4).
2. Versioned file: questions as d1 specs, with metadata kept separate from the spec the wrapper passes to d1. Location and format are Yai's call.
3. Check: a test that every question traces to a taxonomy strategy and form, every strategy is covered, and context-only and booster roles are marked.
4. Record and open a PR. Wording is frozen before any PAN-2012 test result; any wording check uses only the validation carve-out.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Hand-off: David (policy lead) owns this task and its framing. This task waits on TASK-21 (taxonomy) and TASK-6 (d1 smoke test). Once TASK-21 is done, question drafting and mapping to the taxonomy can proceed while TASK-6 is still in progress; a working model is only needed for a final sanity check.

2026-12-07: Claude Code drafts at David's direction (policy lead). Draft and design notes kept in the project's shared files until the question file lands in the repo. Plan checked against the project brief by an alignment reviewer before it went to David.

2026-12-07 (Claude Code, at David's direction): question file src/grooming_eval/questions/d1_questions.json (format chosen by Yai: d1 spec kept apart from strategy/form/role tags), loader grooming_eval.questions.load() returning a versioned QuestionSet whose d1_specs() feeds D1Detector, and tests/test_d1_questions.py tracing every question to the taxonomy (decision-62). A quality reviewer found the first tag-leak check too weak, a cross-reference to another question inside q10's criteria, and no checks for role words, duplicate text or the wrapper accepting the set; all fixed, and mutations of each now fail the tests. Whole default suite: 415 passed, 77 skipped. Still to do: Yai's answerability review (AC #4); David's attestation (DoD #5) is his.

2026-12-07 alignment review before the PR (second run), for David to decide; nothing settled:
- Proposed brief edit (decision-55), needs a team member's approval in this PR before it is published. Section: the d1 description. Now: 'Answers a set of typed questions (yes/no, pick one, rating)' and 'evidence that the other person is a minor strengthens the other signals'. Contradicted by decision-60 (every question is yes/no) and decision-61 (questions never assume who is who). Proposed: 'Answers a set of yes/no questions, one or two per strategy' and 'evidence that any participant is a minor strengthens the other signals'.
- Open for David: the AGE/none and 'both' tags are not taxonomy forms (TASK-25 AC #1 expects strategy ID and form); q01's 'an adult age is stated' no-criterion could suppress the booster when another speaker is a minor; q08's merged wording may under-cover GS-05's implicit form; the game/trash-talk exclusions in the no-criteria shape TASK-15's false positives.
- Not yet done: an architectural review of the new grooming_eval.questions module (a contract TASK-13 and TASK-25 use), and scripts/test_envs.py (environment A). Suggested for TASK-13 (not edited here): record QuestionSet.version with each run.

2026-12-07 architecture review, at David's direction (agent wrote the code): A) QuestionSet.by_id(), load()/parse() reject repeated ids, unknown strategy IDs and malformed entries, the 'noul' field is documented as P(yes), unused 'taxonomy' key dropped; B) tag schema per decision-63; C) version pinned to a content hash per decision-64; D) file stays in src/grooming_eval/questions/. Quality review findings fixed (strict ASCII GS-NN match, per-rule error checks, missing/extra keys, bad version).

2026-12-07 open items (David's choices): q01 no-criterion now needs every stated age to be 18 or over, so one adult age cannot hide a minor; q08 also catches a gradual shift to voice or camera (GS-05 implicit); game and trash-talk exclusions kept, flagged in TASK-15's notes for measurement. Question set version 2.

2026-12-07: David approved the proposed brief edit's wording as written above (section: the d1 description; new wording 'Answers a set of yes/no questions, one or two per strategy' and 'evidence that any participant is a minor strengthens the other signals'). Per decision-55 it is published only after a team member approves it in PR #31.

2026-12-08 (Claude Code, at Yai's direction): Yai reviewed every question for answerability by d1 as a yes/no question (AC #4), in PR #31. Six pass as written; nine (q01, q02, q04, q07, q08, q09, q12, q14, q15) have wording suggestions posted as inline review suggestions, for David to accept or answer; accepting any means version 3 (decision-64). Yai accepted q13 at weight 0 (decision-68). AC #4 ticked at Yai's instruction to record that the review is done.

2026-12-08 (Claude Code, at Yai's direction): Yai approved the proposed brief edit in PR #31 (decision-55), and it is now published. In the brief's d1 description, 'typed questions (yes/no, pick one, rating)' became 'yes/no questions, one or two per strategy', and 'evidence that the other person is a minor' became 'evidence that any participant is a minor'. The brief's December 8 update line records the change.

2026-12-08: the assignee accepted all nine wording changes from the answerability review (decision-82). Question set version 3, hash pinned in tests/test_d1_questions.py; frozen for the PAN-2012 run starting 2026-12-09. Claude Code applied the changes at David's direction. Not added: a separate question on meeting somewhere non-public (would need its own question and decision).

2026-12-08 (Claude Code, at Yai's direction as repo owner, before merging PR #31): ticked AC #1-#3 and DoD #1-#4 on David's behalf, with evidence. AC #1-#3: tests/test_d1_questions.py checks the versioned set, the yes/no type and criteria, the context-only and booster roles, and the trace of every question to a strategy and form (49 pass on version 3). DoD #1: ruff passes and the suite passes in environments A and B (536 passed; the only errors were missing model weights in a fresh checkout). DoD #2: questions written by hand; repo hygiene tests pass. DoD #3: no rendered output was produced. DoD #4: version 3 is pinned to its content hash (decision-64, decision-82), and TASK-13 records the version with each run. Not ticked: DoD #5 is David's attestation, so the task stays In Progress until he ticks it and marks it Done.

2026-12-09: David attested DoD #5 (can explain the decisions without help) after a walkthrough of decisions 60-64 and 82 and his own wording calls. Ticked by Claude Code at David's word.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
The d1 question set: 15 yes/no questions in src/grooming_eval/questions/d1_questions.json, one per taxonomy strategy and two where a strategy's explicit and implicit forms have different roles, plus an age-evidence booster (decisions 60-63). Each entry keeps d1's spec apart from its strategy, form and role tags; grooming_eval.questions.load() returns a versioned QuestionSet, and each version is pinned to a content hash (decision-64). Version 3 takes the nine wording changes from Yai's answerability review and is frozen for the PAN-2012 run (decision-82). q13 is kept as reviewer context at weight 0 (decision-68). Overlapping pairs count once in the alert rule (decision-69, on PR 33); the sharper pair wording was dropped for this run. Tests: 49 question-set tests; the suite passes in environments A and B. Brief edit approved and published. Follow-ups: David attests DoD #5 and marks the task Done; TASK-13 records the version with each run. Claude Code drafted the questions, code and tests at David's direction, with review changes at Yai's.
<!-- SECTION:FINAL_SUMMARY:END -->
