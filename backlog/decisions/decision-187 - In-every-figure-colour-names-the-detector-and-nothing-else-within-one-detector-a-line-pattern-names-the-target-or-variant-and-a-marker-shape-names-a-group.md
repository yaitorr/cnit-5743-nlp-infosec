---
updated_date: '2026-12-16T19:16:12Z'
id: decision-187
title: >-
  In every figure colour names the detector and nothing else; within one
  detector a line pattern names the target or variant and a marker shape names a
  group
date: '2026-12-16T18:49:00Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Sentinel is blue and d1 orange in the comparison figures (palette.SERIES slots 1 and 2), but three Sentinel-only registered figures reused the same slots for other things: sentinel-how-early drew its 5%, 1% and top-3-mean lines in blue, orange and aqua; sentinel-recall-by-overlap and sentinel-conda-beside-pan2012 drew their two groups in blue and orange. A reader of the report or video who learned orange as d1 would misread those figures. Found in TASK-42's whole-page chart check.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Colour names the detector only. sentinel-how-early draws all three lines in Sentinel's blue: the reported targets solid then dashed (figures.DASHES, as comparison-how-early already does) and the sensitivity variant dotted (VARIANT_DASH). Dumbbells draw both groups in the detector's colour and tell them apart by marker shape (GROUP_SHAPES: circle, square), named in the legend and labelled with their values. A group drawn in two figures takes the same shape in both: PAN-2012's harmless chats with three or more authors are the circle in sentinel-false-alarms-by-author-count and in sentinel-conda-beside-pan2012. Patterns never cycle, and a dumbbell draws exactly two groups: a figure that would need a third target pattern or a third group shape raises. Greys stay what they were, reference lines, chance and validation: they name no detector and no group of one. Chosen by Yai (2026-12-16) over keeping colour for groups in non-detector hues, which would still have needed patterns for sentinel-how-early's three lines, giving two rules instead of one.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Five committed figure specs change. sentinel-how-early, sentinel-recall-by-overlap and sentinel-conda-beside-pan2012 are redrawn. comparison-how-early gets longer legend swatches (symbolSize 400), which every figure that tells lines apart by pattern now has, so a solid and a dashed key read apart. sentinel-recall-by-overlap also stacks its legend, which overflowed a phone. d1-question-yes-share moves from filled against hollow circles to circle (grooming) and square (harmless), both filled in d1's colour (Yai, 2026-12-16). Hollow then keeps a single meaning across figures, a result to read with caution: a point on fewer than 10 catches in comparison-review-cost, and the check outside the planned tests in comparison-paired-differences. decision-185 kept sentinel-how-early on the whole test split and left it as it was. This decision keeps it on the whole split and changes only how its lines are drawn, so its committed spec is no longer byte-identical to TASK-42's start. The report's captions, the results page and report/README.md describe the patterns and shapes. The new sentinel-false-alarms-by-author-count follows the rule from the start. A future figure with a group dimension inside one detector uses shapes or patterns, not SERIES slots, and leaves hollow for caution. SERIES slot 3 (aqua) is now unused by any figure. Shapes are harder to tell apart than hues at a glance, so every dumbbell keeps its legend and labels each dot with its value or carries it in the tooltip.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Non-detector groups in grey and aqua (rejected: two rules, and sentinel-how-early's three lines still need patterns). Leave the figures as they were and say in each caption what the colours mean (rejected: the video shows figures without captions).
<!-- SECTION:ALTERNATIVES:END -->

