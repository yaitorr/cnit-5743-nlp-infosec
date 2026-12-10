---
id: decision-116
title: >-
  Step 1 of the Sentinel full-versus-subset check keeps the conversations d1
  could not read or failed on; steps 2 and 3 leave them out
date: '2026-12-10T03:27:43Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-39 AC #3 separates why Sentinel's subset rows differ from its full-split rows, one change at a time (docs/evaluation-subset.md): step 1 the sample (uncapped, at the full-split thresholds), step 2 the 50-message cap, step 3 the subset thresholds. The TASK-13 decisions on unreadable and failed conversations leave them out of both detectors' comparison rows and ask the check to account for them. Sentinel has scores for them (TASK-11's cache), so step 1 can keep or leave them out; decision-114's subset_sampling allows either. Chosen by Yai on 2026-12-10, before any subset result.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Step 1 (CHECK_SAMPLE) keeps every realized conversation: its Sampling is built with no unreadable or failed ids. It then tests the sampling and the prevalence correction alone: when the run reached every positive, its true positives and recall must equal the full-split rows exactly, and any gap is a bug; its false-positive rate must agree within Wilson intervals.
2. Steps 2 (CHECK_CAP) and 3 (COMPARISON) leave the unreadable and failed conversations out, as the comparison rows do. Step 2 therefore differs from step 1 by the cap and the exclusion together; the exclusion's size is reported with it (at most about 6 plus the failed ones per group).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- Step 1 has an exact pass criterion for positives, not only an interval.
- The exclusion is not a step of its own; its effect is bounded and reported in step 2.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- Leave them out from step 1: every step matches the comparison set, but step 1 no longer matches the full rows exactly if any positive failed.
- A separate step for the exclusion: one more file for a change of a handful of conversations.
<!-- SECTION:ALTERNATIVES:END -->

