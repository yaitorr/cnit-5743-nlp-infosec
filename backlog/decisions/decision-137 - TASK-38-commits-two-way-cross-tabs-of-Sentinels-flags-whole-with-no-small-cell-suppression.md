---
id: decision-137
title: >-
  TASK-38 commits two-way cross-tabs of Sentinel's flags whole, with no
  small-cell suppression
date: '2026-12-12T00:20:18Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
A full cross-tab of overlap x band x authors x label x slice x point would hold hundreds of cells, many with one or two conversations, which comes close to a per-conversation row (AGENTS.md, Data handling, does not settle where counts end and rows begin). Suppressing small cells while committing totals that must reconcile with the sweep lets anyone recover them by subtraction.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The committed file holds only the cross-tabs the acceptance criteria need, each over at most two dimensions (overlap; band; authors; overlap x band; shares an author with the index), per point, split, slice and label. Every count is committed, empty groups included, in a fixed order.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Coarse cells protect better than suppression and keep the reconciliation with the sweep checkable. Questions needing a three-way cut cannot be answered from the committed file; the private per-conversation rows in results/private/ can answer them locally.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Full cube, greyed on the page under 10 conversations as TASK-11 does: most detail, but greying is a display rule, not a commit rule, and many cells would be single conversations. Suppress cells under a minimum: reversible by subtraction from the reconciling totals.
<!-- SECTION:ALTERNATIVES:END -->

