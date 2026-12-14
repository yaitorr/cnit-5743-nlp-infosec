---
id: decision-103
title: >-
  The carve-out keeps PAN-2012's 20,200-chat negative author group whole on the
  index side, and Sentinel's index keeps every distinct benign text (about 24:1)
date: '2026-12-09T17:41:04Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Recorded on 2026-12-08, before any scoring, as decision-82; renumbered on 2026-12-09 because main's decision-82 (the d1 question set) took that number on another branch. Content unchanged.

Aggregate counts on PAN-2012 before any scoring (2026-12-08). Train has 44,050 author groups, 43,882 of them a single chat. One negative group holds 20,200 chats (31% of train negatives) and 12,301 authors, joined transitively; its busiest author is in 3,868 chats. Groups go to one side whole (decision-80), and this one fell on the index side, so validation holds 8,995 negatives (13.9% of train negatives, not 20%) and 535 positives. Test shares authors with train less rarely than assumed: 2 of 254 predators, but 31.7% of test negatives and 17.4% of test positives share an author with the index side; validation shares none. The index's harmful side holds 21,086 distinct texts and its benign side 509,632, so keeping every benign text gives about 24:1. decision-71 left neg_to_pos_ratio and the seed to be fixed from aggregate counts, never from scores.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Keep the carve-out as decision-80 defines it: 20% of author groups per label, with the large group whole on the index side. Validation's share of negatives (13.9%) and the largest group are recorded in the sweep's carve-out counts.
2. Sentinel's index keeps every distinct benign text: from_texts is called with neg_to_pos_ratio=None, so no negatives are dropped and the seed has no effect. The seed is still fixed at 0 and recorded, as the project's other scripts do.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Validation negatives (8,995) still exceed decision-77's 7,300. Validation negatives share no author with the index while a third of test negatives do; a negative whose author also wrote benign-side messages tends to score lower, so validation negatives probably score somewhat higher than test negatives. The threshold is then somewhat stricter than needed: test's false-positive rate should land at or below the target and recall may be understated. The sweep reports the rate test reaches, which shows whether that holds. Validation under-represents long multi-author chats (16.9% of its negatives are in the flagged slice, 24.9% of test's), which the slice's validation counts in each row make visible. Scoring cost grows with the index: about 2.3 times a 10:1 index; the timing probe measures it before the full run.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Fill validation to 20% of conversations instead of 20% of groups (about 13,000 negatives): more validation negatives, but a new carve-out rule and reworked layer-3 code six days before the team stops. Ignore very active authors when joining groups, which breaks up the large group: validation would then share those authors with the index, the leakage grouping exists to prevent. Downsample the benign side (10:1 or 5:1): cheaper scoring, but fewer benign neighbours, so more false positives, which the brief asks about, to save time the run appears to have.
<!-- SECTION:ALTERNATIVES:END -->

