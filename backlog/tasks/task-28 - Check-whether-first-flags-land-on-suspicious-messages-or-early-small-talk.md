---
id: TASK-28
title: Check whether first flags land on suspicious messages or early small talk
status: In Progress
assignee:
  - '@yaitorr'
created_date: '2026-12-07T10:23:23Z'
updated_date: '2026-12-16T00:10:06Z'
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
- [ ] #1 A metric over true positives gives the share first flagged at or after the first labelled suspicious message, beside a uniform-position chance baseline with its limit stated (decision-173), taking labels, first-flag positions, first-suspicious positions and conversation lengths capped where the evaluation caps prefixes only (no dataset dependency, like TASK-10)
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
Serves the brief's "how early" question: whether early flags come from suspicious content or from opening small talk (An et al., 2025). Settled with Yai: decision-173 (at-or-after rule, uniform-position chance baseline).

1. Metric, src/grooming_eval/metrics/placement.py (pure, like TASK-10): flag_placement(labels, first_flags, first_suspicious, lengths) -> FlagPlacement, a frozen dataclass of counts only: true positives; unlabelled (suspicious set empty or unjudged, criterion #2); beyond reach (first suspicious message past the messages read, possible only under a cap: OPEN QUESTION Q1); measured; at or after; expected at or after under chance (sum of (n - s + 1) / n) and its variance (sum of p(1 - p)). Properties: share and baseline. Validation errors for mismatched lengths and flags past the conversation's length. Exported from grooming_eval.metrics.
2. Tests, tests/test_placement.py: hand-computed examples with flags before, at and after the first suspicious message, unlabelled and beyond-reach positives, negatives and misses ignored, the baseline on a two-conversation example, and the validation errors.
3. Uncertainty (OPEN QUESTION Q2): Wilson interval on the share via report.Rate, and a one-number check against chance, z = (k - sum p) / sqrt(sum p(1 - p)) (normal approximation to the Poisson-binomial count under chance), treating conversations as independent, the caveat TASK-37 states.
4. Script, scripts/first_flag_placement.py: for Sentinel on the full test split (no cap), Sentinel on the shared subset (cap 50) and d1 on the subset (cap 50), at the reported operating points (5% and 1%, full slice), read thresholds from the committed sweep files, compute first flags from the private run records (sentinel_run.scored and harness.first_flag; d1_eval.first_flags), and write results/first_flag_placement.json: counts, share, baseline, z, coverage per evaluation (labelled positives of all and of the subset), provenance. No per-conversation output is committed.
5. Reader-facing: fill report/report.md's TASK-28 marker, report/video/slides.md's first-flag slide, and the notebooks/overview.py section (callout to a table read from the committed JSON); state the coverage limits (criterion #5) and the baseline's limit (decision-173); inspect the rendered page at desktop and 375 px.
6. Checks: ruff, pytest, scripts/test_envs.py (environments A and B); quality reviewer on the tests, architectural reviewer on the new metric signature, code reviewer, editorial reviewer before the pull request.

Open questions for Yai:
Q1. Under the 50-message cap, a positive whose first suspicious line is past message 50 can only be flagged before it. Report these separately as beyond reach (recommended) or count them as flagged before?
Q2. Add the z check against chance beside the Wilson interval (recommended), or the interval only?
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-07 (from TASK-10's alignment review, agreed with Yai): depends on TASK-11 and TASK-13 for operating points (criterion #4), and criterion #5 states the coverage and selection limits of PAN-2012's problem-2 lines, which cannot define positives (docs/pan2012-structure.md).

2026-12-15 From TASK-13's test read (Claude Code, at Yai's direction): d1, with question set version 4 and the frozen alert rule, catches 51 of 3,220 grooming conversations (1.6%) at 4.0% false alarms at the 5% target on the shared subset, fewer than random flagging would; no ablation beats random. Results: results/d1_pan2012_sweep.json. For this task: at d1's operating points few catches exist (51 at 5%); under independence about 11 of them fall in conversations with a labelled suspicious line, so d1's share is mostly noise and will be greyed.
<!-- SECTION:NOTES:END -->
