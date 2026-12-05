---
id: TASK-25
title: Define how strategy signals combine into a conversation-level alert
status: To Do
assignee: []
created_date: '2026-12-05T11:13:40Z'
updated_date: '2026-12-05T11:24:45Z'
labels:
  - d1
  - track-both
milestone: m-1
dependencies:
  - TASK-21
references:
  - docs/grooming-taxonomy.md
type: task
ordinal: 25000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
d1 answers one question at a time, and the taxonomy (docs/grooming-taxonomy.md, TASK-21) gives each strategy form a role: alert-driving, weighted or context-only. No task yet defines the rule that turns those per-question probabilities into one conversation-level score and alert. TASK-13 AC #2 needs the rule fixed before test results are seen, and TASK-17 calibrates whatever the reviewer queue sees, so the rule has to exist first. It came out of the PR 17 review; the open questions are listed in the taxonomy's Open questions section and in the comment on TASK-17. This task designs the rule only. Running d1 stays in TASK-13, calibration in TASK-17, and combining Sentinel with d1 in TASK-18. Either author can take it: the policy side decides what may alert alone and what only counts alongside others, the technical side checks the rule can be computed on each prefix of a conversation.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 A written rule states its inputs (per-question probabilities tagged with strategy ID and form, plus the roles from the taxonomy) and its output (a score per prefix and an alert decision), and says which signals can alert alone and which count only alongside others
- [ ] #2 The rule says whether co-occurrence or order is required (for example a meeting proposal only after a sexualization or secrecy signal) and how the minor precondition on explicit sexualization (GS-04) is supplied, with reasons
- [ ] #3 The rule says whether context-only answers feed the score or only annotate it for the reviewer, and names the ablation (with versus without them) that will test that choice
- [ ] #4 The rule uses only the messages seen so far, so it can be scored on every prefix for TASK-10, and says how weights are set given that PAN-2012 has no strategy labels (set by hand, or fit on train from conversation-level labels)
- [ ] #5 The rule is written and committed before any d1 test result is seen, as TASK-13 AC #2 requires, and reviewed by the author who did not write it
- [ ] #6 The rule's output exposes each strategy's contribution to the combined score on every prefix (so the rule has to be decomposable), so a reviewer sees the combined score and which strategies drove it
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 If code changed: ruff check and pytest pass
- [ ] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [ ] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [ ] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [ ] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->
