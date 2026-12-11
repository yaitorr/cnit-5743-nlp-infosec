---
id: TASK-29
title: Verify what Sentinel's index keeps and compare it with d1's inputs
status: Done
assignee:
  - '@yaitorr'
created_date: '2026-12-07T11:06:28Z'
updated_date: '2026-12-11T10:57:00Z'
labels:
  - privacy
  - track-both
milestone: m-2
dependencies: []
documentation:
  - >-
    backlog/decisions/decision-59 -
    Open-tasks-carry-a-priority-for-the-final-week-and-a-task-never-ranks-above-a-task-it-depends-on.md
  - >-
    backlog/decisions/decision-131 -
    Sentinels-default-scoring-explanations-are-a-privacy-finding-a-reviewer-sees-only-the-assigned-case-so-a-platform-turns-explanations-off-or-limits-them-to-the-case.md
  - >-
    backlog/decisions/decision-132 -
    TASK-29-states-what-input-each-detector-needs-from-the-decisions-already-taken-with-no-separate-task-to-measure-the-input-buffer.md
  - docs/index-retention.md
  - >-
    backlog/decisions/decision-133 -
    Sentinel-as-we-run-it-reads-each-messages-text-once-and-keeps-one-score-per-message-while-d1-re-reads-the-conversations-text-on-every-call-TASK-29-states-this-from-the-code-with-no-task-to-measure-it.md
priority: high
type: task
ordinal: 28000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Privacy focus area: the project needs a privacy result in the report, and the inversion experiment (TASK-16) is the riskiest piece of the final week (an unvetted inversion model, a possible separate environment). What a saved Sentinel index keeps can be settled from the pinned code alone, without TASK-11's run, and is the stronger finding: if the index stores raw text, no attack is needed to read it. This task settles that and states what each design keeps and needs as input; TASK-16 then tests only the cases where inversion matters (an embeddings-only index, or a leaked embeddings file). Split out of TASK-16 so the privacy component does not wait on the inversion test.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 What the index keeps (corpus, embeddings or both), and where save() writes each, is verified from the code at the pinned Sentinel commit and recorded with file and line references
- [x] #2 A short comparison states what Sentinel and d1 each keep and what each needs as input, citing the code or model card for every claim
- [x] #3 The cases where embedding inversion still matters (embeddings-only index, leaked embeddings file) are stated for TASK-16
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
1. AC1: verify from Sentinel 66c69854 what save() writes (config json, embeddings.safetensors, corpus.json; corpus.json always written, nulls without a corpus), that from_texts always keeps the corpus and the constructor can omit it, that subsample and the negative ratio keep it aligned, and that S3 save/load stage embeddings in a local temp file. Cite permalinks at the pin. State that the index holds deduplicated example messages, not conversations (decisions 71, 103), and that the library never adds scored users' messages.
2. AC1: extend tests/test_sentinel_smoke.py (test_saved_index_keeps_the_plaintext_corpus) with the corpus-less constructor case; passes in environments A and B.
3. AC1: list the TASK-11 index directory with ls -l only (names and sizes, never contents), including run.json.
4. AC2: Sentinel at scoring time: default explain=True / include_neighbors=True returns neighbour index texts and DEBUG logs them; our runs use explain=False and INFO (decision-131).
5. AC2: d1 keeps nothing itself, citing docs/d1-environment.md's audit of its five code files and the model card; state what is outside that audit (transformers, HF cache) and that our run keeps per-prefix answers in results/private/.
6. AC2: both detectors as run need the conversation so far, capped at 50 messages in the comparison (decisions 34, 36; TASK-35; TASK-13; decision-132).
7. AC3: inversion still matters for an embeddings-only index and a leaked embeddings.safetensors (S3 temp copies included); written into TASK-16's notes.
8. Write docs/index-retention.md (keeps / needs-as-input table, one citation per cell; cites decisions 90, 95, 131); run link_backlog_refs.py.
9. Proposed brief edits in this task's notes (decision-55) for a team member to approve in the PR.
10. Quality, code and alignment-drift reviews; ruff, scripts/test_envs.py, lychee; PR.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Carried from TASK-16's notes (from TASK-4, Sentinel commit 66c69854; decisions 9 and 10): SentinelLocalIndex.from_texts keeps every input text as positive_corpus / negative_corpus, and save() writes them as plaintext corpus.json next to embeddings.safetensors. Confirmed on 2026-11-30 with a synthetic index. A corpus.json under artifacts/ is raw chat text and must be handled as such.

