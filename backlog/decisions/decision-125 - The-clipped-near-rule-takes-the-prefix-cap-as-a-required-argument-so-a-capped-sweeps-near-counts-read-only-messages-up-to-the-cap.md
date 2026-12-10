---
id: decision-125
title: >-
  The clipped near rule takes the prefix cap as a required argument, so a capped
  sweep's near counts read only messages up to the cap
date: '2026-12-10T11:42:37Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
near_clipped classifies each conversation from all of its cached log ratios (decision-97). Under the 50-message cap (decision-114 puts the cap inside sweep), a ratio past message 50 would still mark a capped conversation as near the cut-off or above it, so n_near counts would read messages the capped rows never score.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
clipped_near_rule takes the cap as a required keyword (None for uncapped), and near_clipped reads only the log ratios up to it. The caller states the cap, as sweep states it for scores.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Full-split rows are unchanged (cap None). CHECK_CAP and COMPARISON count near prefixes on the same messages they score. A test covers a ratio past message 50 near the cut-off and one above it.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Capping the cached records in the caller (the cap could again be forgotten, which decision-114 avoids for scores). Having sweep hand capped records to the near rule (widens NearRule's contract for one rule).
<!-- SECTION:ALTERNATIVES:END -->

