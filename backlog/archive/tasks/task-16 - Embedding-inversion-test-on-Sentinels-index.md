---
id: TASK-16
title: Embedding-inversion test on Sentinel's index
status: To Do
assignee: []
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-16T10:12:27Z'
labels:
  - privacy
  - experiment
  - track-both
  - pickup-ready
milestone: m-2
dependencies:
  - TASK-4
  - TASK-11
  - TASK-29
references:
  - https://doi.org/10.18653/v1/2023.emnlp-main.765
documentation:
  - >-
    backlog/decisions/decision-59 -
    Open-tasks-carry-a-priority-for-the-final-week-and-a-task-never-ranks-above-a-task-it-depends-on.md
  - docs/index-retention.md
  - >-
    backlog/decisions/decision-179 -
    TASK-16-TASK-17-TASK-18-and-TASK-43-close-unrun-at-the-end-of-the-tech-track-the-cascade-is-estimated-from-the-paired-counts-instead-amending-decision-106-item-4.md
priority: medium
type: spike
ordinal: 16000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Privacy focus area, stretch part: can embeddings stored by Sentinel be turned back into readable text (Morris et al., 2023)? A saved index already keeps its raw text (TASK-29), so inversion matters for an index stored as embeddings only, or a leak of the embeddings file alone.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Inversion attempted first on synthetic or benign texts; any real PAN-2012 embeddings stay in local artifacts/
- [ ] #2 Recovery metrics reported in aggregate only
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
From TASK-4 (Sentinel commit 66c69854; see decisions 9 and 10): SentinelLocalIndex.from_texts keeps every input text as positive_corpus / negative_corpus, and save() writes them as plaintext corpus.json next to embeddings.safetensors. Confirmed on 2026-11-30 with a synthetic index. An index built with from_texts and saved already contains the raw text, so inverting its embeddings adds nothing. The inversion test is meaningful for (a) an embeddings-only index built through the constructor with no corpus, or (b) a leak of embeddings.safetensors alone. Test both. Also, a corpus.json under artifacts/ is raw chat text and must be handled as such in TASK-5 and TASK-11.

Inversion model for the chosen encoder (all-MiniLM-L6-v2): vec2text/sbert-L6-128-noise-0.00001 at c7213a3e (T5-base, max length 128, embedder noise 1e-5). Its model card is blank and its provenance and licence are unstated, so validate it on synthetic text first. If it proves unusable, gtr-t5-base with the ielabgroup/vec2text_gtr-base-st_* models is the fallback; a result from that fallback would not show that Sentinel's own index can be inverted. Also unchecked: whether the vec2text library (0.0.13, no version caps) works alongside environment A's sentence-transformers<4 / transformers<5 / numpy<2; a separate environment may be needed.

2026-12-07 (agreed with Yai): split for the final week. What the index keeps and the comparison with d1 (former acceptance criteria #1 and #4) moved to TASK-29, which is High and needs no TASK-11 run; this task keeps the inversion experiment at Medium. It keeps its ID because decision-9 names TASK-16 as the task that validates the MiniLM inversion model. TASK-29 states which cases inversion still matters for.

2026-12-11, from TASK-29 (Claude Code at Yai's direction; docs/index-retention.md): inversion is the question only when embeddings travel without text. (1) An embeddings-only index: built through the constructor with no corpus, or saved with corpus.json emptied or removed; its explanations then name row numbers, not text. (2) embeddings.safetensors alone, leaked or copied, including the local temporary copy an S3 save or load makes. In both the attacker has 384-number all-MiniLM-L6-v2 vectors and nothing else. tests/test_sentinel_smoke.py builds the embeddings-only case on synthetic text, which can be the starting point for AC #1.

2026-12-16 (Claude Code, at Yai's direction): closed unrun at the end of the tech track and archived, decision-179. Its reasoning for this task is item 3 there.
<!-- SECTION:NOTES:END -->
