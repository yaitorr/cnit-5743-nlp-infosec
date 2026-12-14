---
id: TASK-34
title: Write the final report and record the 10-minute video
status: In Progress
assignee:
  - '@dbmn2212'
created_date: '2026-12-08T10:03:18Z'
updated_date: '2026-12-14T16:25:46Z'
labels:
  - track-both
milestone: m-3
dependencies:
  - TASK-33
  - TASK-11
  - TASK-13
  - TASK-15
  - TASK-23
  - TASK-24
  - TASK-28
  - TASK-29
  - TASK-32
documentation:
  - >-
    backlog/decisions/decision-146 -
    The-editorial-reviewer-keeps-the-reports-working-drafts-in-report-current-until-each-is-moved-into-Office-after-which-the-Office-file-is-the-working-copy.md
  - >-
    backlog/decisions/decision-149 -
    The-report-recommends-privacy-first-a-platform-should-prefer-a-detector-that-keeps-no-store-of-childrens-abuse-conversations-which-today-means-d1-and-accept-any-detection-gap.md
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
- [ ] #4 Report and video show counts and strategy labels only: no quoted or paraphrased messages, no single-conversation trajectories, figures only from committed results/ (never results/private/), and no screens showing data paths or text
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

2026-12-09 (recorded 2026-12-14 by Claude Code at David's direction, who accepted all of Yai's PR 42 review changes): Yai confirmed the split, with changes. (1) Added: the review threshold and what it costs at the operating points we ran (David leads; Yai supplies the review counts). (2) TASK-28 moves under how early; 'adapting to new harms' goes under the dataset gap; limitations name TASK-16, TASK-17 and TASK-18 as open questions if they don't run. (3) Hand-offs: Yai delivers TASK-29's finding for David's privacy section (TASK-24); Yai writes the false-positive rates (TASK-15), David what they mean for the people flagged (TASK-23). (4) The draft lives in the repo: David chose Markdown in report/report.md, exported to Word with report/reference.docx (APA styles); the final PDF goes to dist/. (5) DoD #5: each author attests for their own sections; no agent ticks it. (6) Video: aim for about 9:30, with a slot for recommendations and limitations; David presents what the false-positive rates mean for the people flagged (TASK-23). (7) Proposed brief edit (decision-55), section 'What we'll measure', bridge box. Now: 'Calibration results tell a platform what a review threshold costs'. Contradiction: decision-59 made calibration optional. New wording: 'Results at the operating points we ran tell a platform what a review threshold costs: how many conversations humans must review and how many cases slip through; calibration sharpens this if time allows.'

2026-12-14 (Yai): the instructor's feedback on milestones 1-3, paraphrased. TASK-34's plan says the outline answers each point; report/video/slides.md maps each one to the slide that answers it.

1. Milestone 1: recognising intent is the hard part. Classifiers handle clear-cut cases; the ambiguous ones in between are where they struggle, as the instructor's team found when building a conversation-triage tool.
2. Milestone 1: wrongly flagging someone can harm them about as seriously as a miss harms a child. What role should AI have in "innocent until proven guilty"?
3. Milestone 1: offenders rarely stay on one platform for many turns; after a few they ask to move to another medium. That is a clue, but hard to trace.
4. Milestone 2: no points raised.
5. Milestone 3: Perverted-Justice decoys are adults and do not converse the way minors do (see Ringenberg's work, e.g. Ringenberg, Seigfried-Spellar & Rayz, 2021, Findings of ACL, doi 10.18653/v1/2021.findings-acl.319). Data is likely the project's biggest obstacle: chats representative enough to test on are scarce.

Point 2 sits beside decision-52's k = 50. k prices a moderator's review, not an accusation; the harm of a false accusation is what decision-92, decision-93 and decision-95 guard against.

2026-12-14 (Yai): Claude Code, at Yai's direction, drafted Yai's sections of report/report.md (Model Behaviors; Datasets and Data Quality; Experiment; How Early: Results; Yai's counts under What a Review Threshold Costs; Yai's rates under Bias and Subjectivity; one Limitations point; Yai's references) and the video's slides and script in report/video/slides.md, both from the milestone papers, the committed results and Backlog. Yai still owns those sections and attests to the Definition of Done items about explaining them; no agent ticks those. The slides' per-slide clock (about 9:35 at 140 words a minute) awaits David's confirmation. The editorial reviewer keeps both drafts current until they move into Office (decision-146).
<!-- SECTION:NOTES:END -->
