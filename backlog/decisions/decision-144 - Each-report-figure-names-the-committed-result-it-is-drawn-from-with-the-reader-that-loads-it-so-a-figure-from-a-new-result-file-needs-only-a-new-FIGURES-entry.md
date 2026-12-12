---
id: decision-144
title: >-
  Each report figure names the committed result it is drawn from, with the
  reader that loads it, so a figure from a new result file needs only a new
  FIGURES entry
date: '2026-12-12T16:35:21Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-102 registers report figures by file name in grooming_eval.figures.FIGURES, and every entry took the sweep: draw(sweep, *, width). TASK-38's two charts draw from results/sentinel_pan2012_breakdown.json, so they could not be registered and stayed on the results page only; d1's results (TASK-13) will bring another file. Yai chose between three options on 2026-12-12.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
A FIGURES entry is a Figure: source (a committed file, relative to the repository root, under results/ and never results/private/), read (the reader for that file) and draw (draws the loaded result at a keyword width, typed by a Draw protocol). scripts/build_figures.py draws every figure from the committed tree and takes no path for the results (its --sweep flag is gone). Each result file's name lives in the module that owns its format (SWEEP_FILE in sentinel_run, BREAKDOWN_FILE in sentinel_breakdown); the page and the scripts import it. Refines decision-102; the rest of it stands.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
TASK-38's sentinel-recall-by-overlap and sentinel-false-alarms-by-author are report figures. A figure from d1's results is one new entry with its own source. A file is read once per figure that uses it, under a megabyte each today. The type parameter documents that read and draw agree; no type checker runs in CI, so the test that draws every registered figure is the check. The page builds its own paths from the same constants rather than from FIGURES.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Every figure takes a bundle of all committed results: smaller change, but every figure then fails when any one file is missing. A second registry for breakdown figures: quickest, but every build loop and test is written twice, and d1 would add a third.
<!-- SECTION:ALTERNATIVES:END -->

