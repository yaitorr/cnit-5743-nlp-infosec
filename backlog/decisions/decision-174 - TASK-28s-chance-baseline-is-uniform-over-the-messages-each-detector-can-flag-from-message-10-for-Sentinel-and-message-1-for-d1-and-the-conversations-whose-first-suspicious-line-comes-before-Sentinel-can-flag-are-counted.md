---
id: decision-174
title: >-
  TASK-28's chance baseline is uniform over the messages each detector can flag,
  from message 10 for Sentinel and message 1 for d1, and the conversations whose
  first suspicious line comes before Sentinel can flag are counted
date: '2026-12-16T00:22:53Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-173 set a uniform-position baseline over messages 1 to n. TASK-28's alignment review found that it ignores a fixed floor in Sentinel's timing: skewness returns 0 for fewer than 10 message scores (detectors/sentinel.py, DEFAULT_MIN_SIZE_OF_SCORES), and Sentinel's 5% threshold is the smallest positive number, so Sentinel cannot flag before message 10 (decision-166 met the same floor). Wherever the first suspicious message s is at or before 10, Sentinel lands at or after it automatically. d1 can flag from message 1. One baseline over 1..n would therefore read differently for the two detectors, and a gap between them could come from the floor alone. Example: n = 20, s = 15 gives 6/20 = 0.30 over 1..20, but 6/11 = 0.55 over 10..20, the messages Sentinel can flag.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Unchanged from decision-173: a true positive's first flag counts as placed on suspicious content when it lands at or after the first labelled suspicious message.
2. The chance baseline is uniform over the messages the detector can flag: for a true positive with n messages read and first suspicious message s, and a detector whose earliest possible flag is message f, the chance is (n - max(s, f) + 1) / (n - f + 1); the baseline is the mean over the true positives measured. f = 10 for Sentinel (the skewness floor), f = 1 for d1. n is capped where the evaluation caps prefixes (50 on the shared subset). Every true positive has n >= f, since it was flagged.
3. Each evaluation also reports how many measured true positives have s <= f, where the outcome is forced for that detector (for Sentinel, s <= 10).

Why: the baseline should describe chance placement for the detector being measured; it stays exact and states in one sentence; and it keeps the two detectors' shares each comparable with its own chance level.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- The metric takes each detector's earliest possible flag f as an input, in addition to lengths; f comes from the detector's configuration, not from data.
- The baseline's remaining limit (decision-173): it ignores the detector's timing beyond the floor; a detector that flags late within the allowed range still beats it without using content. The share is read beside the median first flag over the measured true positives.
- Shares are compared each against its own baseline, never Sentinel's share against d1's directly, since each is over that detector's own catches.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- One baseline over 1..n for both (decision-173): biased in Sentinel's favour, as above.
- Move d1's flags up to message 10 and use one baseline over 10..n, as decision-166 did for timing: one baseline for both, but it changes d1's own result and leaves out d1's early flags, which are part of what is measured.
<!-- SECTION:ALTERNATIVES:END -->

