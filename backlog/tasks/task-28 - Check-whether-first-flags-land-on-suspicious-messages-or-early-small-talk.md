---
id: TASK-28
title: Check whether first flags land on suspicious messages or early small talk
status: In Progress
assignee:
  - '@yaitorr'
created_date: '2026-12-07T10:23:23Z'
updated_date: '2026-12-16T00:23:13Z'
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
documentation:
  - >-
    backlog/decisions/decision-173 -
    TASK-28-counts-a-first-flag-as-placed-on-suspicious-content-when-it-lands-at-or-after-the-first-labelled-suspicious-message-and-compares-that-share-with-a-uniform-position-chance-baseline.md
  - >-
    backlog/decisions/decision-174 -
    TASK-28s-chance-baseline-is-uniform-over-the-messages-each-detector-can-flag-from-message-10-for-Sentinel-and-message-1-for-d1-and-the-conversations-whose-first-suspicious-line-comes-before-Sentinel-can-flag-are-counted.md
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
- [ ] #1 A metric over true positives gives the share first flagged at or after the first labelled suspicious message, beside a chance baseline uniform over the messages the detector can flag, with its limit stated (decision-174), taking labels, first-flag positions, first-suspicious positions, conversation lengths capped where the evaluation caps prefixes, and the detector's earliest possible flag only (no dataset dependency, like TASK-10)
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

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Serves the brief's "how early" question: whether early flags come at or after the first message PAN-2012 marks as suspicious, rather than before it (An et al., 2025). Settled with Yai: decision-173 (at-or-after rule), superseded for the baseline by decision-174 (uniform over the messages each detector can flag: from 10 for Sentinel, 1 for d1). Revised after the alignment review (2026-12-15).

1. Metric, src/grooming_eval/metrics/placement.py (pure, like TASK-10): flag_placement(labels, first_flags, first_suspicious, lengths, *, earliest_flag) -> FlagPlacement, a frozen dataclass of counts: true positives; no marked line (criterion #2; on the test split None means no line submitted); beyond reach (s > n under a cap: Q1); measured; at or after; forced (s <= earliest_flag, decision-174 item 3); expected at or after under chance (sum of (n - max(s, f) + 1) / (n - f + 1)); median first flag and median s over the measured. Properties: share and baseline. ValueError for mismatched lengths, a flag past n or before f. Exported from grooming_eval.metrics. No variance field unless Q2 adds it.
2. Tests, tests/test_placement.py: hand-computed flags before, at and after s; f = 1 and f = 10 with s below, at and above f; no-marked-line and beyond-reach positives; negatives and misses ignored; the baseline on a two-conversation example; the validation errors.
3. Uncertainty (Q2): Wilson interval on the share via report.Rate, labelled as assuming independence; the number of distinct predators among the measured true positives, an aggregate, beside it.
4. Script, scripts/first_flag_placement.py, for three evaluations at the reported points (5% and 1%; full slice primary, the 6+ messages and 2+ authors slice also written): Sentinel on the full test split (no cap, f = 10); Sentinel on the subset (prefixes capped at 50, realized ids checked against realized_ids_sha256, f = 10); d1 on the subset (cap 50, f = 1, n = min(length, 50) computed beside d1_eval.FirstFlag, no change to its shape). Thresholds read from the committed sweep files; the recomputed true-positive counts asserted equal to the committed rows (1,093 and 427; 738 and 366; 51 and 6). Full-split Sentinel also restricted to s <= 50 as a sensitivity (Q1). Writes results/first_flag_placement.json: counts, share, Wilson interval, baseline, forced count, medians, distinct predators, coverage (labelled positives of all and of the subset), provenance. A minimum n for showing a share, fixed before reading: below it the share is shown greyed with its n. Nothing per-conversation is committed.
5. Reader-facing: fill report/report.md's TASK-28 marker, report/video/slides.md's first-flag slide and the notebooks/overview.py section from the committed JSON. Headline: the subset for the Sentinel-d1 comparison, the full split for Sentinel alone. Each share read against its own baseline, never one detector's share against the other's. Say "before the first marked line", not small talk. State the coverage limits (criterion #5), the baseline's limit and Sentinel's floor (decision-174), and one caveat that the 2012 lines were partly chosen by what other systems found while Sentinel leans on lines repeated from its index (decision-139). Inspect the rendered page at desktop and 375 px.
6. Checks: ruff, pytest, scripts/test_envs.py (A and B); quality reviewer on the tests, architectural reviewer on the new metric signature, code reviewer, editorial reviewer before the pull request.
7. Notes: propose in this task's notes, per decision-55, the optional brief edit to An et al.'s reference line ("...whether early flags come at or after the first message PAN-2012 marks as suspicious, rather than before it"), for a team member's approval in the pull request.

Open questions for Yai (recommendations in steps 3 and 4):
Q1. Positives whose first marked line is past message 50 under the cap: counted separately as beyond reach, plus full-split Sentinel restricted to s <= 50 so all three evaluations share one definition?
Q2. Wilson interval labelled as assuming independence plus the count of distinct predators, and no z test against chance?
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-07 (from TASK-10's alignment review, agreed with Yai): depends on TASK-11 and TASK-13 for operating points (criterion #4), and criterion #5 states the coverage and selection limits of PAN-2012's problem-2 lines, which cannot define positives (docs/pan2012-structure.md).

2026-12-15 From TASK-13's test read (Claude Code, at Yai's direction): d1, with question set version 4 and the frozen alert rule, catches 51 of 3,220 grooming conversations (1.6%) at 4.0% false alarms at the 5% target on the shared subset, fewer than random flagging would; no ablation beats random. Results: results/d1_pan2012_sweep.json. For this task: at d1's operating points few catches exist (51 at 5%); under independence about 11 of them fall in conversations with a labelled suspicious line, so d1's share is mostly noise and will be greyed.
<!-- SECTION:NOTES:END -->
