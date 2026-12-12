---
id: decision-135
title: >-
  TASK-38 counts a conversation as overlapping Sentinel's index when one of its
  messages is verbatim on the harmful side and not on the benign side; benign or
  both-sides matches are a separate context group
date: '2026-12-12T00:20:15Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-38 asks whether Sentinel's catches come from lines its index already holds. decision-103 keeps every distinct benign text in the index, so stock lines (greetings, short replies) put almost every conversation on the benign side, and "any message anywhere in the index" would leave no conversation without overlap. A text may sit on both sides (sentinel_run.index_texts); its harmful and benign matches largely cancel in the log ratio.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
A message overlaps when its exact cleaned text is among the index's harmful-side texts and not among its benign-side texts. A conversation is HARMFUL if any message overlaps, else BENIGN if any message is on the benign side (alone or on both sides), else NONE. Overlap is judged over the whole conversation, by exact match only.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
AC #2's "no message verbatim in the index" is read as no harmful-only overlap. Exact match misses near-verbatim lines that the embeddings treat alike, so the result understates how much Sentinel recalls rather than recognises; near-verbatim overlap needs nearest-neighbour similarities and a rescore, which is a separate task. A line after the first flag cannot have caused it; whole-conversation overlap is reported with that limit stated. The count differs from the sweep's 42,880 shared texts, which also include decoy lines that go to neither side.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Any side (literal AC wording): nearly every conversation overlaps, so the no-overlap group is too small to read. Harmful side counted only up to the first flag, or only where the matched line's log ratio clears the clip floor: closer to cause, but more to explain and not needed to answer the AC.
<!-- SECTION:ALTERNATIVES:END -->

