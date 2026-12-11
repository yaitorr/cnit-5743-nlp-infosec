---
updated_date: '2026-12-10T11:08:31Z'
id: decision-122
title: >-
  A subset file hashes each group's realized ids, and the two detectors' sweeps
  share one private list of left-out conversations
date: '2026-12-10T10:49:25Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-114 item 5 committed a SHA-256 of each group's scored ids: the realized ids less those d1 could not read or failed on (decisions 110 and 111 on TASK-13's branches). The realized ids are a prefix of a hash order whose salt is public, so anyone holding PAN-2012 can rebuild them from the committed realized count. Hashing that set less k left-out ids then identifies the left-out ids in C(realized, k) tries, trivial for k of 1 or 2. That makes 'd1 failed on conversation X' recoverable from a committed file: a per-conversation attribute, which AGENTS.md keeps in results/private/. Found by TASK-39's code review on 2026-12-10; chosen by Yai the same day, before merge.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
1. GroupCounts holds realized_ids_sha256: ids_sha256 over the group's realized ids, unreadable and failed included. It replaces scored_ids_sha256; the counts (realized, unreadable, failed) are unchanged.
2. subset_sampling also keeps, in memory only, each group's left-out ids (Sampling.left_out). They are never written, play no part in comparing two samplings, and a sampling read back from a file has none.
3. sweep checks identity as the hash of the records plus the group's left-out ids against realized_ids_sha256, after refusing a record that is also left out. A sampling without left-out ids (read from a file) cannot be swept.
4. Sentinel's and d1's comparison sweeps get their left-out ids from the same private d1 run record, so both leave out the same conversations by construction (decisions 110 and 111), not by a committed hash.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
- A committed hash now restates only what the data and the committed realized count already give, so the hash reveals no conversation.
- That guarantee covers the hash only. Subset rows and curves count the scored conversations, so someone holding PAN-2012 can learn how many left-out conversations fall in the flagged slice. Someone who can also rerun the detector could try candidate left-out sets until the rows and curves match (thresholds, tp and fp per rate, flags by message). Accepted by Yai on 2026-12-10: the aim is that nothing committed lets someone without the data infer it, and this needs the data already; running code against the data and referring to it is not the concern.
- A reader can check from committed files that two detectors swept the same realized sample and left out as many conversations per group, but not that they left out the same ones; that rests on the shared private input in item 4.
- Error messages about left-out ids give counts, never ids, since they can reach logs.
- TASK-13 Track B builds d1's sampling with subset_sampling from the same private list TASK-39's Sentinel run reads.
- Replaces the scored-ids hash in decision-114 item 5; the rest of decision-114 stands.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
- Keep the scored-ids hash and accept the risk, recorded in decision-114: one committed number proves both detectors left out the same ids, at the cost of exposing which few failed.
- Write the scored-ids hash to results/private/ only: the committed file would carry no identity check at all.
- Hash with a secret salt: a key to manage and share between runs, for what item 4 gives by construction.
<!-- SECTION:ALTERNATIVES:END -->

