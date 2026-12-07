---
updated_date: '2026-12-07T10:32:31Z'
id: decision-49
title: >-
  The detection-rate curve's range is a required argument, never read off the
  data
date: '2026-12-07T10:07:37Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
detection_curve defaulted K to the latest flag in the evaluated set, so Sentinel, d1, the cascade, each threshold and each slice got curves of different lengths, and a run with no flags got a one-point curve. decision-39 requires a sweep grid fixed before the run. Raised by the architectural review; Yai chose 2026-12-07.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
detection_curve(labels, flagged_at, *, max_messages) has no default for max_messages. The caller fixes it in advance, in the sweep grid (TASK-11). flag_rate_by_k already required it.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Every curve in a sweep spans the same range by construction. A flag later than max_messages falls outside the curve, so its last point is then below full-length recall; the docstring says so.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Default to PAN-2012's nominal 150-message cap: convenient, but a dataset fact inside dataset-agnostic metrics, and 68 conversations exceed it, so their late flags would fall off the curve. Keep the data-derived default: ragged curves unless every caller remembers to pass it.
<!-- SECTION:ALTERNATIVES:END -->

