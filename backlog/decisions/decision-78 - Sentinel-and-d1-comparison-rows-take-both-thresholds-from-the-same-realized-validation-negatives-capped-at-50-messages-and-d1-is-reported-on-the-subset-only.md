---
updated_date: '2026-12-08T19:39:16Z'
id: decision-78
title: >-
  Sentinel and d1 comparison rows take both thresholds from the same realized
  validation negatives capped at 50 messages, and d1 is reported on the subset
  only
date: '2026-12-08T19:38:10Z'
status: proposed
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-56 reports every PAN-2012 result on the full split and on the flagged slice. decision-72 (which replaced decision-58's carve-out with one grouped by author) has every detector take its threshold from validation negatives, and decision-75 chooses one threshold per detector configuration and target rate on all validation negatives, applied unchanged to the full split and the slice. All three predate decision-77, under which d1 scores only a hash-ordered sample of test and validation conversations, capped at 50 messages. That left open which threshold the Sentinel versus d1 comparison uses, and what d1 reports on. Capping lowers a conversation's top score, so a threshold set on uncapped conversations sits higher than one set on capped ones. Yai chose, 2026-12-08. This applies decisions 56, 72 and 75 to the subset and supersedes none of them.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. d1 is reported only on the subset decision-77 realizes: the conversations its run finished, in hash order. decision-56's two views still apply inside it (all subset conversations, and those in the flagged slice). d1 has no rows computed on the whole test split; its precision-type numbers estimate the whole split through decision-77's prevalence correction.
2. Comparison rows. Both detectors are scored on the same realized test conversations, prefixes 1 to 50. For each detector configuration and false-positive rate, one threshold is chosen on all the realized validation negatives, also capped at 50 messages, the same negatives for both detectors. As decision-75 says, that threshold applies unchanged to the subset's full and slice rows, and the slice's own validation false-positive rate is reported next to the target.
3. Sentinel's full-split rows (the whole test split, uncapped) keep the threshold chosen on all validation negatives, uncapped, as decisions 72 and 75 say.
4. Every Sentinel row says which of the two it is through the evaluation-set dimension of the sweep (full or subset), so a reader never compares rows with different thresholds without seeing it.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Both detectors in a comparison row face the same negatives under the same cap, so the gap between them is the detectors, not how their thresholds were estimated. Sentinel carries two threshold sets; the TASK-35 doc explains why its full-split and subset numbers differ (sample, cap and threshold together). Thresholds rest on fewer negatives: at 1% false positives, about 73 of 7,300 validation negatives lie above the threshold, and about 36 at the 3,650 floor, so low-rate thresholds are noisier than on the whole carve-out; TASK-37 reports that uncertainty. If the d1 run stops early, the comparison uses whatever validation negatives it finished, for both detectors.

Proposed brief edit (decision-55; a team member approves it in the pull request that carries this decision, and only then is it published).
Section: What we'll measure, Early detection.
Now says: "How many messages into a predatory conversation does each approach first flag it, at a fixed low false-positive rate? Data: PAN-2012."
Contradicted by: d1 cannot score every PAN-2012 test chat before 2026-12-14, so the two detectors are compared on a sample, read up to message 50.
New wording: "How many messages into a predatory conversation does each approach first flag it, at a fixed low false-positive rate? Data: PAN-2012. d1 is too slow to read every test chat before our deadline, so we compare the two detectors on every grooming conversation plus a random sample of harmless ones, each read up to its 50th message, with both review thresholds set on the same held-out harmless chats. Sentinel is also reported on the whole test set."
Update line: "Updated December 8, 2026: the Sentinel and d1 comparison now uses every grooming conversation and a random sample of harmless ones, read up to message 50, because d1 cannot read the whole test set in time."
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Whole validation carve-out for Sentinel everywhere: one Sentinel threshold set on more negatives, but the comparison would mix detector quality with differences in threshold sample and cap. Whole carve-out capped at 50 for Sentinel: same cap, but still different negatives from d1, and a second threshold set anyway. Thresholds from test negatives: tuning on test (decision-72). Score d1 on the whole test split: about 829 machine-hours even capped, not feasible before 2026-12-14 (decision-77).
<!-- SECTION:ALTERNATIVES:END -->

