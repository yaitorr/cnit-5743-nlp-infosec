---
updated_date: '2026-12-08T15:18:51Z'
id: decision-71
title: >-
  Sentinel's PAN-2012 index holds train predators' messages on the harmful side
  and sampled messages of negative train chats on the benign side
date: '2026-12-08T14:48:42Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-11 builds Sentinel's index from train minus the validation carve-out. A positive PAN-2012 conversation pairs a predator with an adult decoy posing as a child, so it also holds the decoy's small talk. The loader labels a conversation from the predator list but does not expose that list. Chosen by Yai, 2026-12-08, from options the agent put to them.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The harmful side of the index is every message written by a train predator, in index-side conversations only. The benign side is messages from negative index-side conversations, downsampled by SentinelLocalIndex.from_texts(neg_to_pos_ratio=..., seed=...); the ratio and seed are fixed from aggregate counts before any score is seen. Each side holds each distinct text once (decided at TASK-11 checkpoint 1, 2026-12-08): repeats would fill every top-k neighbour slot with one line, and the ratio would count copies. A text on both sides stays on both, so generic lines score near 0, neutral. Pan2012 gains predators(split), which refuses every split but TRAIN. Author ids are never written to a file, a log or test output.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The index matches Sentinel's intended use: known harmful content against ordinary content. Decoys' messages are left out of both sides. The detector still receives only messages (decision-33); the predator list is used only to build the index. predators() is PAN-specific and is not on the DatasetLoader protocol, so CONDA (TASK-15) needs nothing new. The saved index keeps the raw text (TASK-29).
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Every message in a positive train chat: no loader change, but the decoys' child-persona small talk would sit on the harmful side, inviting early flags for the wrong reason and more false positives. One text per conversation: does not fit per-message scoring.
<!-- SECTION:ALTERNATIVES:END -->

