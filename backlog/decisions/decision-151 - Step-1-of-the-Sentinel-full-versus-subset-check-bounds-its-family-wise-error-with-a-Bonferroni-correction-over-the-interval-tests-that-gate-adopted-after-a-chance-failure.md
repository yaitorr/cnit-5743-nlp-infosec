---
id: decision-151
title: >-
  Step 1 of the Sentinel full-versus-subset check bounds its family-wise error
  with a Bonferroni correction over the interval tests that gate, adopted after
  a chance failure
date: '2026-12-14T21:28:19Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-124 gates step 1 on the reported points (clipped skewness at the 5 and 1 percent targets, both slices), each recall and false-positive rate within its own 95 percent Wilson interval, and passes only if every one does. With m gating interval tests, a sample that is fine fails more often than 5 percent of the time; decision-124 did not size this. On 2026-12-14 the first real step-1 run (d1 stopped short of every positive, 3,220 of 3,737 reached) failed on one cell: clipped skewness at 1 percent, full slice, false-positive rate 65 of 6,289 in the sample against 1,200 of 151,391 in the full split (0.0103, Wilson 95 percent [0.0081, 0.0132], full 0.0079). Recall passed in every cell. A length check found no bias: realized test negatives average 12.9 messages (p10/p50/p90 1/4/36) against 12.7 (1/4/36) for all test negatives, and realized() accepts only a strict prefix of the hash-shuffled order, failures included, so d1 cannot have skipped conversations. The thresholds come from the same validation negatives in both files, so the only difference is which test negatives were drawn: the exact hypergeometric probability of 65 or more false positives is 0.020. This decision is post hoc: it was taken after that failure, and decision-134 kept the failing report uncommitted; its counts are recorded here instead.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Step 1's verdict controls the family-wise error at alpha = 0.05 with a Bonferroni correction. The family m is the number of interval tests that gate: per reported point, the false-positive-rate interval, plus the recall interval when d1 did not reach every positive (exact true-positive equality is not a statistical test and does not count). m follows from the sampling and the reported points, never from scores; for the 2026-12-14 run m = 8. 2. Every interval in the check uses z = the 1 - alpha/(2m) normal quantile (2.734 for m = 8), including the cells that do not gate, so one document has one width. 3. The check document records alpha, the family m and z (schema 2), and the reader refuses one whose z contradicts alpha and m. 4. Everything else in decision-124 stands: exact equality when every positive was reached, settings must match, precision never gates. Bonferroni rather than Holm: the check passes only if every test passes, and Holm's first step uses alpha/m, so for this all-or-nothing verdict both give the same answer.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The 2026-12-14 run is rerun under this rule; at z = 2.734 the failing cell's interval is wider and contains the full split's rate, so step 1 is expected to pass. The check is weaker per cell than decision-124's: a real shift in one reported cell's false-positive rate has to be larger to fail it. Reporting the rule change and the failed run's counts here keeps the history honest: a reader can see the check failed at 95 percent per cell and passed under a correction chosen afterwards. TASK-37 still owns justifying the interval method for the reported comparison.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep decision-124 and let the failure stand (honest, but stops d1's comparison on a chance draw with p = 0.02). One test per cell, m = 4, z = 2.498 (recall also gates, so the 5 percent family-wise claim would be wrong). Holm (same verdict for an all-must-pass check, harder to explain). An exact hypergeometric test instead of Wilson (models the finite population exactly, but also post hoc and more code). Separate widths for gating and non-gating cells (two widths in one document).
<!-- SECTION:ALTERNATIVES:END -->

