---
id: TASK-23
title: Interpret false-positive patterns on benign chat
status: Done
assignee:
  - '@dbmn2212'
created_date: '2026-11-24T10:36:00Z'
updated_date: '2026-12-16T19:34:44Z'
labels:
  - track-policy
  - bias
milestone: m-2
dependencies:
  - TASK-15
priority: high
type: task
ordinal: 23000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
TASK-15 produces false-positive rates; this task asks what they mean. Which harmless conversations trip each detector, who is affected, and what a wrong flag costs a person and a platform. Aggregate results only; no raw chat text.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Written interpretation of which kinds of benign chat are flagged, drawn from aggregate results only: Sentinel on PAN-2012 and CONDA, d1 on PAN-2012 only (decision-171)
- [x] #2 Harm of a false flag described for the people involved and for the platform, keeping a cleared flag apart from a wrong report; the consensual-adult hard case in PAN-2012 described, not measured (TASK-47 closed unrun, decision-180)
- [x] #3 Limits of the evidence stated (dataset differences, operating threshold chosen)
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Add to the report's Bias section (no rewrite of the existing rate paragraphs): a 'What a false flag costs' block keeping flagged-then-cleared apart from wrongly reported (decisions 90, 91, 92, 95), the consensual-adult case described but not measured (TASK-47, decision-180), and the platform's cost; two missing caveats (clipped setting, CONDA at PAN-2012 thresholds, decision-168). Slide 7: David's ~45-word line. Backlog: reword AC #1/#2 to what was measured if David agrees; propose a brief edit in these notes. Plan alignment-reviewed 2026-12-16; drafted by Claude Code at David's direction.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-07 (David, in the review of PR #30): raised to High. Who is wrongly flagged is one of the brief's three questions, and the bias section needs what TASK-15's rates mean for the people flagged, not only the rates.

2026-12-15, hand-off from TASK-15 (written by Claude Code at Yai's direction). What TASK-15 measured, all at Sentinel's preferred setting (clipped skewness, 5% target) unless stated, aggregates only:
- Game chat (CONDA, 1,921 Dota 2 matches, one conversation each): flagged more than PAN-2012's harmless chats with three or more authors at the same length: 5.2% (4.2-6.5) against 3.6% (3.2-4.0) at 10-49 messages, 18.8% (13.5-25.5) against 12.3% (11.5-13.2) at 50+. Pooled over lengths they look alike only because PAN-2012's group chats run longer. The 1% target agrees; unclipped skewness flags game chat far less.
- Two people talking at length: PAN-2012's two-author harmless chats are flagged about three times as often as group chats in each length band (11.1% against 3.6% at 10-49 messages). A long one-to-one chat is also the shape grooming takes.
- Slang: the slang-heaviest matches are flagged least at the clipped settings (2.5% against 7.6%); without the clip it reverses among matches of 10+ messages. Slang is not crossed with length.
- Newcomers (TASK-38): long harmless chats by authors absent from Sentinel's index side are flagged about three times as often as those by authors present there.
- d1 against Sentinel on PAN-2012's comparison subset: TASK-37's paired test (results/pan2012_comparison_uncertainty.json).
Where: results/sentinel_conda_false_flags.json and results/sentinel_pan2012_breakdown.json (schema 2, author_count), read with grooming_eval.sentinel_conda.read_false_flags and grooming_eval.sentinel_breakdown.read_breakdown; the results page's 'False positives on harmless chat' section; figures sentinel-conda-beside-pan2012 and sentinel-conda-by-slang; report/report.md, 'Bias and Subjectivity: Who Is Wrongly Flagged'. Decisions 168, 169, 171.
Not measured (decision-171): d1 on game chat, and whether d1's game exclusions (q02, q08, q12, q14) avoid false alarms there; the consensual-adult hard case, now TASK-47 (Low). So AC #1 ('each detector') can cover d1 only on PAN-2012, and AC #2's consensual-adult case can be described but not measured. Whoever takes this task decides whether to reword those criteria; this note changes none of them.
Caveats for the interpretation: CONDA's players are of unknown age, so game chat here is not children's chat; the rates are per conversation, not per person; Wilson intervals treat conversations as independent and are too narrow where one author's chats are flagged together (TASK-37 found 2.5 times the variance on the subset's longer slice). An earlier TASK-15 note set CONDA's 1%-target counts against PAN-2012's 5%-target rates and called game chat flagged 'about as often'; that was wrong and is corrected above.

2026-12-16 (David, via decision card): ACs #1 and #2 reworded to what could be measured (decision-171, decision-180); AC #3 unchanged. Report: 'What a false flag costs' added to the Bias section (Yai's rate paragraphs unchanged); slide 7: David's line. Plan alignment-reviewed and diff editorial-reviewed; text drafted by Claude Code at David's direction. DoD #1 (owner can explain without help) is David's to attest.

Proposed brief edit (decision-55; published only after a team member approves it in the pull request that carries this task):
- Section: Where we stand.
- Now: after decision-171, 'what they mean for the people flagged' is listed under next.
- Contradicted by: TASK-23 now interprets the rates in the report ('What a false flag costs').
- New: move it to done as 'What the false alarms mean for the people flagged: a cleared flag is a reviewer reading a private chat, deleted after 90 days; a wrong report is rarer and cannot be withdrawn. On our data the intrusion falls most on long one-to-one chats. Adult cybersex was described, not measured.' The update line says so.

2026-12-16: David attested DoD #1 in his own words in the project thread ('attest done for task-23').
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Interpreted TASK-15/TASK-38's false-alarm rates for the people flagged. The report's Bias section gains 'What a false flag costs': a cleared flag (the common case: a reviewer reads a private chat, the person is told only on request, the text is deleted after 90 days) kept apart from a wrong report (two reviewers, cannot be withdrawn); the consensual-adult case described, not measured (TASK-47 closed unrun); the platform's cost (about four in five first reviews are false alarms at PAN-2012's prevalence, automation bias). Sentinel spreads the intrusion onto long one-to-one chats, game chat at equal length at the preferred setting, and, as a diagnostic, authors new to its index. d1 is covered on PAN-2012 only (decision-171). Slide 7 carries David's line. ACs #1-#2 reworded to what was measurable. Plan alignment-reviewed and diff editorial-reviewed; drafted by Claude Code at David's direction. Follow-up: the brief edit in the notes needs a team member's approval in PR 72; slide 7's script runs slightly over its word budget.
<!-- SECTION:FINAL_SUMMARY:END -->
