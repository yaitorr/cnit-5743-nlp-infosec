---
id: TASK-14
title: Obtain ChatCoder2 and build PANC
status: To Do
assignee: []
created_date: '2026-11-18T11:01:00Z'
updated_date: '2026-12-11T10:09:17Z'
labels:
  - data
  - track-tech
milestone: m-1
dependencies:
  - TASK-3
references:
  - https://gitlab.com/early-sexual-predator-detection/eSPD-datasets
priority: low
type: task
ordinal: 14000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
PANC (Vogt et al., 2021) keeps grooming chats at full length, which measuring how far in requires. ChatCoder2 is shared only on request and a request email is pending with the data owner. Building PANC uses the published eSPD-datasets scripts. External dependency: it may arrive late, and PAN-2012 results must not wait for it.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Access to ChatCoder2 granted and recorded (date, contact) in data/README.md
- [ ] #2 PANC built with the published scripts and its checksum recorded
- [ ] #3 PANC loads through the loader interface with no harness changes
- [ ] #4 Data stays local and tests/test_repo_hygiene.py passes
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
2026-12-07: decision-47 assumes PANC will not be obtained, so PAN-2012 is the evaluation dataset and no task waits on this one. It stays open in case ChatCoder2 access arrives; whether to archive it is Yai's call.

2026-12-11 (Claude Code, at Yai's direction): archived without doing. ChatCoder2 never arrived and decision-47 makes PAN-2012 the evaluation dataset; the brief's ground rules now say PANC is not used.
<!-- SECTION:NOTES:END -->
