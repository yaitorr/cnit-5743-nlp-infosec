---
id: decision-25
title: >-
  The grooming taxonomy is built on Ringenberg section 5 strategies with stable
  IDs, and explicit or implicit is a form of each strategy
date: '2026-12-05T12:25:37Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-21 drafted two top-level categories, explicit violations and inferred risks, filled with examples. Review against Ringenberg et al. (2022), TASK-12 and TASK-22 found that the two lists mixed strategies with how they appear, and that TASK-12 needs every d1 question to trace to a strategy.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
docs/grooming-taxonomy.md has one entry per post-Internet strategy in Ringenberg section 5 (GS-01 to GS-10), each with a section-cited definition and a description of what it looks like in chat. Explicit (overt in the wording) and implicit (read across several turns) are forms a strategy can take, and the label goes on each form. "Inferred" is renamed "implicit" everywhere. Authority, substance use, repetition, fantasy, profanity and hate speech are left out or folded in, with reasons written down.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
A d1 question traces to a strategy ID and a form (TASK-12 AC #2 and #3). The taxonomy is a policy document, not a detector design: it sets no thresholds, review capacity or early-detection window. Where a strategy has no overt form (trust, deception), that is stated.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep two categories (explicit versus inferred) and list examples under each: rejected because one strategy can appear in both ways, so the lists duplicate or force a choice. Label each strategy with one form: rejected for the same reason. Use Bihani (2025) six categories as the backbone: kept as a secondary source, since Ringenberg is the primary review and the strategy list TASK-12 cites.
<!-- SECTION:ALTERNATIVES:END -->

