---
id: TASK-3
title: Design the dataset loader interface
status: Done
assignee:
  - '@yaitorr'
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-11-30T19:04:40Z'
labels:
  - data
  - boilerplate
  - track-tech
milestone: m-0
dependencies:
  - TASK-2
documentation:
  - >-
    backlog/decisions/decision-1 -
    Dataset-loaders-implement-a-Protocol-over-frozen-records-and-stream-one-split-at-a-time.md
  - >-
    backlog/decisions/decision-2 -
    Train-test-separation-is-structural-validation-is-its-own-split-tag-that-loaders-never-emit.md
  - >-
    backlog/decisions/decision-3 -
    Position-is-counted-in-non-empty-messages-the-loader-drops-blanks-and-keeps-the-source-line.md
  - >-
    backlog/decisions/decision-4 -
    Text-is-cleaned-in-the-loader-through-an-injected-cleaner-that-decodes-only-known-entities.md
  - >-
    backlog/decisions/decision-5 -
    Message-level-labels-are-a-set-of-indices-on-the-conversation-absence-means-unjudged.md
  - >-
    backlog/decisions/decision-7 -
    Real-chat-text-never-reaches-test-output-the-redaction-opt-out-is-for-people-only.md
  - >-
    backlog/decisions/decision-8 -
    An-agent-may-drive-implementation-at-the-task-assignee-direction-design-stays-with-the-authors.md
  - >-
    backlog/decisions/decision-6 -
    Mojibake-is-recorded-as-a-shortcut-not-repaired-by-the-cleaner.md
type: feature
ordinal: 3000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The main data is PAN-2012 now and PANC later (full-length ChatCoder2 chats), plus CONDA for benign game chat. One interface keeps the harness dataset-agnostic so PANC drops in without touching experiments. Per AGENTS.md the project authors design and write this; agents explain options and review.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Interface exposes per conversation: stable id, ordered messages with author and index, conversation label, message-level labels when the dataset has them, and the train/test split
- [x] #2 PAN-2012 implemented behind the interface
- [x] #3 Train/test separation enforced by the interface so an index built from train can never see test conversations
- [x] #4 Unit tests use synthetic fixtures only
- [x] #5 A short note lists what PANC and CONDA must provide to plug in without harness changes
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
1. Contract: base.py (Split incl. VALIDATION, Message, Conversation, DatasetLoader, only guard), cleaning.py (clean_text), in-memory fake loader; architectural review. 2. Tests first: synthetic PAN-format fixtures, contract tests parametrised over loaders; quality review. 3. PAN-2012 loader (iterparse, clean then drop blanks then number, (id, line) traceable to raw); local real-data check vs results/pan2012_structure.json. 4. docs/dataset-interface.md with PANC/CONDA note, scripts/inspect_pan2012.py imports loader constants, ruff and pytest, code review.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Input from TASK-2 (see docs/pan2012-structure.md, results/pan2012_structure.json). Decided: position is counted in non-empty messages; VTPAN-style conditions (>=6 non-empty messages, >=2 authors) are flags on each conversation, never deletions; full train/test splits are primary; assume PANC and VTPAN are unavailable. Open: keep single-author conversations (12,773 train / 29,561 test)? Apply one text-cleaning pipeline (unescape, whitespace) identically for Sentinel and d1. Facts: positive = conversation with a problem-1 predator author; line numbers are contiguous 1..n; time is HH:MM only, so do not use it for ordering; 27 test / 13 train conversations have no non-empty message.

2026-11-30: owner asked the agent to drive implementation (overriding AGENTS.md 'authors write core logic' for this task) while the owner sets architecture and must be able to explain it; decisions made by owner at plan review, code written by the agent at checkpoints, adversarial reviewers still run.

2026-11-30 progress: contract (base.py), cleaning.py and PAN-2012 loader implemented with tests (133 pass; 35 in synthetic contract/loader suites run in CI, real-data check is local-only and reproduces the TASK-2 aggregates). Owner decisions at plan review: Protocol + frozen dataclasses; split-keyed access with only() guard; lazy iterator; blanks dropped and renumbered with source line kept so (id, line) addresses the raw message; suspicious as frozenset[int]|None on Conversation; cleaning applied by the loader through an injected cleaner (clean, then drop blanks, then number); Split.VALIDATION exists but loaders never emit it (TASK-17 helper re-tags a carve-out from train); single-author conversations kept. Architectural review found: pytest dataclass diff leaked text despite repr=False (fixed via tests/conftest.py hook, opt-out GROOMING_SHOW_CHAT=1 for people only), blank-message rule moved into Message, kw_only records, validation tag. Quality review added tests for offset source lines, label-file noise, cross-split predators, eager failures, lazy streaming. Measured on PAN-2012: default cleaner changes ~8% of messages (mostly doubly escaped entities), drops none; html.unescape without semicolon damaged ~0.01% so the cleaner decodes only entities ending in ';'. Docs: docs/dataset-interface.md. Handoff: TASK-9 wraps every read in only(); TASK-10 decides how empty positives are counted; TASK-17 writes the validation carve-out helper; TASK-14 confirms PANC label completeness, source positions and split scheme (see docs).

