---
updated_date: '2026-12-09T20:39:05Z'
id: decision-109
title: >-
  The d1 runner writes one atomic file per conversation in TASK-11's record
  format, saves P(yes) and input tokens per prefix, and takes any ordered list
  of conversations
date: '2026-12-09T20:24:04Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-106 starts TASK-13 on the night of 2026-12-09 and lets it run until its target or noon on 2026-12-14; CONDA (TASK-15) follows on the same machine until 2026-12-15. TASK-13 AC #4 requires that a stopped run loses at most the conversation in progress and resumes in TASK-35's order, with realized() checking the result. A note of 2026-12-08 asked to reuse TASK-11's cache format (private_io.write_records, kind, schema and provenance checks) with an append mode instead of a second format. The cache is gzip: a crash mid-append leaves a truncated member that a resume would have to detect and cut off. For a yes/no question d1's answer holds only its P(yes) (prompt.py, answer), and each prefix's result also reports usage.input_tokens, which D1Detector.prefix_answers dropped.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Storage: each finished conversation is written to its own file under results/private/ with private_io.write_records, so the write is atomic (a crash leaves only a .partial file, which is ignored). Every file carries the same header, kind, schema and provenance; a resume refuses a file whose scoring provenance differs from the run's. When the run is over, Track B combines the files into one cache file.
2. Records: per conversation, no text and no authors: id, group, split, label, the metadata TASK-28 needs, and for every prefix 1 to 50 each question's P(yes), the state's tokens as D1Detector counts them before any call (state_tokens), and the tokens d1 reports reading (usage.input_tokens, summed over the questions and counted after d1's own cut). D1Detector exposes both through prefix_results, a change to a public method, reviewed by the architectural reviewer.
3. Scope: the runner takes an ordered list of (group, conversation) pairs, an output folder and its stop conditions (the end of the order, a clock time); a thin PAN-2012 script builds TASK-35's order and calls it, so TASK-15 can run CONDA with its own order and loader.
Chosen by Yai on 2026-12-09, before any d1 result; item 2 corrected the same day, before the decision was committed, after the architectural review showed that usage.input_tokens cannot show a cut on its own.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- One record format for Sentinel and d1 caches; per-conversation files are an intermediate form, combined after the run.
- Resume needs no repair step: the files present are the finished conversations, and realized() checks they are the start of the order.
- state_tokens per prefix shows from the run itself that no state was cut (every value within the limit); input_tokens gives version 4's measured cost against TASK-36's estimate.
- About 15,000 small files under results/private/ during the run.
- TASK-15 reuses the runner for CONDA; it supplies its own order and loader.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- Append to one gzip cache (the 2026-12-08 note): one file throughout, but a resume must detect and truncate a corrupt tail.
- Save P(yes) only: no change to D1Detector, cost tracked by wall-clock in the log instead.
- A PAN-2012-only script: simpler tonight, but CONDA would need a second runner before noon on 2026-12-14.
<!-- SECTION:ALTERNATIVES:END -->

