---
superseded_by: decision-174
updated_date: '2026-12-16T00:23:13Z'
id: decision-173
title: >-
  TASK-28 counts a first flag as placed on suspicious content when it lands at
  or after the first labelled suspicious message, and compares that share with a
  uniform-position chance baseline
date: '2026-12-16T00:09:21Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Latency-weighted F1 and the detection-rate curve (TASK-10, Vogt et al., 2021) credit any flag on a grooming conversation, so a flag on harmless opening messages counts as early detection. An et al. (2025) found that early-detection systems place many first warnings on such turns: about half of the BERT-base baseline's first warnings landed on turns labelled as unrelated to grooming. TASK-28 measures where first flags land using PAN-2012's suspicious-line labels (decision-5), the only message-level signal we have (decision-47). Two choices were open: what counts as a well-placed flag, and what the resulting share is compared against. Neither Vogt et al. (2021) nor An et al. (2025) gives a chance baseline for flag position.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. A true positive's first flag counts as placed on suspicious content when its position is at or after the first labelled suspicious message. Sentinel and d1 score prefixes, so a flag at message l means the detector had read messages 1 to l: "at or after" means it had read some judged-suspicious content when it flagged.
2. The share is reported beside a uniform-position chance baseline: for each true positive with n messages read and first suspicious message s, the chance that a flag at a uniformly random message lands at or after s is (n - s + 1) / n; the baseline is the mean of that over the true positives measured. n is the conversation's length, capped where the evaluation caps prefixes (50 on the shared subset).

Why uniform: it is exact (a closed form, no random draws or seed); it can be explained in one sentence; the literature offers no convention to follow; and the alternative below is very noisy at d1's 51 catches at the 5% target.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- The metric takes conversation lengths (or the evaluation's cap) in addition to labels, first-flag positions and first-suspicious positions; TASK-28's criterion #1 says so. Lengths are per-conversation and stay in results/private/; only the share, the baseline and their counts are committed.
- Limit, stated wherever the share is shown: the uniform baseline ignores the detector's own timing. A detector that tends to flag late beats it without using content. The share is read with the detector's speed (the median first-flag latency), already reported, beside it.
- The share is not comparable number for number with An et al.'s success rate: their labels are ChatCoder2 phases on every turn and they count only flags on a risky turn itself.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- On a labelled line (An et al., 2025): stricter, and right for a turn classifier, but PAN-2012 marks only the predator's judged-suspicious lines, so a flag on the reply right after one would count as a miss. Not reported.
- Shuffled flags (a permutation baseline that keeps the detector's flag positions and breaks their link with content): controls for timing, but is harder to explain, needs a rule when a flag moves to a shorter conversation, and is mostly noise for d1. Not adopted.
- No baseline: leaves the share uninterpretable, since an early first suspicious line puts almost any flag after it.
<!-- SECTION:ALTERNATIVES:END -->

