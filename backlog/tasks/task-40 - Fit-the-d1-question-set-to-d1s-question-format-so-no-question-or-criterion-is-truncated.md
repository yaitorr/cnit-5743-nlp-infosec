---
id: TASK-40
title: >-
  Fit the d1 question set to d1's question format so no question or criterion is
  truncated
status: Done
assignee:
  - '@yaitorr'
created_date: '2026-12-09T19:41:28Z'
updated_date: '2026-12-09T20:13:14Z'
labels:
  - d1
  - track-both
dependencies: []
documentation:
  - >-
    backlog/decisions/decision-107 -
    Each-d1-questions-yes-and-no-criteria-go-in-d1s-criteria-field-so-d1-reads-every-question-whole-and-question-set-version-4-replaces-version-3-as-the-frozen-set.md
priority: high
ordinal: 36000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
d1's pinned `prompt.encode` keeps 95 tokens of a yes/no question's `instructions` (`budget = max(96, min(24*options+32, max_len//2))`, then `question[: max(16, budget)]`) and 45 tokens of each option text (`per = (96 - 6) // 2`). decision-62 put each question's yes/no criteria inside `instructions`, so in question-set version 3 d1 never sees the end of q01 (115 -> 95 tokens), q07 (122 -> 95) or q08 (135 -> 95): q08 loses its whole "Answer no if" clause, including the game-coordination exclusion TASK-15 measures. Version 2 already cut q08. Found on 2026-12-09 while costing version 3 for TASK-36. TASK-13 cannot start scoring PAN-2012 on a set d1 only partly reads, and the run must stop by 2026-12-14, so this is on the critical path. Yai chose d1's documented noul `criteria` field ({"true": ..., "false": ...}) over shortening the instructions to 95 tokens.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Version 4 of the question set: for every question, d1's own encode keeps the instructions and every criterion whole, checked by a test that uses the pinned tokenizer and prompt.py and skips when the snapshot is absent
- [x] #2 Each question line is version 3's; each yes side keeps version 3's meaning, shortened where needed; each no side states the whole no case with version 3's exclusions as examples (Yai's choice, decision-107). Every material change is listed in the pull request for David (TASK-12 and TASK-25 owner) to review; the run does not wait for his review, and he may reopen this task
- [x] #3 A decision records how criteria reach d1 and supersedes or amends decision-62; version 4's hash is pinned (decision-64)
- [x] #4 Per-question token counts and the per-prefix question-token total for version 4 are recorded in the task notes for TASK-36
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
Agreed with Yai on 2026-12-09 (option A, d1's noul criteria field). Layers, with a checkpoint after each:
1. Contract: the d1 spec becomes exactly {"type": "noul", "instructions": <the question only>, "criteria": {"true": <str>, "false": <str>}}, required for all 15 questions. The loader rejects missing, empty or malformed criteria (d1 silently replaces an empty criterion with its default). QuestionSet.d1_specs() returns plain nested dicts (d1's prompt.Question requires isinstance(criteria, dict)). D1Detector unchanged.
2. Tests: a fit test with d1's own tokenizer and prompt.encode (environment B; skips without the snapshot, so it does not run in A): exact slices, the instructions right after <q> up to the first <opt> and each option text between its marker and <opt_end>, at config max_length with a non-empty synthetic state, from d1_specs() through prompt.as_question; a negative control on a synthetic over-long question and criterion. Loader rejection cases.
3. Wording, David's to accept in the PR: the question line is version 3's question; true is version 3's yes-criteria, trimmed for q01, q07, q08 and q15 to fit 45 tokens; false is a complete no (the opposite of yes, with version 3's exclusions as examples), chosen by Yai. Version 4, new hash (decision-64).
4. docs/alert-rule.md carried over to version 4 unchanged (ids, tags, weights), approved by David in the PR (Yai's choice). A decision superseding decision-62 (restating its taxonomy-list half and correcting its 1,024-position context) and amending decision-82's freeze, with David as a party; created once Yai confirms.
5. Token counts per question and the per-prefix question-side total for TASK-36, noting that each pass also re-reads the whole state.
Not tested, said openly: whether option-side criteria change d1's answers relative to version 3; whether d1's noul temperature was fitted with criteria (TASK-17 recalibrates).
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-09 - Written by an agent (Claude Code) at Yai's direction, in layers with a checkpoint after each. Plan checked by an alignment reviewer before it went to Yai; its blocker (the alert rule is bound to version 3) and should-fix items are in the plan. Definition of Done #5 (the owner can explain the decisions) stays Yai's and David's to attest.

2026-12-09 - Token counts for TASK-36, measured with d1's own tokenizer and prompt.encode (environment B, question text only, no chat). Columns: question line incl. its delimiter / false option / true option (cap 45 each) / question-side total (encode output minus bos and state delimiter).
q01 26/40/42/115; q02 21/36/39/103; q03 36/31/32/106; q04 24/24/28/83; q05 31/36/33/107; q06 30/40/29/106; q07 35/41/45/128; q08 34/45/42/128; q09 22/41/34/104; q10 24/31/25/87; q11 27/39/26/99; q12 29/45/19/100; q13 35/33/33/108; q14 21/44/20/92; q15 28/22/43/100.
Per prefix, all 15 questions: version 4 = 1,566 question-side tokens; version 3 as d1 read it (after its cuts) = 1,643, of which 1,283 instruction tokens (1,370 uncut). Version 3's instruction-only figure does not compare with version 4's 423, because version 4's criteria sit in the options. Each of the 15 passes also re-reads the whole state, which dominates at up to 50 messages, so version 4 costs about the same as version 3. On TASK-36's rate: 216,430 prefixes x 0.325 ms is about 0.02 h per token per prefix, not 0.06 h; TASK-36 should check which it meant.

2026-12-09 - After the architectural and second alignment reviews: q07 restores "e.g." (dropping "or relationships" to fit), q08's probe now needs a following ask for a call or camera, q10's no side no longer contradicts its example; the loader also rejects d1's delimiter syntax <| in any text. q10's false option is now 32 tokens, so the per-prefix question-side total is 1,567 (not 1,566). The plan expected about 1,400; the complete no sides added tokens. AC #2 reworded at Yai's direction (close without waiting for David; he reviews in the PR and may reopen). Not done here: a content hash a run can record next to the d1 snapshot revision (architectural review) belongs to TASK-13's run record.

2026-12-09 - PR opened: https://github.com/yaitorr/cnit-5743-nlp-infosec/pull/46; its description lists every changed criterion for David.

2026-12-09 - DoD #3 and #5 ticked by the agent on Yai's explicit instruction, as Yai's attestation (Yai inspected the rendered wording comparison and PR description, and confirms the owner can explain the decisions). David's review of the wording happens in PR 46 after the fact; he may reopen this task.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Question-set version 4 moves each d1 question's yes and no criteria from the instructions into d1's documented noul criteria field, so d1 reads all 15 questions whole (decision-107, superseding decision-62; version 4 replaces version 3 as the frozen set). In version 3, d1's encode cut q01, q07 and q08 to 95 instruction tokens; q08 lost its whole no clause.

Changed: the loader requires {"type": "noul", "instructions": <question>, "criteria": {"true", "false"}} with non-empty text and no d1 delimiter syntax, freezes the criteria, and d1_specs() returns plain dicts. Wording (Yai's choices, for David to review in the PR): question lines unchanged; yes sides of q01, q07, q08, q15 shortened; no sides state the whole no case with version 3's exclusions as examples (q01's unchanged). docs/alert-rule.md carries the rule over to version 4 unchanged. Version-3 mentions in docs/threat-model.md and docs/extremism-and-dataset-gap.md updated. Notes added to TASK-13 and TASK-15.

Verified: tests/test_d1_question_fit.py compares exact slices of d1's own encode output (pinned tokenizer and prompt.py, short and over-long synthetic states) with each part tokenised whole, with negative controls and the 95/43 limits pinned; it skips without the snapshot (CI, environment A). uv run --no-project scripts/test_envs.py: A ok, B ok. Reviewers: alignment (plan and pre-PR), quality (tests), architectural (contract); findings fixed or answered in the notes.

Reproduce: HF_HUB_OFFLINE=1 GROOMING_REQUIRE_D1=1 uv run --project envs/spike-b --locked pytest tests/test_d1_question_fit.py tests/test_d1_questions.py.

Risks: untested whether criteria in the options change d1's answers or whether its noul temperature suits them (TASK-17 recalibrates); the no options changed what P(yes) is weighed against; q15 loses "pulls away"; several criteria sit at the 43-token limit. Open: AC #2 (the PR lists the changes for David) and DoD #3 and #5 are Yai's to attest. Written by an agent (Claude Code) at Yai's direction.
<!-- SECTION:FINAL_SUMMARY:END -->
