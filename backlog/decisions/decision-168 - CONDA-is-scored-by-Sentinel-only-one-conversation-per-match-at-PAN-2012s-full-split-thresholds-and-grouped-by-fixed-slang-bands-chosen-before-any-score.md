---
id: decision-168
title: >-
  CONDA is scored by Sentinel only, one conversation per match, at PAN-2012's
  full-split thresholds, and grouped by fixed slang bands chosen before any
  score
date: '2026-12-15T20:20:15Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-15 measures who each detector wrongly flags, and the brief asks for Dota 2 game chat (CONDA) beside PAN-2012's harmless chats. d1 scored no CONDA conversation before its window closed at 00:00 EST on 2026-12-15, so under decision-106 item 3 d1 is reported on PAN-2012 negatives only and CONDA is Sentinel's alone. decision-118 left CONDA's gate to TASK-15. CONDA (usydnlp/CONDA, commit 3fb90675) was downloaded on 2026-12-15; every choice below was made from counts, ids and column names only, before any Sentinel score on CONDA existed.

Facts behind the choices, from counts: 44,869 utterances in 1,921 matches; CONDA's own train/valid/test files split each match's utterances between them (1,888 matches span files); its conversationId units are short, while whole matches have a median of 18 utterances and 81% have at least 10, the length below which skewness cannot flag; within every match, Id order equals chatTime order and Ids are contiguous; 2,875 same-second groups exist; playerSlot is always an integer, playerId is empty or 0 on 24 rows; the test file has no slot labels.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Loader (src/grooming_eval/data/conda.py, decision-1's protocol). One conversation per match, id the decimal matchId, every conversation negative and served as TEST; TRAIN is served empty, so carve_out and evaluation_split refuse CONDA and no threshold or index is ever built from it. Utterances are joined across all three files and ordered by Id, which is also Message.line; the loader refuses a match whose Id order disagrees with its chatTime order. The author is "<matchId>:<playerSlot>".
2. Slang grouping (AC #3). Conda.slang() counts, per match, labelled words tagged S over all labelled words in the train and valid files, separators excluded, including the one blank row with labels. Bands: low under 10%, middle 10% to under 20%, high 20% and over; a match with fewer than 10 labelled words is 'too few labels'. Sizes, all / 10+ messages: 676/610, 698/613, 408/322, 139/7. Rates are reported over all matches and over matches with 10+ messages, because high-slang matches are shorter (79% reach 10 messages against 90% of low-slang ones).
3. Thresholds. Sentinel is read at its full-split thresholds (decision-75), from results/sentinel_pan2012_sweep.json with sentinel_breakdown.thresholds, at decision-142's three points: clipped skewness at 5% and 1%, unclipped skewness at 5%. The CONDA results record the sweep's sha256. The subset thresholds (decision-78) are not used: they exist to match d1, which has no CONDA rows.
4. Gate (decision-118's open item). The CONDA scores are read only after this decision is accepted; no threshold, band or grouping changes after the first read.
5. Cache. Sentinel's score cache is schema 2 and names its dataset; a reader names the dataset it expects, and schema 1 reads as pan2012. A CONDA cache keeps the index settings and PAN-2012's carve-out counts, which identify the index; drops PAN-2012's leakage counts; and adds CONDA's source (commit, file sha256s) and the number of distinct CONDA texts also on the index.
6. Outputs. Per-match rows go to results/private/. results/sentinel_conda_false_flags.json holds counts only (Wilson intervals computed when read, decision-152) by point, slang band, author count (one, two, three or more), length band and slice, with CONDA's source, the sweep's sha256 and the cache's sha256 in its meta.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- The bias section can say whether Sentinel wrongly flags game chat and whether slang raises the rate, at the thresholds a platform would use; d1's handling of game chat is not measured, and the report says so.
- CONDA and PAN-2012 differ in more than slang: almost every CONDA match has three or more players (1,864 of 1,921), against mostly two-author PAN-2012 negatives, so comparisons across the datasets are made within author-count bands.
- Amends decision-106 item 3 only in its outcome: no d1 CONDA run exists, so 'Sentinel on CONDA and d1 on PAN-2012 negatives only' applies with zero d1 conversations.
- Code that predates the cache's schema 2 refuses new caches; the existing PAN-2012 cache stays valid unchanged.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- CONDA's conversationId as the unit: most units fall below skewness's 10-message floor, so false-flag rates would be near zero by construction.
- Ordering by chatTime with a speaker tie-break: arbitrary on same-second ties, and disagrees with Id order.
- playerId as the author: empty or 0 on 24 rows, 13 slot/account mismatches within a match, and no question needs cross-match identity.
- Slang on Conversation, or a CONDA subclass: widens the shared contract for one dataset.
- Bands at 0/5/15% (221 matches in the low band) or tertiles (cut points chosen by the data); no minimum or 20 words (noisy shares, or 392 matches set aside); crossing slang with length bands (cells under 100).
- The subset thresholds capped at 50 messages: they match d1, which has no CONDA rows, and truncate long matches.
- Only the two reported points: drops the configuration whose false flags moved most from validation to test.
- Keeping PAN-2012's leakage counts in a CONDA cache: they describe other chats.
- A separate cache kind for CONDA instead of a tag and a schema bump: protects only readers that check the kind.
<!-- SECTION:ALTERNATIVES:END -->

