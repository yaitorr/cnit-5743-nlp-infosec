---
id: decision-89
title: >-
  The trustworthy-computing page assesses five NIST-mapped properties plus bias
  and subjectivity, summarising other tasks' findings and marking unmeasured
  cells
date: '2026-12-09T00:02:47Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-32 (course step 5) assesses Sentinel, d1 and the review process against trustworthy-AI properties, reusing other tasks' findings. Those tasks (TASK-11, 13, 15, 23, 24, 28, 29) had not run on 2026-12-08; report writing starts 2026-12-14.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The assignee (David, 2026-12-08): the page covers the task's five properties mapped to NIST AI RMF 1.0 (transparency: accountable and transparent plus explainable and interpretable; accountability; fairness: fair with harmful bias managed; privacy: privacy-enhanced; robustness: valid and reliable), with security as one line under robustness. It adds a section on bias and subjectivity (data, algorithmic and automation bias, subjectivity in ground truth) and, under privacy, data minimization vs performance, overall retention, and aggregation and the mosaic effect. It summarises and links the tasks that own each finding; result cells read 'pending TASK-N' and become 'not measured' at the 12/14 cutoff. Evasion robustness is stated as a gap, not tested. TASK-34 gets a note to use the page.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Design-level parts are written now; results fill in as tasks land. No new experiments. One version of each finding, owned by its task.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Write it all after results. All seven NIST characteristics. Security as a separate property. A late evasion test.
<!-- SECTION:ALTERNATIVES:END -->

