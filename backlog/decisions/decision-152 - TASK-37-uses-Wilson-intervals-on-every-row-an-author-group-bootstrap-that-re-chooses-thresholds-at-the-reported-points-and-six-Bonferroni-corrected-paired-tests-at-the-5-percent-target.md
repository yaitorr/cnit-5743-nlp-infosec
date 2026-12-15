---
updated_date: '2026-12-14T22:36:11Z'
id: decision-152
title: >-
  TASK-37 uses Wilson intervals on every row, an author-group bootstrap that
  re-chooses thresholds at the reported points, and six Bonferroni-corrected
  paired tests at the 5 percent target
date: '2026-12-14T22:34:14Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-37 attaches uncertainty to the Sentinel versus d1 comparison on TASK-35's subset. Three things make per-conversation Wilson intervals too narrow there. First, one author's conversations are flagged together (TASK-38), so they are not independent draws. Second, each threshold is chosen on realized validation negatives (decision-78): at the 1 percent target only about 63 of 6,289 sit above it, so a different draw would move it, and decision-78 assigns that uncertainty to TASK-37. Third, both detectors judge the same conversations, which a paired test can use. Realized sizes from the committed step-1 check: 3,220 of 3,737 test positives, 6,289 test negatives, 6,289 validation negatives; on the flagged slice 1,473 positives and 1,572 negatives. TASK-39's step 1 passed on 2026-12-14, so TASK-13 Track B could read d1's test results through the gate (decision-118) at any time. This decision is taken before any d1 test result is read, so the method cannot be chosen to suit the outcome (contrast decision-151, adopted after a failure). Chosen by Yai on 2026-12-14, after an alignment review of the plan.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Every rate in both detectors' comparison sweeps (recall, false-positive rate, flag rates) gets a 95 percent Wilson interval (report.Rate.wilson), computed from the row's counts when read, never stored. It is labelled as assuming independent conversations and a fixed threshold. The sweep format stays at schema 3.
2. Author groups: conversations that share any author are joined (union-find, as in decision-72's carve-out), over the realized validation negatives and the realized test subset together, since a shared author links a threshold to test flags. Before any interval is computed, a diagnostic commits only the number of groups and their size distribution per sampling group. The bootstrap goes ahead only if each sampling group has an effective number of groups, (sum of sizes)^2 / sum of sizes^2, of at least 30; otherwise the method returns to Yai.
3. At the reported points (each detector's reported configuration at the 5 and 1 percent targets, both slices; d1's rule identified by the test-read gate's fingerprint), recall, false-positive rate, latency-weighted F1, corrected precision and first and second reviews per 1,000 (decision-115) get percentile intervals from a stratified cluster bootstrap: author groups are resampled with replacement within each sampling group (test positives, test negatives, validation negatives), a group spanning sampling groups being drawn whole, and in each round both detectors' thresholds are re-chosen on the same resampled validation negatives. B = 20,000 rounds, fixed seed recorded; the Monte Carlo error of each bound is reported.
4. A second bootstrap with the thresholds held fixed gives the design effect for each rate, (fixed-threshold width / Wilson width)^2. The extra width of the re-thresholded run over the fixed one is reported separately as threshold noise.
5. Paired tests, at the 5 percent target on the full and flagged slices, three outcomes each, a family of k = 6: (a) recall within 50 messages, (b) false-positive rate, (c) the mean paired difference in first-flag message among positives both detectors catch, with how many both caught. Each verdict is the bootstrap interval for Sentinel minus d1 at level 1 - 0.05/6; a difference is beyond chance when that interval excludes 0. Exact McNemar (b, c and p from the discordant pairs) is reported beside (a) and (b) as a check that ignores clustering and threshold noise; where they disagree, the bootstrap verdict governs and the page says why.
6. The 1 percent target keeps its intervals from item 3 and is labelled not tested: the report may not say there is no difference there.
7. Committed: a separate results file (results/pan2012_comparison_uncertainty.json, with its own typed writer and reader that apply write_sweep's checks) holding intervals, design effects, the 2x2 agreement counts, McNemar p-values, difference intervals and verdicts, alpha, k, levels, B, seed and the group-size diagnostic. Private (results/private/): per-conversation paired flags and latencies, group assignments, bootstrap replicates.
8. TASK-13 Track B reads d1's test results only after this decision is committed; nothing else holds the gate.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- The intervals the report quotes include author clustering and threshold noise; Wilson stays beside them as the familiar reference, and the design effect tells a reader how much it understated.
- The tests answer, at the preferred operating point, whether one detector catches more, whether it catches sooner, and whether it wrongly flags more. Overall false-positive rate is not "who is wrongly flagged" (TASK-15, decision-141).
- Inference is to conversations like PAN-2012's test set (a superpopulation): positives are the whole test population or the share d1 reached. Intervals do not cover the bias from excluded unreadable or failed conversations (decision-115) or from decoys standing in for children.
- The speed outcome conditions on both detectors catching a conversation; the both-caught count is reported so a reader can see how much that selects.
- decision-151 stands unchanged: clustering would only widen its intervals and make step 1 easier to pass; docs/evaluation-subset.md says so with the measured design effect.
- TASK-18's cascade comparisons need their own family.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- Wilson only: from counts, cheap, but ignores clustering and threshold noise.
- Wilson with a design-effect adjustment (n / DEFF): one estimated correlation for every rate, and no threshold noise.
- Clusters by one author per conversation (many small groups, but arbitrary for negatives) or a multiway cluster bootstrap (principled, hard to explain and test).
- Clustered McNemar (Obuchowski 1998): handles clustering in closed form, but not threshold noise.
- A family of 8 tests including the 1 percent target: makes a comparison-only point confirmatory and widens every 5 percent interval; its cells are small (about 16 false positives on the flagged slice).
- Holm on bootstrap p-values: more powerful for per-test verdicts, but gives no matching interval.
- New fields in the sweep (schema 4): a stored interval can disagree with its row's counts, and a paired result spans two detectors' files.
- Speed as mean first-flag message with a miss counted as 51: uses every positive but mixes misses with slowness.
<!-- SECTION:ALTERNATIVES:END -->

