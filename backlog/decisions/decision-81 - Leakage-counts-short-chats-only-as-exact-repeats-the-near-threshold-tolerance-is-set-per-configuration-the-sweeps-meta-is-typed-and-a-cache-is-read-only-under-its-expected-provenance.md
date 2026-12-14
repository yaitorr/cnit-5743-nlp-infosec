---
id: decision-81
title: >-
  Leakage counts short chats only as exact repeats, the near-threshold tolerance
  is set per configuration, the sweep's meta is typed, and a cache is read only
  under its expected provenance
date: '2026-12-08T20:23:55Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-11's layer-3 code and architectural reviews (2026-12-08) raised seven points; Yai agreed to all seven recommendations the same day. (1) Counting index chats that match a test chat but are too short to drop (decision-73's 'counted by length') was nearly all of the leakage check's cost: on synthetic data at PAN-2012's size about 55 s and some 2e8 pairs held in memory, because a one-line chat sits inside thousands of others, and the count says little. (2) near_tolerance (10 x noise_floor, decision-35) was a field of the shared Grid, in Sentinel's log-ratio units, though d1 and the cascade use the same grid. (3) A sweep row holds one threshold; TASK-18's cascade has two. (4) Slices are a closed mapping over ScoredConversation fields; TASK-15's groupings need more. (5) The sweep's meta was a free-form mapping guarded only by an id-like key blocklist. (6) A cache scored under another carve-out or encoder was read silently. (7) has_multiple_authors counts a blank author as one; carve_out treats a blank author as unknown.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
(1) An index-side chat shorter than min_length is only looked up for an exact repeat of a test chat, counted as n_short_equal (replacing n_below_min_length); one merely inside a longer chat is neither dropped nor counted. Drops are unchanged. Amends decision-73. (2) near_tolerance is a keyword argument of sweep, in the configuration's score units, and every SweepRow records it; it leaves Grid. Amends decision-76's grid note. (3) The cascade's row key is designed in TASK-18, which bumps SWEEP_SCHEMA. (4) Slices for TASK-15's groupings are designed in TASK-15. (5) SweepFile.meta is a SweepMeta: dataset, pins and settings (one str, int or float per key, no id-like key), CarveOutCounts, LeakageCounts or None, and the reported operating points. (6) read_cache takes a required expect mapping and raises if the provenance differs on any expected key; the run passes at least the carve-out salt and share, the encoder revision and top_k. (7) PAN-2012 has no blank authors (0 of 2,952,959 messages, counted 2026-12-08), so the two rules agree there; noted in carve_out's docstring, to check on any other dataset.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The leakage check runs in about a second on synthetic PAN-sized data. A short verbatim repeat across the split is still visible; short containment is not reported. The tolerance travels with each row, so d1 and the cascade set their own. Nothing but counts and scalars can reach the committed sweep's meta, a stronger guarantee than a key blocklist. A stale cache fails loudly instead of mixing carve-outs. TASK-15 and TASK-18 own their format changes; read_sweep refuses unknown schemas until they add an upgrade.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
(1) Keep the full short-match count: costly, little information. Drop the count entirely: loses the cheap exact-repeat signal. (2) One tolerance per grid: wrong units for every detector but Sentinel. (3, 4) Design the cascade key and TASK-15 slices now: no data yet to design them on. (5) Keep the blocklist: a list of ids under an innocent key passes. (6) Warn instead of raising: a mixed carve-out is a wrong result, not a style issue. (7) Change has_multiple_authors now: TASK-10's code, and no effect on PAN-2012.
<!-- SECTION:ALTERNATIVES:END -->

