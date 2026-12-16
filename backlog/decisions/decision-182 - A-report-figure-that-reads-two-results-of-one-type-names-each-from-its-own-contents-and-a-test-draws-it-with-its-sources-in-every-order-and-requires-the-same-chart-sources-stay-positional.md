---
id: decision-182
title: >-
  A report figure that reads two results of one type names each from its own
  contents, and a test draws it with its sources in every order and requires the
  same chart; sources stay positional
date: '2026-12-16T11:49:39Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-172 lets a FIGURES entry name several sources, passed to draw by position, and left one risk open: two sources of one type (two sweep files) swapped in the registry would draw a mislabelled chart, and the test that draws every figure would not notice. It asked to revisit this when a figure needs two results of one type. TASK-42's comparison-how-early and comparison-review-cost each read Sentinel's and d1's comparison sweeps, both loaded by read_sweep. On 2026-12-16, at TASK-42's Layer 3 checkpoint, Yai chose between keeping sources positional with a permutation test (the architectural reviewer's recommendation) and naming sources by role (sentinel=, d1=), and chose the permutation test.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Sources stay positional, as decision-172 set. A figure whose sources include two or more loaded by the same reader must not depend on their order: it names each result from that result's own contents. For the comparison figures, pairing.by_detector reads each sweep's detector from its rows and reported points, refuses anything that is not one comparison (evaluation.check_paired), and returns the sweeps in DETECTOR_NAMES order. A test in tests/test_figures.py finds every FIGURES entry with such sources, draws it with its sources in every order, and requires one identical spec. A second test requires every comparison-* figure to read only files that pairing.SOURCES names, so the committed-results pairing check covers them. Supersedes decision-172; the rest of it, and decision-144 as it refines, stands.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
A swap of same-type sources in FIGURES cannot mislabel a chart, and a figure that would be mislabelled by one fails the test before it is published. The Figure docstring states the rule. The cost is that each such figure needs a way to tell its results apart from their contents (here, the detector a sweep holds); a future pair that cannot be told apart that way, such as two runs of one detector, needs a new decision, likely sources named by role. FIGURES entries keep their shape, so the existing figures and their committed specs are unchanged.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Name sources by role (Figure(sources={'sentinel': ..., 'd1': ...})): explicit at the call site, but every FIGURES entry and draw signature changes shape, and the role names would still have to match the files' contents to be safe. Keep decision-172 unchanged: leaves the swap undetected for exactly the figures TASK-42 adds. Check the order inside each draw function only: the same protection without a registry-wide test, so a later figure could skip it.
<!-- SECTION:ALTERNATIVES:END -->

