---
id: TASK-11
title: Run Sentinel on PAN-2012
status: To Do
assignee: []
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-05T21:18:13Z'
labels:
  - sentinel
  - experiment
  - track-tech
milestone: m-1
dependencies:
  - TASK-9
  - TASK-10
  - TASK-5
type: task
ordinal: 11000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
First early-detection results for index matching. The default aggregator has a 10-message floor, so a floor-free sensitivity run keeps a latency gap against d1 from being blamed on that artifact.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Index built from the train split only, with no test conversation or near-duplicate in it
- [ ] #2 Default skewness run and top_k_mean (k=3) sensitivity run reported separately
- [ ] #3 Operating threshold set at a fixed low false-positive rate using train or validation data only
- [ ] #4 Aggregate results committed under results/; per-conversation scores only under results/private/
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-05 (agent, at Yai's direction, from TASK-7): choose the operating threshold on Sentinel's unclamped scores (min_score_to_consider=-inf). Sentinel zeroes every score below 0.1, so a threshold below 0.1 cannot be expressed on the returned scores, and Spike B gates 1a, 1b, 2 and 3 are defined on unclamped scores (decision-22, docs/spike-b-tolerances.md).

Correction (2026-12-05, agent, at Yai's direction, from TASK-7): the note above that the operating threshold is chosen on unclamped scores is withdrawn. Which score the threshold is chosen on is open and belongs to this task: Sentinel zeroes every score whose log ratio is at most zero and every score below 0.1, so a threshold below 0.1 cannot be expressed on the returned scores. Spike B gates 2 and 3 compare flag decisions at that threshold, so it has to be settled before TASK-8 evaluates them (docs/spike-b-tolerances.md, Open items; decision-24).

2026-12-05 (agent, at Yai's direction, from TASK-8): the operating threshold is still chosen on environment A (A is TASK-26's reference, decision-32); day-to-day work is in B, and code must pass in both (scripts/test_envs.py).

2026-12-05 (agent, at Yai's direction, from TASK-9): points for the run that the harness leaves to this task; acceptance criteria unchanged.
- Save the expensive step, not only the flags: SentinelDetector.message_scores (each message's score before aggregation), so skewness, top_k_mean and any threshold can be recomputed without encoding again (prefix_aggregates). Per-conversation results go under results/private/.
- Give the results file a run header: environment (A or B), encoder revision, Sentinel options (top_k, min_score_to_consider, similarity_formula), aggregator, batching, date. Make the run resumable by conversation id, since score_conversations streams one conversation at a time.
- Batch noise: a message's score moves with the batch it is encoded in (up to 2.3e-7 measured; the look-ahead check tolerates 4.38e-6, decision-35). If encoding is ever batched across conversations, record that in the header, and count the flags that land within 4.38e-6 of the threshold.
- Leak: train conversations scored against an index built from train score too high (their own messages are in it). Choose the threshold on validation conversations held out of the index; ScoredConversation carries split so this can be checked. The wrapper does not pass Sentinel's prevent_exact_match; decide whether this run needs it.
- The same pre-flight applies to TASK-13: D1Detector refuses a state over max_state_tokens before any model call, per conversation, so count tokens over the whole dataset before a long run starts.
<!-- SECTION:NOTES:END -->
