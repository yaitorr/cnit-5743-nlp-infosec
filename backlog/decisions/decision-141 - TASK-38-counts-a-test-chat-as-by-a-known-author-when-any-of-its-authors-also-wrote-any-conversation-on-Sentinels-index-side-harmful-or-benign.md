---
id: decision-141
title: >-
  TASK-38 counts a test chat as by a known author when any of its authors also
  wrote any conversation on Sentinel's index side, harmful or benign
date: '2026-12-12T14:50:06Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Validation shares no author with the index side (decision-72), but test does. To see whether that explains the validation-to-test gap, test chats are split by whether their authors already appear in the index. Index-side conversations include predators' and their partners' chats as well as harmless ones.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
shares_index_author is yes when any author of the chat appears as an author of any conversation on the index side (the conversations the index was built from), on either side. It is computed for test chats only; validation has none by design. Only the count of index authors is committed (n_index_authors), never an author.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Known is defined by how PAN-2012 was split, not by how long anyone used a platform; the page says so. A chat with one known and one new author counts as known. The grouping is a diagnostic of how thresholds carry from validation to test; who is wrongly flagged, by group, stays TASK-15's question (decision-81).
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Harmful side only: would miss the benign history that the evasion question is about. Requiring every author to be known: rarer, and a chat with a returning partner is still partly familiar to the index. Counting how many chats an author has on the index side: per-author output, not committable as is.
<!-- SECTION:ALTERNATIVES:END -->

