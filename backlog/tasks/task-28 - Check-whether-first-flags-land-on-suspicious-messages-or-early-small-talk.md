---
id: TASK-28
title: Check whether first flags land on suspicious messages or early small talk
status: In Progress
assignee:
  - '@yaitorr'
created_date: '2026-12-07T10:23:23Z'
updated_date: '2026-12-15T23:48:09Z'
labels:
  - metrics
  - track-tech
milestone: m-1
dependencies:
  - TASK-10
  - TASK-11
  - TASK-13
references:
  - https://doi.org/10.18653/v1/2025.naacl-long.241
priority: high
type: feature
ordinal: 27000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The project brief asks whether detectors flag on grooming or approach turns rather than early small talk (An et al., 2025). Latency-weighted F1 and the detection-rate curve (TASK-10) reward any early flag on a positive conversation, so a lucky flag on harmless opening messages counts as early detection. An et al. found that detectors trained on whole-chat labels raise early alarms on exactly that kind of small talk.

PAN-2012 marks predators' suspicious lines, which the loader keeps as Conversation.suspicious: a set of message indices, or None when the conversation was not judged (decision-5). ChatCoder2's phase labels are not expected (decision-47), so the suspicious set is the only message-level signal. Found while planning TASK-10 against the brief (decision-38); no other task covers it. Reporting at operating points needs TASK-11 (Sentinel) and TASK-13 (d1) results.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 A metric over true positives gives the share first flagged at or after the first labelled suspicious message, taking labels, first-flag positions and first-suspicious positions only (no dataset dependency, like TASK-10)
- [ ] #2 Positives whose suspicious set is empty or unjudged are counted and reported separately, never dropped
- [ ] #3 Tests use hand-computed examples, including flags before, at and after the first suspicious message
- [ ] #4 Reported for each detector at the TASK-11 and TASK-13 operating points, with n, as committed aggregates
- [ ] #5 Reports coverage and its limits: how many test positives have at least one labelled suspicious line (834 of 3,737 on PAN-2012; train has no message labels), that the share is measured on those only, which were selected by what participants submitted and may differ from the rest, and that the first labelled line marks where judged-suspicious content starts, not where grooming starts, since unlabelled lines are not benign (decision-5)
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
2026-12-07 (from TASK-10's alignment review, agreed with Yai): depends on TASK-11 and TASK-13 for operating points (criterion #4), and criterion #5 states the coverage and selection limits of PAN-2012's problem-2 lines, which cannot define positives (docs/pan2012-structure.md).

2026-12-15 From TASK-13's test read (Claude Code, at Yai's direction): d1, with question set version 4 and the frozen alert rule, catches 51 of 3,220 grooming conversations (1.6%) at 4.0% false alarms at the 5% target on the shared subset, fewer than random flagging would; no ablation beats random. Results: results/d1_pan2012_sweep.json. For this task: at d1's operating points few catches exist (51 at 5%); under independence about 11 of them fall in conversations with a labelled suspicious line, so d1's share is mostly noise and will be greyed.
<!-- SECTION:NOTES:END -->
