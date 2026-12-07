---
id: decision-37
title: >-
  GROOMING_SHOW_CHAT is one switch, read only through grooming_eval.show_chat,
  and governs every place that withholds chat text by default
date: '2026-12-05T21:10:34Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
Decision-7 made GROOMING_SHOW_CHAT=1 the opt-out from redacting pytest's comparison diff, read in tests/redaction.py. TASK-9 found a second place chat can leak: Sentinel logs every text it scores at DEBUG, and the Sentinel wrapper now raises that logger to INFO. Yai asked that logs stay controllable by an environment variable for inspection, and that GROOMING_SHOW_CHAT work consistently across the application (2026-12-05). field(repr=False) keeps text out of repr, but pytest's dataclass diff still prints the fields; the repository is public, and an agent's command output reaches an outside service.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
Chat text is withheld by default wherever the code could show it: pytest's comparison diff for Message and Conversation (tests/redaction.py) and Sentinel's DEBUG text log (detectors/sentinel.py). GROOMING_SHOW_CHAT=1 turns all of them off, for a person in their own terminal; coding agents never set it. The variable is read only through grooming_eval.show_chat.show_chat() (exactly "1", read at call time), and tests/test_show_chat.py fails if any module in src, tests, scripts or notebooks reads it directly. Real-data tests still assert counts only.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
One rule everywhere, and a new place that hides chat must use show_chat() to honour the opt-out. Message repr and the error messages that report counts or positions instead of text stay unconditional: they are not redaction defaults but the addressing scheme ((conversation id, line)) the project uses to debug without text. A failing comparison on real data shows only that records differ unless the person opts out.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
A second variable for logs only (two switches for one intent). Leaving each reader with its own copy of the rule (the rules could drift).
<!-- SECTION:ALTERNATIVES:END -->

