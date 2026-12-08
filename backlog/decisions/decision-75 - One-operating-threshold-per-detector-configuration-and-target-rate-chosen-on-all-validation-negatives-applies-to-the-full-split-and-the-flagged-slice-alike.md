---
id: decision-75
title: >-
  One operating threshold per detector configuration and target rate, chosen on
  all validation negatives, applies to the full split and the flagged slice
  alike
date: '2026-12-08T14:49:08Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-56 reports every result on the full split and on the flagged slice (at least 6 non-empty messages, at least two authors). The slice could get its own threshold, chosen on the slice's validation negatives. Chosen by Yai, 2026-12-08.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
For each score (clipped or unclipped), aggregator and max_fpr, one threshold is chosen with threshold_at_fpr on all validation negatives and applied unchanged to both the full test split and the flagged slice. The slice's validation false-positive rate is reported next to the target.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
A platform runs one threshold, and the full-vs-slice gap then reflects only which chats are evaluated. Longer chats have more prefixes and more chances to be flagged, so the slice's rates can exceed the target; that is reported, not corrected.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
A threshold per slice, chosen on the slice's validation negatives: closer to Vogt's VTPAN setup, but two operating points per configuration, and the comparison mixes data with thresholds.
<!-- SECTION:ALTERNATIVES:END -->

