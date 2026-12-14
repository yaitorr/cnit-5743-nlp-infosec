---
id: TASK-34
title: Write the final report and record the 10-minute video
status: In Progress
assignee:
  - '@dbmn2212'
created_date: '2026-12-08T10:03:18Z'
updated_date: '2026-12-12T16:35:22Z'
labels:
  - track-both
milestone: m-3
dependencies:
  - TASK-33
priority: high
type: docs
ordinal: 33000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Final deliverables (week 8): written report (50%) and 10-minute video (30%), done together. Draws on every results task and the policy analysis (TASK-30). Exports go in dist/ named YYYY-MM-DD_ytorresv_CNIT-57400_<work>.<ext>.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Report covers how early, who is wrongly flagged, what is retained, policy recommendations and the dataset-gap design
- [ ] #2 Video is 10 minutes or less and covers the same questions
- [ ] #3 Exports in dist/ with the naming convention; no chat text in either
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
Created 2026-12-08 by Claude Code at David's request, from TASK-30's alignment review: the brief asks for this and no task covered it. Work starts Monday 2026-12-14 per decision-59. Priority set High as a final deliverable; adjust if it conflicts with decision-59's rule on dependencies.

2026-12-09, from TASK-30 (the PR 34 review, at Yai's direction): before the report cites the policy analysis, check the sources it marks as secondary against primary text (its section 6, item 1: the MDL 3166 counts and the Ninth Circuit ruling, the state-suit list, Lawshe v. Verizon, and the state table rows not read clause by clause).

2026-12-09 (Yai's call): in the source checks above, the MDL 3166 counts are optional; the report may cite the tracker's figures as approximate, naming the source.

2026-12-09 (Claude Code at David's direction): David drives the report for now. Outline built from the course's milestone instructions (steps 1-5), the three milestone papers and the instructor's feedback, and the project brief. Steps 1-3 were covered by milestones 1-2; step 4's experiment, data quality and dataset gap, and step 5, appear first in this report. Split agreed by David (to confirm with Yai): David leads the application framing, the nature of the data (step 2), the d1 question set and alert rule paragraphs, privacy (TASK-24), the dataset gap (TASK-33), trustworthy computing including 'innocent until proven guilty' (TASK-32), policy recommendations (TASK-30, TASK-31) and references; Yai leads model behaviors (step 3), datasets and data quality, the experiment and results, and bias results (TASK-15, TASK-23, TASK-28); abstract and limitations shared. Drafting happens in a Microsoft Word shell shared through SharePoint (no chat text or data in it); the final PDF goes to dist/ per AC #3.

From TASK-38 (2026-12-12, Yai): three points for the experiment-design and results discussion. TASK-38's notes have the details and caveats; the results page carries them (the TASK-38 section, and "How far a 5% target carries" under the review-cost section).

1. Newcomers versus known authors (a known author also wrote chats on Sentinel's index side). Clipped skewness at the 5% target flags harmless chats by new and known authors at almost the same rate over all chats (2.8% against 2.4%). Among chats long enough to flag (6+ messages, 2+ authors) the gap is large: 17.2% against 5.6%. This bears on fairness (TASK-15) and on an evasion hypothesis for the threat model, aging accounts (see TASK-38's note for TASK-32), which PAN-2012 cannot test.
2. Population: validation holds only new authors (decision-72), so a target met on validation is a target for newcomers, and a platform's review load depends on its mix of new and returning users.
3. Precision: the 95% intervals treat conversations as independent, but an author's conversations are flagged together, so every interval is somewhat too narrow, validation's most. The size of the effect is not measured; TASK-37 owns the interval method.

Correction 2026-12-12 to the TASK-38 note above: point 3 says every interval is too narrow "validation's most". Clustering by author makes every interval somewhat too narrow, on validation and on test alike; validation's interval is wider only because it has fewer chats.

2026-12-12, from TASK-38: two report figures carry its points, sentinel-recall-by-overlap (recall with and without a harmful-only line, by length band) and sentinel-false-alarms-by-author (false alarms on validation and on test by new and known authors, long chats). See report/README.md for how to read each and its caveats.
<!-- SECTION:NOTES:END -->
