---
updated_date: '2026-12-06T21:52:23Z'
title: >-
  Statistics over conversations may be committed at any granularity;
  per-conversation rows, chat text and the data itself stay out
id: decision-40
date: '2026-12-06T21:50:36Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
AGENTS.md said "Commit aggregate results only" without saying how fine an aggregate may be. While scoping the results notebook (decision-39), a review read that rule as forbidding curves drawn at the observed scores, because such a curve lists every conversation's score, without ids. Yai, the repo owner, decided (2026-12-06) that aggregate numbers are fine to publish and that AGENTS.md should say so. PAN-2012 is open access on Zenodo but states no license, so the project assumes no right to redistribute it, and its chats may contain real minors' conversations (data/README.md).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Statistics over conversations may be committed at any granularity: counts, rates, curves and score distributions, including ROC or precision-recall curves drawn at the observed scores, as long as they are not in dataset order and carry no other per-conversation attribute.

A row per conversation, message or author is per-conversation output, with or without an id (a score per conversation in dataset order, a prefix-by-prefix score trajectory, a row with a conversation's length or timestamps), and stays in results/private/.

No committed file, aggregate or not, contains text, tokens or author names from the chats. The datasets, and anything that can reconstruct them (embeddings, indexes), stay out of the repo. The rules on printing raw chat text are unchanged.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Figures in the report can use standard curves drawn at the observed scores. The minimum count in decision-39 is a statistical display rule, not a privacy rule. An agent deciding whether a file may be committed asks two questions: does any row describe one conversation, message or author, and does any cell contain chat text, tokens or names?
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep the stricter reading, with no curves at observed scores: protects little, since an unordered list of scores carries no ids, text or other attributes, and it rules out standard ROC and precision-recall figures.

Allow per-conversation rows without ids: a row in dataset order, or with a length or timestamp, can be joined back to the corpus, which would let the public repo work as an index into an unlicensed corpus that may contain minors' conversations.
<!-- SECTION:ALTERNATIVES:END -->

