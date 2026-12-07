---
id: TASK-12
title: Write the d1 question set
status: In Progress
assignee:
  - '@dbmn2212'
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-07T11:58:59Z'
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
type: task
ordinal: 12000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
d1 answers typed questions with calibrated probabilities, so the questions encode what we treat as warning signs. They target grooming and approach stages (sexualized talk, image requests, secrecy, isolation, checking whether adults are around, pushing to meet or change apps) following Ringenberg et al. (2022). Age and location questions are context-only: An et al. (2025, §3.1) label the personal-information stage non-risky because it can occur in regular dialogues, but they do not measure how common these asks are in benign chat. The one exception is that age evidence acts as a booster of other strategies' signals (decision-27); TASK-25 sets how much, and its ablation tests whether promoting these questions to weighted inputs helps, in which case AC #2 would need rewording. The policy lead owns the explicit-versus-implicit framing (docs/grooming-taxonomy.md).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Question set versioned in the repo with type (yes/no, choice or score) and criteria per question
- [ ] #2 Context-only questions are marked per taxonomy form and never contribute to the score on their own; the age question is marked as the booster, whose use TASK-25 defines
- [ ] #3 Each question traces to a strategy ID and form in the grooming-strategy taxonomy
- [ ] #4 Explicit-versus-implicit framing decided by David as policy lead and written down, and Yai has reviewed that every question is answerable by d1 in its declared type (yes/no, choice or score)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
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
<!-- SECTION:NOTES:END -->
