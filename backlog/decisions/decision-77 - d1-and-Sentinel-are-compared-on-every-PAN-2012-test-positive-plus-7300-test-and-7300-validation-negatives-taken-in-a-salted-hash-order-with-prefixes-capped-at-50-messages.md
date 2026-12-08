---
updated_date: '2026-12-08T20:01:18Z'
id: decision-77
title: >-
  d1 and Sentinel are compared on every PAN-2012 test positive plus 7,300 test
  and 7,300 validation negatives taken in a salted hash order, with prefixes
  capped at 50 messages
date: '2026-12-08T16:36:29Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Scoring d1 on every prefix of the PAN-2012 test split would take about 1,760 MPS hours for the 15 questions of question-set version 2 (PR 31), and the d1 window closes on 2026-12-14 (decision-59), with 24 extra hours for CONDA only (TASK-36). Measured 2026-12-08 for TASK-35, with counts only (no text, no ids):

- d1 on MPS float16, synthetic states, all 15 questions in one request: about 0.325 ms per input token per question; batch sizes 4 and 16 are no faster per prefix than 1 (each request already fills the GPU).
- PAN-2012 token counts per stratum with d1's tokenizer: under a 50-message cap, a flagged-slice negative costs about 68 s, any other negative about 2.5 s, and all 3,737 test positives about 36 h.

TASK-11 caches a Sentinel score per test conversation, so Sentinel is reported on the same conversations at no extra cost, and the comparison is paired. Every detector's threshold comes from validation negatives ((decision-72)), so d1 needs validation negatives scored as well. Chosen by Yai on 2026-12-08 from aggregate counts only, before any detector result on PAN-2012 test or validation.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. Groups and targets. Every test positive (3,737); 7,300 test negatives; 7,300 validation negatives from TASK-11's carve-out. Floor: 3,650 negatives in each negative group. Negatives are sampled at one rate inside and outside the flagged slice (decision-56), so full-split rates need no slice weights.
2. Order. Each group is ranked by the first 8 bytes (big-endian) of SHA-256 over the UTF-8 bytes of salt, a NUL byte and the conversation id, ties broken by id. Salts: pan2012-eval-subset-v1/test-positives, pan2012-eval-subset-v1/test-negatives, pan2012-eval-subset-v1/validation-negatives. They were written here before any run and are never redrawn; a new sample needs a new version string and a new decision.
3. Interleaving. One pure function merges the groups: the next conversation comes from the group with the smallest share of its target done, ties in the order listed above. A run that stops early leaves every group at about the same fraction of its target, and each group's done part is the start of its own hash order, so it is a random sample of that group.
4. Stopping. A run stops by clock or budget, never by looking at scores. The reported subset is what finished in that order. Below the floor in either negative group, TASK-36 replans before anything is reported.
5. Cap. Only prefixes 1 to 50 are scored, for d1 on test and validation; the comparison rows apply the same cap to Sentinel. A conversation first flagged after message 50 counts as not flagged in those rows.
6. Batch size. TASK-13 runs d1 with batch size 1: fastest as measured, and free of MPS batch noise (decision-20).
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- Half-widths (normal approximation, 95%) at the target: false-positive rate at 1 / 2.5 / 5 / 10%: plus or minus 0.23 / 0.36 / 0.50 / 0.69 pp on the full split, 0.46 / 0.72 / 1.00 / 1.38 on the slice (about 1,816 negatives); recall plus or minus 1.6 pp at worst on the full split and 2.4 on the slice (1,727 positives). At the floor, 5% FPR is known to plus or minus 0.71 pp. Small cells (the slice at 1%) need Wilson intervals.
- Cost: about 111 MPS hours at the target, 73 at the floor; TASK-36 schedules it.
- Precision, F1, latency-weighted F1 and reviews per 1,000 on the subset must be corrected for prevalence with each group's realized sampling fraction; raw subset precision (about a third positives against 2.4% on test) is never shown unlabelled.
- Membership of a conversation depends on the other ids of its group (the first n of the order), which is safe because PAN-2012 is fixed; the order of any two conversations never changes.
- The cap makes recall mean caught within 50 messages for the comparison; a flag at message 50 earns about 4% of full credit at p = ln(3)/14 (decision-53), so latency-weighted F1 barely moves. Sentinel's full-split results (TASK-11) are uncapped and stay its primary numbers.
- CONDA (TASK-15) can reuse the same order with its own salt and the same 50-message cap (TASK-36).
- The rank formula differs from the validation carve-out's (decision-72 hashes salt and key with no separator and sorts the full hex digest). Yai kept both on 2026-12-08: each is pinned by its decision (this one also by a known-answer test), neither has drawn a sample yet, and changing either after a run would draw a different one.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- The full test split: about 1,760 hours.
- Whole prefixes without a cap: about 263 hours at the same sizes. A window of 20 messages: about 6 days, and d1 forgets early signals.
- Sampling positives at the negatives' rate: keeps prevalence, but recall would be known to only about plus or minus 5 pp, and TASK-28 loses most of the 834 positives with suspicious lines.
- Oversampling slice negatives: tighter slice intervals, but every full-split rate would need weights the metrics do not take (decision-42).
- Per-conversation hash threshold (member if hash below a rate): membership independent of other ids, but sizes are random and a stopped run is not a clean prefix of a fixed order.
- Scoring groups one after another: a run that stops early could leave test scores without a threshold.
<!-- SECTION:ALTERNATIVES:END -->

