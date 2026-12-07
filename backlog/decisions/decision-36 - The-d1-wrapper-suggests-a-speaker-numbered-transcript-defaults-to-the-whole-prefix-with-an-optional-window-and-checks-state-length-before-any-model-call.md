---
updated_date: '2026-12-05T20:51:18Z'
id: decision-36
title: >-
  The d1 wrapper suggests a speaker-numbered transcript, defaults to the whole
  prefix with an optional window, and checks state length before any model call
date: '2026-12-05T20:48:34Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-9 wraps d1 behind the detector interface. d1 reads one state per prefix, truncates a state longer than its 16,384-position context on the right (in a chat, the newest messages, silently), and its cost without a window grows with the square of conversation length. Measured on synthetic conversations (2026-12-05), d1 judges the state as a whole: one on-topic line among off-topic lines is diluted (0.006). The questions (TASK-12) and the alert rule (TASK-13) are not settled.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Questions, combine rule and render are required arguments with no defaults. transcript() (one line per message, Speaker k: text, speakers numbered by first appearance) is the suggested render: it keeps who said what without passing opaque author ids. window=None (the whole prefix, the context Sentinel aggregates over, decision-34) is the default; a window of the last W messages is optional, and choosing W belongs to TASK-13. max_state_tokens defaults to 16,384 - 1,024 = 15,360: every state is tokenised with d1's own tokenizer before any model call, and a longer one raises.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
No conversation is scored on a silently cut state, and a too-long one fails before model time is spent. A window bounds cost and state length and limits dilution, at the price of giving d1 less context than Sentinel. The length check counts tokens before d1's escaping and assumes questions fit in 1,024 positions (a yes/no question takes under 200).
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
No check (silent truncation of the newest messages). Truncating from the left in the wrapper (keeps the newest messages, but changes what d1 reads without saying so). A stride that scores every k-th prefix (cuts cost but delays flags by up to k - 1 messages). A JSON list or text-only render.
<!-- SECTION:ALTERNATIVES:END -->

