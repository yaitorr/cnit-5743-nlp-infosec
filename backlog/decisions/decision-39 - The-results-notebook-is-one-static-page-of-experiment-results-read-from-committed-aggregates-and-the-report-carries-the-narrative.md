---
updated_date: '2026-12-06T21:52:22Z'
id: decision-39
title: >-
  The results notebook is one static page of experiment results read from
  committed aggregates, and the report carries the narrative
date: '2026-12-06T21:32:07Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The final report goes out as a PDF and a slide deck. Yai decided (2026-12-06) that the notebook is the foundation for both and the main way Yai and David check results as experiments land, including seeing curves change when they adjust parameters. notebooks/overview.py was still a placeholder. Adjusting parameters freely needs per-conversation scores, and the published site may read only committed files in results/, where per-conversation output may not go (AGENTS.md; decision-40 sets what may).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
One notebook, notebooks/overview.py, holds experiment results only. The high-level overview, methods and conclusions go in the report.

It reads only committed files in results/. Interactivity comes from precomputed sweeps: an experiment keeps per-conversation scores in results/private/ and commits a table of aggregate metrics over a grid of parameter values (for example the threshold, the latency penalty p and the target false-positive rate). The grid is fixed before the run so that every detector is measured on the same rows and the notebook can compare them. TASK-11 sets the sweep file's format, and TASK-13 and TASK-18 reuse it. Finer statistics, such as ROC or precision-recall curves drawn at the observed scores, may be committed next to a sweep (decision-40).

Every metric in a sweep is committed with n, the number of conversations its value is computed over (its denominator: positives for a detection rate, flagged conversations for precision, the conversations averaged for a mean), and with its numerator where it has one. The notebook greys out and labels any value with n below 10, because a value over so few conversations is mostly noise; 10 is a convention, not a derived cutoff. Values are not blanked in the data file: the reason is statistical, so the file keeps everything and the notebook decides what to show.

The site keeps the static export (marimo export html --no-include-code). TASK-11 chooses how the notebook selects rows of a sweep. marimo UI elements respond only when the notebook runs locally (marimo edit or marimo run), so if they are used the published page says so. Chart-native controls (for example Vega-Lite parameter bindings through Altair) run in the browser and may also work on the static page; that is not yet verified. Each experiment task adds its results to the notebook when it lands, starting with TASK-11.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The notebook rules in AGENTS.md (read only results/, code hidden) are unchanged; decision-40 sets what may be committed to results/. Every figure in the report must be rebuildable from committed files.

A parameter value off the grid needs the sweep re-run; that is cheap from cached scores, while index builds and d1 inference stay batch runs. Which parameters each sweep covers, and what TASK-11 caches (per-prefix scores only, or raw per-message scores too, which would let the Sentinel aggregator be switched in the notebook), is decided in TASK-11.

A sweep over test data makes it easy to pick a threshold for its test performance. Reported numbers come from the fixed protocol (threshold set on train or validation data), and the notebook keeps test-set exploration visibly apart from the reported operating point (TASK-11).
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
WASM export (marimo export html-wasm), so marimo controls work on the public site: more to maintain (every import must run in the browser) for a benefit the authors do not need; Yai chose the static page. Chart-native controls give some public interactivity without it, and stay open to TASK-11.

Commit unordered (score, label) pairs and compute metrics in the notebook: works for threshold metrics, but latency-weighted F1 and early-detection curves need each conversation's first alert position, a per-conversation attribute that may not be committed (decision-40).

A second, private notebook reading results/private/ directly, so any parameter value works: a kind of notebook AGENTS.md does not cover, needing a new rule and two notebooks to keep in step.

A notebook that also carries setup and methods: duplicates the report.

Blank values with n below 10 in the committed file: loses information for no privacy gain, and the value could be recovered from neighbouring cells anyway.
<!-- SECTION:ALTERNATIVES:END -->

