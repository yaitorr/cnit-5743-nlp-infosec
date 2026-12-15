---
id: decision-150
title: >-
  A scored d1 record with no non-empty message is left out of the alert-alone
  check's medians and the age share and counted beside them, and stays in
  thresholds and the sweep as never flagged
date: '2026-12-14T19:51:42Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
On 2026-12-14 the alert-alone check on the stopped PAN-2012 run found 3 of 6,289 validation records scored with no prefix: conversations with no non-empty message (single author, 0 input tokens), which d1 has nothing to answer. The check's medians and q01's age share read each conversation's last prefix, which these records do not have.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Yai chose to leave them out of the medians, the high shares and the age share, and to report their count beside the results (AloneCheck.n_no_messages, AgeShare.n_no_messages). They stay in the thresholds' negatives and in the sweep as conversations that never flag, as evaluation already treats an empty score sequence, so the check's thresholds still match the sweep's.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
The check and the age share run on the stopped run. 3 of 6,289 barely move a median, so the effect is on what the report states, not on the outcome. The sweep's realized counts and the prevalence correction are unchanged.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Count them as P(yes) 0 in the medians: treats no message as answering no, inventing evidence. Leave them out everywhere, including the sweep's realized counts: changes the prevalence correction's inputs for 3 conversations that cannot alert.
<!-- SECTION:ALTERNATIVES:END -->

