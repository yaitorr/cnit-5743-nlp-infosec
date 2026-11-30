---
id: decision-3
title: >-
  Position is counted in non-empty messages; the loader drops blanks and keeps
  the source line
date: '2026-11-30T19:03:45Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
TASK-2 chose non-empty messages as the position unit: 6,453 test messages are blank and 27 test conversations have none. Troubleshooting must still be able to reach the raw data (owner requirement, 2026-11-30).
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The loader drops messages that are blank after cleaning and numbers the rest 1..n in Message.index. Message.line keeps the source line, so (conversation id, line) addresses the raw XML, and a gap in a conversation lines may be a dropped blank. Conversations with no message are kept, because the VTPAN-style conditions are flags and not deletions. Message itself enforces the blank rule.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Metrics need no blank handling and flags count kept messages. An empty positive can never be flagged; TASK-10 decides how to count it. Raw text is not stored beside cleaned text.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep blanks and make every consumer skip them. Renumber and discard the source line.
<!-- SECTION:ALTERNATIVES:END -->

