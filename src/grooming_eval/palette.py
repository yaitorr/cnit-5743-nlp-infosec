"""The colours the report's figures and diagrams share, so both read as one set.

``SERIES`` are the results page's validated categorical slots, in fixed order: Sentinel is slot 1
and d1 slot 2 wherever either appears, and a series colour names a detector and nothing else
(decision-187); slot 3 is kept validated but no figure uses it. Orange and aqua sit under 3:1
contrast on white, so a series is never named by colour alone: a chart has a legend (and the page
a table of the same numbers), and a diagram writes the detector's name in ink beside its colour.

The rest are recessive: text, secondary text, grid lines, reference lines and shaded bands, then
the diagrams' surfaces, box fill, box border and arrows.
"""

SERIES = ("#257de0", "#f47230", "#00b894")
INK, MUTED, GRID, REFERENCE, BAND = "#191919", "#666666", "#e7e7e7", "#b8b8b8", "#ececec"
SURFACE, PLANE, BORDER, ARROW = "#ffffff", "#f9f9f9", "#d9d9d9", "#8a8a8a"
