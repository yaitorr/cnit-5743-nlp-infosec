---
id: decision-72
title: >-
  Train/test separation is structural; the validation carve-out takes 20% of
  train's author groups, stratified by label, and every detector's threshold
  comes from it
date: '2026-12-08T14:48:51Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-58 had TASK-11 build a carve-out of train chosen by a stable hash of the conversation id, and left its share and stratification to TASK-11. PAN-2012 cuts chats into segments, and train's 142 predators average about 14 positive segments each, so a carve-out by conversation id puts segments of one person on both sides. Validation chats would then resemble the index more than test does (only 2 of 254 test predators are in train), biasing the threshold. Raised by TASK-11's alignment review; chosen by Yai, 2026-12-08. This restates decision-58 with that change.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The only access is conversations(Split.TRAIN) or conversations(Split.TEST); only(split, stream) raises on any other split. Split.VALIDATION exists; loaders refuse it. A helper in grooming_eval.data.validation joins train conversations that share any author into groups (union-find), ranks the groups by SHA-256 of a group key, and re-tags 20% of them as Split.VALIDATION, stratified by label at group level (a group is positive if it holds a positive conversation). The share is a module constant. Sentinel's index is built from the rest. Every detector's operating threshold (Sentinel, d1, the cascade) is chosen on validation negatives, never on test. TASK-13, TASK-17 and TASK-18 reuse the helper. Detectors never receive the split.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Validation shares no author with the index, as test shares almost none, so the threshold is set on chats as foreign to the index as test chats are. About 20% of positives and negatives go to validation; exact counts depend on group sizes, which are checked from counts before the first run (a giant group goes back to Yai). Index building must split the carve-out off before only(Split.TRAIN, ...). TASK-11 AC #8's "stable hash of the conversation id" becomes "of its author group". The guard still cannot detect near-duplicate chats across splits; TASK-11 checks those separately.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
By conversation id, reporting the shared-author count as a limitation: simpler, but the threshold is set on chats that share authors with the index. 10% stratified: more index positives, a noisier threshold. Negatives only: the index keeps every positive, but validation has none for TASK-17's calibration.
<!-- SECTION:ALTERNATIVES:END -->

