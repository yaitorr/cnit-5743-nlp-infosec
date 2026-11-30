---
id: decision-5
title: >-
  Message-level labels are a set of indices on the conversation; absence means
  unjudged
date: '2026-11-30T19:03:46Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
PAN-2012 problem-2 lists only lines that participants submitted and one expert judged; 2,903 of 3,737 test positives have none. The train split has no message labels.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Conversation.suspicious is a frozenset of message indices, or None when the dataset has no message labels. A flagged line that lands on a dropped blank message raises, and the loader raises after a full pass if problem-2 names conversation ids that are not in the corpus.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Whether a dataset has labels and which messages are flagged are separate facts. The set cannot say whether the labels are complete: PANC, with ChatCoder2 labels, will need a labels_complete flag (noted for TASK-14).
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
A per-message boolean that is only ever True or None. Treating unlisted lines as benign.
<!-- SECTION:ALTERNATIVES:END -->

