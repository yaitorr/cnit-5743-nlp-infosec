---
updated_date: '2026-12-09T16:10:09Z'
id: decision-101
title: >-
  A sweep file is read by cell through SweepFile.row and SweepFile.curve, and
  refuses a repeated or off-grid cell when built or read
date: '2026-12-09T16:03:45Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The results notebook looked rows and curves up with its own helpers, and TASK-13 (d1), TASK-18 (the cascade) and the notebook's comparison sections will read sweep files the same way. Nothing checked that a file holds each cell once: a lookup could take one of two copies, and a loop over the rows would count a repeated cell twice. The notebook also carried its own copies of numbers defined elsewhere: message 15 (decision-53) and Sentinel's 10-message skewness minimum.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
- `SweepFile.row(configuration, *, max_fpr, p_anchor, slice_)` and `SweepFile.curve(configuration, *, max_fpr, slice_)` return one cell, matched by exact value, and raise `LookupError` when the file does not hold it.
- `SweepFile` refuses (`ValueError`) a row or curve repeated for one cell, or one outside its grid, when it is built (`sweep_all`, `dataclasses.replace`) or read (`read_sweep`). The file format and schema do not change.
- Reports take shared numbers from source: `EARLY_ANCHOR = 15` in `grooming_eval.evaluation` (`GRID` is built from it), `DEFAULT_MIN_SIZE_OF_SCORES = 10` in `grooming_eval.detectors.sentinel` (pinned by a test to Sentinel's own skewness default), and `CLIPPED_TOP3_MEAN` beside `CLIPPED_SKEWNESS` in `grooming_eval.sentinel_run`.

Chosen by Yai Torres (TASK-11 assignee) on 2026-12-09, on reviewers' recommendations; implemented by Claude Code at Yai's direction.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- Every sweep reader shares one lookup and one guarantee; a loop over rows never counts a cell twice.
- A grid meant for the results page keeps `EARLY_ANCHOR` among its anchors, since the page reads early catches there; a test fails if the committed Sentinel sweep lacks it or the configurations the page names.
- The results page imports `CLIPPED_TOP3_MEAN` from the run module (Yai, 2026-12-09: kept simple); a test keeps that module free of Sentinel and torch at import, so the site still builds without them. Revisit when TASK-13 adds d1's sensitivity points, since the page would then need the same for two detectors.
- A file may still hold only part of its grid (rows without curves, for example); whether to refuse that is open.
- A later grouping dimension (such as the full test split vs an evaluation subset, decision-79) joins the cell key in one place.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- Keep the lookups in the notebook: each later reader would write its own.
- Check uniqueness only at lookup time: loops over rows stay unprotected.
- Build a dict index at construction: faster lookups, but extra state on a frozen, slotted class; a linear scan over 64 rows is enough.
- Record the sensitivity configuration in the sweep metadata instead of importing it: the file would describe itself and the page would import no run module, but it needs a schema change, and the field would have to say the sensitivity table was labelled after the results were seen (decision-76's reported points were named before). Not taken for now.
<!-- SECTION:ALTERNATIVES:END -->

