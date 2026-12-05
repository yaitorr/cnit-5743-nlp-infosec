---
superseded_by: decision-37
updated_date: '2026-12-05T21:10:34Z'
id: decision-7
title: >-
  Real chat text never reaches test output; the redaction opt-out is for people
  only
date: '2026-11-30T19:03:46Z'
status: superseded
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
field(repr=False) keeps text out of repr, but pytest dataclass diff still prints the fields (reproduced 2026-11-30). The repository is public, and an agent command output reaches an outside service.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
tests/conftest.py, through tests/redaction.py, redacts the comparison diff for Message and Conversation. GROOMING_SHOW_CHAT=1 turns it off for a person in their own terminal; agents never set it. Real-data tests assert counts only. Recorded in AGENTS.md under Data handling.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
A failing comparison on real data shows only that records differ. Assertions that compare text are safe only on synthetic fixtures.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
compare=False on author and text (records with different text would compare equal). A str subclass with a masked repr (pytest string diff bypasses repr).
<!-- SECTION:ALTERNATIVES:END -->

