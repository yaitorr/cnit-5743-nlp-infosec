---
id: decision-145
title: >-
  The report's explanatory diagrams are plain SVG drawn in
  grooming_eval.diagrams from committed results; git keeps each SVG, and the
  Pages workflow renders a PNG and publishes both beside the report figures
date: '2026-12-13T22:00:10Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The final report explains its method with two drawn diagrams: where each PAN-2012 conversation goes (index side, validation, leakage drop, thresholds, full split, shared subset) and how a detector reads a conversation message by message. decision-102 makes every report figure an Altair chart whose Vega-Lite spec git keeps, but these are boxes and arrows, not charts of results, and they were first drawn by a one-off script outside the repository with counts typed in by hand. They do not belong on the results page (decision-39), which shows results.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Explanatory diagrams sit beside decision-102's figures rather than under it. Each is drawn as SVG text by a function in grooming_eval.diagrams and registered by file name in DIAGRAMS with the committed results it reads; every count is read from those files and every marker (Sentinel's 10-message minimum, the 15-message early anchor, the 50-message prefix cap) from the code constant that defines it. scripts/build_diagrams.py writes <name>.svg, which git keeps under report/diagrams/ because it is plain, repeatable text, and <name>.png at three times the size, rendered with vl-convert and not committed. A test fails when a committed SVG differs from a fresh one. After a merge to main the Pages workflow publishes both at <site>/diagrams/; the results notebook does not show them. The figures and diagrams share one palette module. Chosen by Yai Torres (TASK-45 assignee).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
A diagram cannot drift from the results or constants it shows: a change to either fails CI until the SVG is rebuilt, and the change shows as an SVG diff. Unlike the figures, the committed file is the drawing itself, so the report can link it on GitHub before a merge. SVG is placed by Word and PowerPoint as text in Helvetica or Arial, so a machine without either substitutes a sans-serif; the published PNG is rendered on Linux. Layout is hand-placed coordinates, so a much longer label needs its box moved by hand.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Redraw both in Altair under decision-102: fits the existing rule, but a box-and-arrow layout fights a chart grammar and would lose its layout. Altair for the protocol diagram and SVG for the data flow: truest to each, but two mechanisms for two figures. Hard-code the counts: simpler, but a rerun or a changed split leaves the diagram silently wrong. Commit the PNG too: binaries in git for no gain, since the Pages workflow renders it.
<!-- SECTION:ALTERNATIVES:END -->

