---
id: TASK-28
title: Check whether first flags land on suspicious messages or early small talk
status: Done
assignee:
  - '@yaitorr'
created_date: '2026-12-07T10:23:23Z'
updated_date: '2026-12-16T04:02:23Z'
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
  - >-
    backlog/decisions/decision-175 -
    TASK-28-leaves-positives-past-the-50-message-cap-out-as-beyond-reach-and-reports-Wilson-intervals-with-distinct-predators-not-a-test-against-chance.md
  - >-
    backlog/decisions/decision-176 -
    TASK-28-counts-author-groups-not-predators-drops-the-restricted-full-split-row-greys-shares-under-MIN_N-and-also-reports-the-share-and-baseline-without-forced-cases.md
  - >-
    backlog/decisions/decision-177 -
    TASK-28-builds-author-groups-over-validation-and-test-together-as-decision-153-does-and-greys-and-intervals-each-share-by-its-own-denominator.md
  - >-
    backlog/decisions/decision-178 -
    TASK-28s-committed-placement-takes-first-marked-lines-from-the-loader-checked-against-each-run-withholds-medians-below-MIN_N-and-leaves-Wilson-intervals-to-the-reader.md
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
- [x] #1 A metric over true positives gives the share first flagged at or after the first labelled suspicious message, beside a chance baseline uniform over the messages the detector can flag, with its limit stated (decision-174), taking labels, first-flag positions, first-suspicious positions, conversation lengths capped where the evaluation caps prefixes, and the detector's earliest possible flag only (no dataset dependency, like TASK-10)
- [x] #2 Positives whose suspicious set is empty or unjudged are counted and reported separately, never dropped
- [x] #3 Tests use hand-computed examples, including flags before, at and after the first suspicious message
- [x] #4 Reported for each detector at the TASK-11 and TASK-13 operating points, with n, as committed aggregates
- [x] #5 Reports coverage and its limits: how many test positives have at least one labelled suspicious line (834 of 3,737 on PAN-2012; train has no message labels), that the share is measured on those only, which were selected by what participants submitted and may differ from the rest, and that the first labelled line marks where judged-suspicious content starts, not where grooming starts, since unlabelled lines are not benign (decision-5)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 If code changed: ruff check and pytest pass
- [x] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [x] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [x] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [x] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Serves the brief's "how early" question: whether early flags come at or after the first message PAN-2012 marks as suspicious, rather than before it (An et al., 2025). Settled with Yai: decision-173 (at-or-after rule), superseded for the baseline by decision-174 (uniform over the messages each detector can flag: from 10 for Sentinel, 1 for d1, and forced cases counted); decision-175, superseded by decision-176 and then decision-177 (author groups built as decision-153 builds them; each share greyed and intervalled by its own denominator; beyond reach left out under the cap; no restricted full-split row; Wilson intervals with distinct author groups and no test against chance; greyed under report.MIN_N; the share and baseline also without forced cases). Revised after the alignment review and the architectural review of the contract (2026-12-15). decision-178: first marked lines from the loader, checked against each run's cached ones; medians withheld below report.MIN_N; Wilson intervals computed by readers from the stored counts.

