---
id: decision-185
title: >-
  TASK-37's comparison table is the side by side, with earliness rows, and both
  detectors' curves and review cost on the subset are registered report figures
  beside Sentinel's whole-split ones
date: '2026-12-16T16:47:37Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-42 AC #1 asks for the two detectors side by side on the subset. TASK-37 already shows them there at the 5% and 1% targets, with author-resampled intervals. The report and the video's review-cost slide had placeholders waiting for both detectors' curves.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
No second table: TASK-37's is the side by side, with its review rows and F1 labelled (adjusted) and two earliness rows per detector (caught by message 15, half caught by message). comparison-how-early and comparison-review-cost are registered figures drawn from the two comparison sweeps, on the page and in report/figures; sentinel-how-early and sentinel-review-cost stay as they are, for the whole test split. Under decision-182 each new figure names its sources from their contents. TASK-42 gained AC #7 for this.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
One place to read the comparison; the report and the video use the same figures as the page. The subset figures stop at message 50, where the sample was cut, and say so.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
A new side-by-side table: duplicates TASK-37's numbers. Page-only review cost: the report's and the video's placeholders would stay open. Replacing Sentinel's whole-split figures: loses the longer conversations the subset cuts.
<!-- SECTION:ALTERNATIVES:END -->