2026-12-11 (Claude Code drives this task at Yai's direction; Yai owns the design and DoD #5). Plan checked by an alignment reviewer before it was proposed. Agreed with Yai on 2026-12-11:
- Include an ls -l of the TASK-11 index directory (names and sizes only); there is no reason to skip it, since the output is file names that are Sentinel constants plus sizes.
- No separate task to measure the input buffer; criterion #2 states it (decision-132).
- Sentinel's default explanations are a privacy finding: the data a reviewer sees should be scoped to the assigned case. The recommendation to a platform is to turn explanations off or limit them to the case (decision-131).
- The finding goes in docs/index-retention.md for TASK-24 to build on; TASK-24 is David's, so it reaches him through this task's pull request, not through edits to his notes.
- Decisions are recorded in Backlog once the task is claimed, so they travel with the branch.

2026-12-11, layer 1 (storage facts and test):
- Verified at Sentinel 66c69854: save() writes sentinel_local_index_config.json, embeddings.safetensors and corpus.json (io/index_io.py l.38-42, 118-216); corpus.json is written even without a corpus, with nulls (l.196-215); the constructor can omit the corpus (sentinel_local_index.py l.259-316); from_texts keeps every text when neg_to_pos_ratio is None (l.418-419, 473-474); a caller's model_card goes into the config as-is (io/saved_index_config.py l.44-50).
- tests/test_sentinel_smoke.py: the saved-index test now checks the exact corpus and that no other file holds the texts; a new test covers the corpus-less constructor (nulls, and an earlier corpus is cleared). Passes in environments A and B. Quality reviewer findings applied (start state asserted, positive control over every text, ASCII-only scope stated, docstrings narrowed).
- The TASK-11 index on disk (ls -l only, no contents): corpus.json 31,128,755 bytes, embeddings.safetensors 815,183,040 bytes (about 530,700 rows of 384 float32, matching decision-103's count), run.json 555 bytes, config 140 bytes. So the index we built keeps its text in plaintext.

2026-12-11, layer 2: docs/index-retention.md written (what each detector keeps and needs as input, with a code reference per claim; the scoring-time finding of decision-131; the inversion cases for TASK-16, also in TASK-16's notes).

Proposed brief edits (decision-55; for a team member to approve in this task's pull request before the brief is changed):
1. Section "The two detectors", Sentinel, Privacy angle. Now: "The index stores real conversations: a saved index keeps their raw text right next to the embeddings." Contradicted by: the index holds deduplicated example messages, not conversations, and scoring by default returns the nearest stored messages' text (docs/index-retention.md). New: "The index stores example messages from real chats: a saved index keeps their raw text next to the embeddings, and by default each score returns the nearest stored messages' text too."
2. Section "The two detectors", d1, Privacy angle. Now: "Keeps nothing itself, but needs long windows of conversation as input." Contradicted by: as this project runs them, Sentinel needs the same window, so the window is not a difference between them. New: "Keeps nothing itself; like Sentinel as we run it, it needs the conversation so far as input."
3. Section "Where we stand", Next: once this task merges, move "what a saved Sentinel index keeps compared with what d1 needs" to Done.

2026-12-11, after the code review and the second alignment review:
- Correction (Claude Code's error, found by the second alignment review): decision-132 said both detectors need the same input. As we run it, Sentinel reads each message's text once and keeps one score per message; d1 re-reads the conversation's text on every call. Yai agreed to supersede it: decision-133 supersedes decision-132, and docs/index-retention.md now states the difference.
- Code review fixes applied: line ranges corrected; the 530,000 count is stated as derived from the embeddings file size; the benign side is the index-side negative train chats (decision-80); the S3 temporary file is a transient copy; d1 writes no file and reads only its tokenizer; the test's limits are stated; the recommendation spells out include_neighbors=False and keeping Sentinel's logger above DEBUG.

Proposed brief edits, revised (these replace the earlier list; decision-55):
1. Section "The two detectors", Sentinel, Privacy angle. Now: "The index stores real conversations: a saved index keeps their raw text right next to the embeddings." Contradicted by: the index holds example messages, not conversations, and scoring by default returns the nearest stored messages' text (docs/index-retention.md). New: "The index stores example messages from real chats: a saved index keeps their raw text next to the embeddings, and by default each score returns the nearest stored messages' text too."
2. Section "The two detectors", d1, Privacy angle. Now: "Keeps nothing itself, but needs long windows of conversation as input." Not contradicted, but incomplete: it reads as if Sentinel needed none, while the difference is in kind (decision-133). New: "Keeps nothing itself, but needs the conversation's text so far on every call; Sentinel needs each message only once."
Status update, not a decision-55 edit: in "Where we stand", once this task merges, move "what a saved Sentinel index keeps compared with what d1 needs" to Done.

Yai approved updating the brief in chat on 2026-12-11. Under decision-55 the approval is given in the pull request that carries this item, so the brief is published after that approval there, not before.

Vec2Text as an open question: the brief already says "if we don't run it, the report names it as an open question", so the brief needs no change for it. What is missing is a task that guarantees it: TASK-24's criteria cite TASK-16's results "if they are available" but do not require naming it as open otherwise. Proposed for David (TASK-24 and the report are his to change): add to TASK-24 "If TASK-16 has no result, the argument names embedding inversion as an open question."

2026-12-11: brief edits 1 and 2 approved by Yai in the pull request (comment https://github.com/yaitorr/cnit-5743-nlp-infosec/pull/53#issuecomment-7618184172, posted by Claude Code at Yai's request) and published, with an update line dated December 11. The "Where we stand" status update waits until this pull request merges.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
What changed: docs/index-retention.md states, from the pinned code (Sentinel 66c69854, d1 02b55d70), what each detector keeps and needs as input, with a line reference for every claim about code. tests/test_sentinel_smoke.py pins the storage facts: a saved index's corpus.json holds exactly its input texts and no other saved file holds them; an index built without a corpus saves nulls, clearing any earlier text.

Findings: a saved Sentinel index keeps its text in plaintext beside the embeddings, so reading it needs no attack (our TASK-11 index has a 31 MB corpus.json). By default scoring also returns up to five stored messages' text per scored message and logs them at DEBUG, which shows reviewers messages unrelated to the case; our runs avoid it (decision-131). d1 keeps nothing itself but needs the conversation's text on every call, while Sentinel as we run it reads each message once and keeps a score (decision-133, superseding decision-132). Inversion matters only for an embeddings-only index or the embeddings file alone (in TASK-16's notes).

Verification: ruff and pytest pass (1118 passed); the smoke tests pass in environments A and B; lychee finds no broken links; CI passes on the pull request; the page was inspected as rendered on GitHub. Reviewed by alignment (plan and drift), quality (test) and code (doc) reviewers; findings applied.

Open: the two proposed brief edits in the notes wait for approval in this task's pull request (decision-55) before the brief is published. The proposed TASK-24 criterion on naming inversion as an open question is for David. DoD #5 is Yai's to attest; Claude Code wrote the code and doc at Yai's direction.
<!-- SECTION:FINAL_SUMMARY:END -->
