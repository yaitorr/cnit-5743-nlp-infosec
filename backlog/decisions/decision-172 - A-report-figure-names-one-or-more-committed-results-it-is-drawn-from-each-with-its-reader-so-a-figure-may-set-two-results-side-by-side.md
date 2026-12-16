---
superseded_by: decision-182
updated_date: '2026-12-16T11:49:43Z'
id: decision-172
title: >-
  A report figure names one or more committed results it is drawn from, each
  with its reader, so a figure may set two results side by side
date: '2026-12-15T22:25:12Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-144 gave each FIGURES entry one source file and one reader. TASK-15's headline chart compares CONDA's false flags with PAN-2012's harmless group chats by length, so it reads two committed files (results/sentinel_conda_false_flags.json and results/sentinel_pan2012_breakdown.json) and could not be registered: it was on the results page only, with no SVG, PNG or spec under the site's figures/. On 2026-12-15 Yai chose between allowing several sources, registering only the one-file slang chart, and keeping both charts page-only, and chose several sources.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
A Figure names sources, a non-empty tuple of Source (a committed file under results/, relative to the repository root, and the reader that loads it), and draw, which takes the loaded results in the sources' order at a keyword width. Shared sources are module constants (SWEEP, BREAKDOWN, UNCERTAINTY, QUESTION_SHARE, CONDA_FALSE_FLAGS), so a one-file figure reads Figure(sources=(SWEEP,), draw=how_early). Every source must be a committed, non-private file, as before. Refines decision-144; the rest of it stands.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
TASK-15's two charts are registered as sentinel-conda-beside-pan2012 and sentinel-conda-by-slang, so the Pages workflow renders them under figures/ after a merge to main, and report/README.md links them. The seven existing figures' committed specs are unchanged. draw is typed as any callable returning a chart. Sources reach it by position, so the test that draws every figure catches a wrong number or type of results but not two same-typed sources swapped (for example two sweep files). That sources are committed and not private is checked by a test, not by Source itself. Yai kept sources by position for now (2026-12-15); revisit when a figure needs two results of one type, such as d1's lines beside Sentinel's on sentinel-how-early. The diagram registry (grooming_eval.diagrams.Diagram) keeps its own shape, plain source paths and one reader that loads them all, and may name no source; Yai chose to note the difference rather than align it in TASK-15.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Register only the slang chart (one file) and keep the comparison page-only: the headline comparison would have no figure file for the report or slides. Have one reader quietly load a second file next to its source: hides a dependency the registry exists to name. Commit a combined result file for the chart: duplicates counts already committed in two files.
<!-- SECTION:ALTERNATIVES:END -->

