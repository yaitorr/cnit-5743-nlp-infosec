---
updated_date: '2026-12-07T10:32:31Z'
id: decision-47
title: Assume PANC will not be obtained; PAN-2012 is the evaluation dataset
date: '2026-12-07T09:58:19Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The brief names PANC (ChatCoder2 full-length grooming chats plus PAN-2012 negatives) as the main dataset. ChatCoder2 is available only from its authors on request, and it has not been obtained. Yai, 2026-12-06, while planning TASK-10.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Plan and build on PAN-2012 only. Keep the dataset-agnostic loader contract and the PANC prep work, but build nothing PANC-specific. Vogt's CC2-derived p stays the default only for comparability.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Latency is within PAN-2012 segments (cut at 25-minute gaps, nominally capped at 150 messages: 55 train and 13 test conversations exceed the cap), not full chats, so speed is not comparable with Vogt's PANC results; the detection-rate curve carries the earliness story. Departs from the brief, which predates this. Whether TASK-14 (obtain ChatCoder2, build PANC) is archived is a separate call.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep waiting for ChatCoder2: blocks the earliness story on an outside reply. Build PANC-specific paths now: unused code if the data never arrives.
<!-- SECTION:ALTERNATIVES:END -->

