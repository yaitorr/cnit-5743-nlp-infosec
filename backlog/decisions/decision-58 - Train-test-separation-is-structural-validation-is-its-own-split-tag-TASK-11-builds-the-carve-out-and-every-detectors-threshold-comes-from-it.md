---
superseded_by: decision-72
updated_date: '2026-12-08T14:49:06Z'
id: decision-58
title: >-
  Train/test separation is structural; validation is its own split tag, TASK-11
  builds the carve-out, and every detector's threshold comes from it
date: '2026-12-07T10:56:43Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-2 gave the validation carve-out helper to TASK-17. TASK-10's alignment review (2026-12-07) found TASK-11 needs it first: Sentinel's index is built from train, so train conversations match their own index entries and score too high, and its operating threshold must come from negatives outside the index. TASK-11 runs before TASK-17. Yai chose to move the helper, and to have d1 use the same validation negatives (TASK-13 #3 asks for the same protocol as Sentinel), 2026-12-07. This restates decision-2 with those changes.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The only access is conversations(Split.TRAIN) or conversations(Split.TEST); no method returns both. only(split, stream) raises as soon as a conversation of another split appears. Split.VALIDATION exists; loaders refuse it, and a helper built in TASK-11 re-tags a carve-out of train chosen by a stable hash of the conversation id. Sentinel's index is built from train minus that carve-out. Every detector's operating threshold (Sentinel, d1, the cascade) is chosen on the carve-out's negatives, never on test. TASK-13, TASK-17 and TASK-18 reuse the helper. Detectors never receive the split.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Index building must split the carve-out off before only(Split.TRAIN, ...), which would raise on re-tagged conversations. Sentinel and d1 are compared at thresholds chosen on the same negatives, and the comparison holds even if d1's question set or alert rule is developed on train. d1 chooses its threshold on fewer negatives than train would give. The guard cannot detect near-duplicate chats across splits or the multi-segment pairs noted in TASK-2. The carve-out's share and whether it is stratified (train has about 2,016 positives) are TASK-11's to decide and record before the first run.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep the helper in TASK-17 and choose Sentinel's threshold on train: its train scores are inflated, so the threshold would be too high. Train for d1 and validation for Sentinel (the first wording of TASK-22's decision-54): more negatives for d1, but two protocols, and train stops being held-out for d1 once anything about it is tuned there. Use part of test: tuning on test. Build the carve-out ad hoc inside TASK-11: TASK-13 and TASK-17 would need the same split and could drift from it.
<!-- SECTION:ALTERNATIVES:END -->

