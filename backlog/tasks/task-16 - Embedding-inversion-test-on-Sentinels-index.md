---
id: TASK-16
title: Embedding-inversion test on Sentinel's index
status: To Do
assignee: []
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-11-30T20:12:26Z'
labels:
  - privacy
  - experiment
  - track-both
milestone: m-2
dependencies:
  - TASK-11
  - TASK-4
references:
  - https://doi.org/10.18653/v1/2023.emnlp-main.765
type: spike
ordinal: 16000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Privacy focus area: can embeddings stored by Sentinel be turned back into readable text (Morris et al., 2023)? This is where the privacy cost of index matching becomes concrete, compared with d1 which keeps nothing but needs long windows of conversation as input.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 What the index retains (corpus, embeddings or both) is verified from the code at the pinned Sentinel commit
- [ ] #2 Inversion attempted first on synthetic or benign texts; any real PAN-2012 embeddings stay in local artifacts/
- [ ] #3 Recovery metrics reported in aggregate only
- [ ] #4 A short comparison states what each design retains and what it needs as input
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
<!-- SECTION:NOTES:END -->
