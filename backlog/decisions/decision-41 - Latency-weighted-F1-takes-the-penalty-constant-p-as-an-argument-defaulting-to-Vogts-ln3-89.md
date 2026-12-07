---
id: decision-41
title: >-
  Latency-weighted F1 takes the penalty constant p as an argument, defaulting to
  Vogt's ln(3)/89
date: '2026-12-07T09:57:56Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-10 needs a penalty constant p for latency-weighted F1 (Vogt et al., 2021, Sec. 3.2.2). Vogt sets p so the penalty is 0.5 at message 90, where about 20 grooming messages have been exchanged in the median labelled ChatCoder2 chat (Sec. 5.1), and rejects the median chat length (1,055) as far too late. PAN-2012 has no grooming-phase labels, and half its positives have fewer than 6 non-empty messages. Settled by Yai in the TASK-10 latency penalty options doc, 2026-11-24.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
p is an argument everywhere it is used. The default is DEFAULT_P = ln(3)/89, for comparability with Vogt. p_from_anchor(m) = ln(3)/(m - 1) turns TASK-22's answer to "how many messages in is early" into a p; when that exists, results switch to it and say so.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
On PAN-2012 every flag falls in the flat start of the penalty, so speed barely separates a flag at message 1 from one at message 5. The detection-rate curve carries the earliness story there. Latency is within a segment, not comparable with Vogt's full-chat speed.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Anchor at the median positive length (m = 5): speed would then measure segment length, not earliness. ERDE: extra constants and no comparison with the eSPD papers.
<!-- SECTION:ALTERNATIVES:END -->

