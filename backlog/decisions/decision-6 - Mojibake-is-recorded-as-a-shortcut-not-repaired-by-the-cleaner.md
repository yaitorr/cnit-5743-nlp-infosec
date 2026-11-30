---
id: decision-6
title: Mojibake is recorded as a shortcut, not repaired by the cleaner
date: '2026-11-30T19:03:46Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
ftfy flags mojibake in 0 of 204,083 positive messages and in about 0.4% of negative messages (1.85% of train and 1.94% of test negative conversations). Positives and negatives come from different sources, so the artifact may identify the class.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Leave the default cleaner unchanged and do not add ftfy to the project. Hand the finding to TASK-15 with a suggested cleaner ablation: encoding repair only, with quote and normalisation fixes off. scripts/probe_mojibake.py reproduces the counts through uv run --with ftfy.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Detectors may still exploit the artifact, and the analysis will report it. Revisit after the detector runs.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Repair it now (hides the shortcut from the analysis). Adopt ftfy with default settings (it uncurls quotes and normalises Unicode).
<!-- SECTION:ALTERNATIVES:END -->

