---
id: decision-133
title: >-
  Sentinel as we run it reads each message's text once and keeps one score per
  message, while d1 re-reads the conversation's text on every call; TASK-29
  states this from the code, with no task to measure it
date: '2026-12-11T10:46:15Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
decision-132 said both detectors need the conversation so far, so input was not a difference between them. TASK-29's second alignment review found that wrong in privacy terms, and the code confirms it: our Sentinel wrapper scores each message on its own (a score depends only on that message's embedding; detectors/sentinel.py scores_by_text) and aggregates prefixes over the stored scores (prefix_aggregates; decision-34). d1 takes the transcript as its state on every call, by default the whole prefix (decision-36).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
State the input difference qualitatively in docs/index-retention.md: to keep scoring a live conversation, Sentinel needs each new message's text once and can keep numbers for the rest, while d1 must hold the conversation's text so far for as long as it scores it. No task measures the buffer, as decision-132 decided, because the difference is in kind, not size. The proposed brief edit for d1's privacy angle keeps the brief's point and adds the contrast.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Neither design is simply more private: Sentinel keeps a standing store of past messages but reads live chat once; d1 keeps nothing but holds live text while it scores. TASK-24 can weigh both. The comparison's cap of 50 messages limits d1's held text in our runs.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep decision-132's framing that both need the same input. Rejected: it describes what a prefix contains, not what must be held as text. Measure messages and tokens held per conversation. Not needed to make the point, and the final week has higher-priority work.
<!-- SECTION:ALTERNATIVES:END -->

