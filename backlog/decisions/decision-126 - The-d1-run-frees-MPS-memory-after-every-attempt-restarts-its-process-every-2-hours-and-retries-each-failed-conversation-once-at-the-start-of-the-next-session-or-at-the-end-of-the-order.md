---
updated_date: '2026-12-10T11:50:23Z'
id: decision-126
title: >-
  The d1 run frees MPS memory after every attempt, restarts its process every 2
  hours, and retries each failed conversation once at the start of the next
  session or at the end of the order
date: '2026-12-10T11:44:23Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-111 retried failed conversations once, at the end of the order. On 2026-12-10 the PAN-2012 run (TASK-13), started at 02:37 UTC, scored its first 676 conversations with no failure. From 06:19 UTC on, 16 to 19 conversations an hour failed all 3 attempts with a RuntimeError from torch, 84 by 11:30 UTC, almost all long ones (median 50 messages against 4 for scored ones), from all three groups. Its rate fell from about 290 to 135 conversations an hour. The process had grown to 44 GB, 42 GB of it GPU memory, on a 32 GB machine, so it was swapping. Three of the failed conversations, sent again in a fresh process through the run's own code, scored on both CPU float32 and MPS float16. At 135 an hour the clock (decision-106) stops the run before the order ends, so decision-111's retry would never run, and long conversations would stay under-covered in every group. Chosen by Yai on 2026-12-10, from these counts and memory figures only; no score was read.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
decision-111 stands, with these changes: 1. After every attempt the runner calls a cleanup hook; the PAN-2012 script passes one that frees MPS's cached memory (torch.mps.empty_cache). 2. The PAN-2012 script runs in sessions of at most 2 hours. A session that ends on its own window, before decision-106's stop, exits with a code that tells the supervisor to start a fresh process, which resumes from the saved records. 3. Each failed conversation still gets exactly one retry, as decision-111 says, but at the start of the next session, in a fresh process, as well as at the end of the order, whichever comes first. The retry is decided by the failure alone, never by a score, and does not count in the 5-in-a-row streak. 4. A session stopped by 5 failures in a row exits with a code of its own. The supervisor starts one fresh process, which retries those conversations first; if that session also stops on 5 in a row, before any session ends normally, the supervisor stops for good with a non-zero exit, for a person to look at. A crash is restarted after a minute, at most 5 times in a row. 5. The cause of the leak is investigated after the run, in its own task, not during it. Everything else in decision-111 stands: 3 attempts, the 5-in-a-row stop, the clock stop reason, and failed conversations treated like unreadable ones in the comparison. Item 4 was added by Yai on 2026-12-10 after the quality review, before the decision was committed.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The 84 conversations failed so far are retried on the next start. A conversation that fails because of the leak is retried in fresh memory within 2 hours. A conversation that genuinely breaks d1 still fails twice, once in order and once on retry, and stays failed. Each restart costs about 10 seconds of model loading, about 2 minutes over the run. Records do not change shape; a retried record's attempts is 4, as before.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Restart every 2 hours without freeing the cache: simplest, but memory still grows within each window. Free the cache without restarting: one line, but nothing caps a leak the cache call does not cover. Keep decision-111's end-of-order retry: the 84 would most likely stay failed, biasing the comparison against long conversations.
<!-- SECTION:ALTERNATIVES:END -->

