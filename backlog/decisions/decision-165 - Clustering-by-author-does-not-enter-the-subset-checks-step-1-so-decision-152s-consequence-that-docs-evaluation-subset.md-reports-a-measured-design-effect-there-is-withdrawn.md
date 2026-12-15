---
id: decision-165
title: >-
  Clustering by author does not enter the subset check's step 1, so
  decision-152's consequence that docs/evaluation-subset.md reports a measured
  design effect there is withdrawn
date: '2026-12-15T17:17:52Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-152's consequences say decision-151 stands because clustering would only widen step 1's intervals, and that docs/evaluation-subset.md says so with the measured design effect. Step 1 compares a random sample of conversations with the finite test split it was drawn from; the sample is drawn conversation by conversation, so how conversations cluster by author does not change its sampling variation, and the doc already says so. TASK-39's pull-request review raised it (TASK-37 notes, 2026-12-15).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. decision-152's consequence on decision-151 is replaced: step 1 needs no design effect, because its sample is drawn conversation by conversation from the split it is compared with.
2. docs/evaluation-subset.md keeps its wording on step 1 and points to TASK-37's measured design effects for the comparison between detectors, where clustering does matter.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- No design effect is reported for the subset check.
- decision-152 otherwise stands.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Report a design effect for step 1 anyway: it would describe a sampling design the subset did not use.
<!-- SECTION:ALTERNATIVES:END -->

