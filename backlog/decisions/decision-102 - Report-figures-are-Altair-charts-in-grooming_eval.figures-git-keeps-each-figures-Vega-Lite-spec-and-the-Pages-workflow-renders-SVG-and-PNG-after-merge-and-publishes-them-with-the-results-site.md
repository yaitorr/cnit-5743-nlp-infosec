---
updated_date: '2026-12-09T17:12:18Z'
title: >-
  Report figures are Altair charts in grooming_eval.figures; git keeps each
  figure's Vega-Lite spec, and the Pages workflow renders SVG and PNG after
  merge and publishes them with the results site
id: decision-102
date: '2026-12-09T17:05:38Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The report, the slides and the results page need the same figures from committed results only (decision-39). The page must use marimo's documented components and idioms and stay readable on a phone (AGENTS.md). A first version drew matplotlib figures: marimo documents them, but on the page they are fixed images whose text shrinks to about 6 px at phone width. David is drafting in Word and PowerPoint.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Each figure is an Altair chart built in grooming_eval.figures and registered by file name in FIGURES. The page shows it as a cell's output at width="container", so it reflows and has tooltips; a stacked chart is shown as its panels (how_early_panels), because Vega-Lite does not size a stacked chart to its container. scripts/build_figures.py writes, per figure, the Vega-Lite spec (<name>.vl.json), an SVG (vector, placed natively by Word and PowerPoint) and a PNG at three times the size as a fallback, rendered with vl-convert. Git keeps only the spec in report/figures/. The figures workflow checks on every pull request that could change a figure that each one draws and that the committed spec matches a fresh one. After a merge to main, the Pages workflow renders SVG and PNG on Linux and publishes them at <site>/figures/, which report/README.md links. altair and vl-convert-python replace matplotlib in the notebooks dependency group. Chosen by Yai Torres (TASK-11 assignee).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
One piece of code draws the page, report and slide figures. A pull request that changes a figure shows the change as a spec diff and fails CI if the spec was not rebuilt; no binaries enter git, and rendering happens in one place, so local fonts do not matter for what is published. The published SVG and PNG exist only after a merge; before it, they are on the machine that built them. Two dependencies are added to the notebooks group, and environment B's lock records the root project's groups, so changing them needs a relock there.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Commit spec, SVG and PNG: README links work on GitHub, but binaries in git, rendered on whichever machine built them. Build only in Pages: nothing to keep fresh, but a pull request cannot show or check a figure change before merge. Keep matplotlib: documented by marimo and byte-stable, but unreadable on a phone. Altair on the page and matplotlib for the slides: two drawings of each figure that can drift. Plotly: also documented by marimo; not tried, as Altair's Vega-Lite specs are smaller and vl-convert renders them without a browser.
<!-- SECTION:ALTERNATIVES:END -->