2026-11-30 (later): code review fixes applied (entity guard, frozen loader, id/line validation, measured speed: train 3.5 s, test 8.6 s, <60 MB). ftfy tried via scripts/probe_mojibake.py (uv run --with ftfy; not a dependency): mojibake occurs only in NEGATIVE conversations (0 of 204,083 positive messages; ~0.4% of negative messages; 1.85%/1.94% of train/test negatives) - a source shortcut worth reporting in TASK-15; cleaner left unchanged and recorded in docs/dataset-interface.md, injectable cleaner allows an ftfy ablation later. Added hypothesis (dev group only) with strategies in tests/strategies.py and properties in tests/test_properties.py; 8 deliberate mutants of loader/cleaner/guard are all caught. Final: 151 tests locally, 147 + 4 skipped without data (CI mode).

2026-11-30: AGENTS.md 'Division of work' updated in this PR to document the agent-drives, owner-directs workflow (decisions stay with the assignee, checkpoints after each layer, authorship recorded, owner-only DoD items never ticked by an agent). The override noted above is therefore now the documented practice, not an exception.

2026-11-30: owner attested DoD 3 (rendered docs/dataset-interface.md inspected) and DoD 5 (can explain the decisions) in chat, and approved merging PR 13. AGENTS.md data handling now documents GROOMING_SHOW_CHAT (agents never set it).

2026-11-30: decisions recorded in Backlog as decision-1 to decision-8 (loader contract and streaming; split safety and Split.VALIDATION; position unit and source line; cleaner in the loader; message labels; mojibake recorded not repaired; chat redaction; agent-drives workflow), linked above; AGENTS.md now asks for decisions to be recorded this way.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Dataset loader interface (src/grooming_eval/data/): Conversation and Message records, a DatasetLoader Protocol, an only(split, ...) guard, a shared injectable cleaner, and a PAN-2012 loader. Position is counted in non-empty messages (blanks dropped, rest renumbered 1..n); the source line is kept so (conversation.id, message.line) addresses the raw XML. Train/test separation is structural (conversations(split), no method returns both; only() raises on a stray split) and Split.VALIDATION exists for a TASK-17 carve-out that loaders never emit. suspicious is a frozenset of message indices on the conversation (None = no message labels; absence means unjudged, not benign). VTPAN-style conditions are derived flags, nothing is deleted. Cleaning runs in the loader (clean, then drop blanks, then number). Verification: ruff check and format clean; 151 tests pass locally (147 plus 4 local-only skips in CI mode), including a local check that the loader reproduces the TASK-2 aggregates on real data (counts only: 66,927/155,128 conversations, 2,016/3,737 positives, kept messages, 13/27 empty conversations, all 6,478 problem-2 lines map to kept messages) and property-based tests (hypothesis, dev group); 8 deliberately planted bugs in loader/cleaner/guard are all caught. Three adversarial reviews (architectural, test quality, code) found: pytest's diff leaked text despite repr=False (fixed by a redaction hook, opt-out GROOMING_SHOW_CHAT=1 for people only), the validation carve-out would have bypassed the train guard (fixed with Split.VALIDATION), html.unescape damaged about 0.01% of messages (cleaner decodes only known ;-terminated entities), and weak tests. Findings recorded: PAN-2012 text is double escaped (about 8% of messages change under cleaning, none dropped) and mojibake occurs only in negative conversations (0 of 204,083 positive messages; about 0.4% of negative ones), a source shortcut handed to TASK-15 with a cleaner-ablation suggestion; ftfy not adopted. Risks and follow-ups: PANC/CONDA facts to confirm are listed in docs/dataset-interface.md (label completeness, source positions, split scheme, authors, id sensitivity); TASK-9 should read only through only(); TASK-10 decides how empty positives are counted; TASK-17 writes the validation helper. Not checked for the owner: DoD 3 (docs/dataset-interface.md rendered view not inspected; structure validated programmatically) and DoD 5 (owner explains the decisions unaided). Note for the reviewer: AC 4 is met by the unit tests; one additional local-only test reads real data and asserts counts only. Implementation was written by the agent at the owner's direction (2026-11-30), overriding AGENTS.md 'authors write core logic' for this task.
<!-- SECTION:FINAL_SUMMARY:END -->