1. Metric, src/grooming_eval/metrics/placement.py (pure, like TASK-10), written in layers with a checkpoint after each: contract (done), tests, implementation. flag_placement(labels, flagged_at, first_suspicious, lengths, *, earliest_flag, prefix_cap, groups=None) -> FlagPlacement: tp split into unmarked, beyond reach and measured; at or after; forced; expected at or after (exact Fractions, rounded once); groups among the measured; medians over the measured. Properties share, baseline, unforced_share, unforced_baseline. Invariants checked in __post_init__. Every row validated; the 1-based position check shared with latency.py through one helper rather than a copy.
2. Tests, tests/test_placement.py: hand-computed flags before, at and after s; f = 1 and f = 10 with s below, at and above f; unmarked and beyond-reach positives; negatives and misses ignored but validated; the baseline and the unforced pair on small examples; group counting; every ValueError, including a wrong cap; the invariants on construction.
3. Script, scripts/first_flag_placement.py, for three evaluations at the reported points (5% and 1%; full slice primary, the 6+ messages and 2+ authors slice also written): Sentinel on the full test split (prefix_cap None); Sentinel on the subset (cap 50, realized ids checked against realized_ids_sha256); d1 on the subset (cap 50; its records already stop at 50). earliest_flag from detectors.sentinel.DEFAULT_MIN_SIZE_OF_SCORES for Sentinel, 1 for d1; prefix_cap and thresholds read from the committed sweep files; recomputed (tp, fp, fn, tn) asserted equal to the committed rows (tp 1,093 and 427; 738 and 366; 51 and 6); first suspicious messages from the loader, checked against each run's cached ones (decision-178); author groups from uncertainty.author_group_of over each evaluation's validation and test conversations together, as decision-153 (kept in memory). Writes results/first_flag_placement.json with a schema key and a typed reader: counts (readers build report.Rate for the share and the unforced share, with its Wilson interval, decision-178), baseline, forced count, medians (withheld below report.MIN_N measured), author groups, coverage (positives and marked positives per slice), provenance (each committed sweep's SHA-256). Nothing per-conversation is committed.
4. Reader-facing: fill report/report.md's TASK-28 marker, report/video/slides.md's first-flag slide and the notebooks/overview.py section from the committed JSON. Headline: the subset for the Sentinel-d1 comparison, the full split for Sentinel alone. Each share read against its own baseline, never one detector's share against the other's. Each share greyed under report.MIN_N by its own denominator, with its own Wilson interval (decision-177). Say "before the first marked line", not small talk. State the coverage limits (criterion #5), the baseline's limit and Sentinel's floor (decision-174), that the interval assumes independence and how many author groups lie behind it, and one caveat that the 2012 lines were partly chosen by what other systems found while Sentinel leans on lines repeated from its index (decision-139). Inspect the rendered page at desktop and 375 px.
5. Checks: ruff, pytest, scripts/test_envs.py (A and B); quality reviewer on the tests, architectural reviewer on the contract (done, re-check after revision), code reviewer, editorial reviewer before the pull request.
6. Notes: propose in this task's notes, per decision-55, the optional brief edit to An et al.'s reference line ("...whether early flags come at or after the first message PAN-2012 marks as suspicious, rather than before it"), for a team member's approval in the pull request. Record that an agent wrote the code at Yai's direction, and which Definition of Done items stay Yai's to attest.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-07 (from TASK-10's alignment review, agreed with Yai): depends on TASK-11 and TASK-13 for operating points (criterion #4), and criterion #5 states the coverage and selection limits of PAN-2012's problem-2 lines, which cannot define positives (docs/pan2012-structure.md).

2026-12-15 From TASK-13's test read (Claude Code, at Yai's direction): d1, with question set version 4 and the frozen alert rule, catches 51 of 3,220 grooming conversations (1.6%) at 4.0% false alarms at the 5% target on the shared subset, fewer than random flagging would; no ablation beats random. Results: results/d1_pan2012_sweep.json. For this task: at d1's operating points few catches exist (51 at 5%); under independence about 11 of them fall in conversations with a labelled suspicious line, so d1's share is mostly noise and will be greyed.

2026-12-15 Authorship (Claude Code, at Yai's direction): Yai asked the agent to drive this task in layers. The agent wrote the metric (src/grooming_eval/metrics/placement.py), its tests, the script (scripts/first_flag_placement.py), the committed format (src/grooming_eval/placement_results.py), the figure (comparison-first-flag-placement), the results-page section and the report and slide text. Yai set every design choice (decisions 173 to 178) at the checkpoints. The script has no unit test, by Yai's choice; it was verified on the real data, where every recomputed (tp, fp, fn, tn) equalled its committed row and both runs' cached first suspicious messages equalled the loader's. Definition of Done #5 (the owner can explain the decisions without help) is Yai's to attest: Yai attested it on 2026-12-15 and asked the agent to tick the items for them.

2026-12-15 Correction to decision-178's Consequences: it says d1's rows show no medians. That holds only for d1 at the 1% target (3 measured). d1 at 5% measures 21, at least report.MIN_N, so its medians (first flag 5, first marked line 16) are committed and shown. The rule itself (withhold below MIN_N) is unchanged.

2026-12-15 Scope as delivered (Yai, after the contribution check): the results page is the result's home, with the full table. The report keeps two paragraphs and Figure 9; the slide keeps one bullet and one spoken sentence, no chart, as the share read against its own chance qualifies d1's '8 to 12 messages sooner' point. d1 at 1% (3 measured) is left out of the chart and greyed in the table, under decision-177's MIN_N rule. docs/threat-model.md's TASK-28 paragraph no longer says 'small talk' or promises a reading with d1's answers.

2026-12-15 Proposed brief edits (decision-55; publish only after a team member approves them in this task's pull request):
1. Section 'What we'll measure', Early detection, second paragraph. Now: 'An early flag only counts if it's for the right reason. Detectors can fire on harmless opening small talk (An et al., 2025), so we also report how many caught conversations were first flagged at or after the first message PAN-2012 marks as suspicious, and count separately the ones with no such marks.' Contradicted by: the marks cover a quarter of grooming chats and were chosen from what the 2012 systems submitted, so a flag before the first one is not shown to be on small talk; and the share is only meaningful against a chance level that differs by detector. New: 'Detectors can fire on harmless opening small talk (An et al., 2025), so we also report how many caught conversations were first flagged at or after the first message PAN-2012's expert judged suspicious, against a flag placed at random among the messages each detector can flag, and count separately the ones with no such marks. A flag before that message is not shown to be wrong: the marks are incomplete, and grooming may start before them.'
2. Section 'References and why we use them', An et al. (2025), Why. Now ends: 'It's also why we check whether early flags land on suspicious messages rather than small talk.' New: 'It's also why we check whether early flags come at or after the first message PAN-2012 marks as suspicious, rather than before it.'
3. Section 'Where we stand'. Now lists 'the check on whether early flags land on suspicious messages' under Next. New, under Done: 'The check on early flags is done: on the shared sample, both detectors first flag before the first suspicious message more often than a flag placed at random would, so early flags come early, not on the marked content.'
Update line: 'Updated <date>: from the check on early flags, early detection now reads each share against chance and says a flag before the first suspicious message is not shown to be wrong; the An et al. reference and "Where we stand" follow.'

2026-12-15 Brief edits published (decision-55): Yai approved the three proposed brief edits above, recorded on this task's pull request; Claude Code published them to the brief with that wording and the update line dated December 15, 2026.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Added a check of whether each detector's first flag on a caught grooming conversation lands at or after the first line PAN-2012's expert judged suspicious, read against chance: a flag placed at random among the messages the detector can flag (from message 10 for Sentinel, 1 for d1; decisions 173 to 178).

What changed: the metric src/grooming_eval/metrics/placement.py with hand-computed tests; scripts/first_flag_placement.py and the typed committed format src/grooming_eval/placement_results.py; results/first_flag_placement.json (12 aggregate rows, no per-conversation data); the figure comparison-first-flag-placement; the results-page section; the report section and Figure 9 (old Figure 9 is now 10); one bullet and sentence on the comparison slide; the reproduction command in docs/evaluation-subset.md; docs/threat-model.md's TASK-28 paragraph. d1_eval.FirstFlag was removed in favour of the loader as the one source of first marked lines (decision-178).

Result: every share falls below its chance. On the shared subset at 5%, Sentinel 48.6% (151 of 311) against 65.9%, d1 28.6% (6 of 21) against 57.8%; Sentinel on the full split 49.0% (308 of 629) against 71.9%, and at 1% 23.8% (51 of 214), half of those first flags at message 10, its floor. First flags come earlier than chance, so they do not wait for the marked content.

Verification: ruff and pytest pass in environments A and B (2,486 tests); the script recomputed every committed (tp, fp, fn, tn) and matched the runs' cached first suspicious messages to the loader's; the figure and page were inspected at desktop and 375 px. The script has no unit test, by Yai's choice.

Risks and limits: chance ignores each detector's timing beyond its floor; only 834 of 3,737 grooming test conversations have marked lines, chosen from what the 2012 systems submitted; intervals assume independence (101 author groups behind Sentinel's 311, 13 behind d1's 21). Follow-ups: the proposed brief edits in the notes await a team member's approval in the pull request; the task's title still says 'small talk'.
<!-- SECTION:FINAL_SUMMARY:END -->
