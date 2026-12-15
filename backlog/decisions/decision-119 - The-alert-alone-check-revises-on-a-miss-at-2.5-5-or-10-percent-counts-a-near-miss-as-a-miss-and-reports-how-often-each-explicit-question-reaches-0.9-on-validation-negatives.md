---
id: decision-119
title: >-
  The alert-alone check revises on a miss at 2.5, 5 or 10 percent, counts a near
  miss as a miss, and reports how often each explicit question reaches 0.9 on
  validation negatives
date: '2026-12-10T03:46:48Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
docs/alert-rule.md defines the check (decision-113, decision-84) but not which decision-54 rates trigger David's one revision, how a score within the near tolerance of a threshold counts, or which rule the ablations use after a revision. The smoke run (decision-112) saw q14 at 0.969 on one validation negative prefix. Chosen by Yai on 2026-12-09 (Track B plan, choices 8, 9 and 10).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. A miss at 2.5%, 5% or 10% triggers the one revision; 1% is reported but is for comparison only (decision-54).
2. A check score within the configuration's near tolerance below the threshold is reported as near and counts as a miss.
3. After a revision, each ablation changes one value from the revised MAIN.
4. The check also reports, for q06, q09 and q14, the share of realized validation negatives whose highest P(yes) up to message 50 reaches 0.9, as context, validation only, aggregate.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The check has a definite trigger before anyone sees its result. The 0.9 shares show whether an explicit question also fires on harmless chats, which raises the thresholds it has to cross.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Trigger at every rate, 1% included: decision-54 keeps 1% for comparison. Treat a near miss as a pass: the noise could equally put it below. Ablations from the original weights: they would no longer differ from the reported rule by one value.
<!-- SECTION:ALTERNATIVES:END -->

