---
id: TASK-34
title: Write the final report and record the 10-minute video
status: Done
assignee:
  - '@yaitorr'
created_date: '2026-12-08T10:03:18Z'
updated_date: '2026-12-17T12:08:35Z'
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
    backlog/decisions/decision-147 -
    The-report-builds-to-PDF-through-LuaLaTeX-or-to-Word-through-reference.docx-with-one-uv-script-citing-from-the-projects-single-APA-7-bibliography-in-docs-references.md
  - >-
    backlog/decisions/decision-148 -
    Joint-deliverables-are-named-with-both-authors-Purdue-IDs-baughm16-ytorresv-single-author-work-keeps-ytorresv.md
  - >-
    backlog/decisions/decision-146 -
    The-editorial-reviewer-keeps-the-reports-working-drafts-in-report-current-until-each-is-moved-into-Office-after-which-the-Office-file-is-the-working-copy.md
  - >-
    backlog/decisions/decision-149 -
    The-report-recommends-privacy-first-a-platform-should-prefer-a-detector-that-keeps-no-store-of-childrens-abuse-conversations-which-today-means-d1-and-accept-any-detection-gap.md
  - >-
    backlog/decisions/decision-188 -
    The-report-moves-into-Word-on-2026-12-17-the-shared-Word-document-is-the-working-copy-and-every-remaining-edit-and-refinement-is-made-there-not-in-report-report.md.md
priority: high
type: docs
ordinal: 33000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Final deliverables (week 8): written report (50%) and 10-minute video (30%), done together. Draws on every results task and the policy analysis (TASK-30). Exports go in dist/ named YYYY-MM-DD_baughm16-ytorresv_CNIT-57400_<work>.<ext>, both authors' IDs (decision-148).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Report covers how early, who is wrongly flagged, what is retained, policy recommendations and the dataset-gap design
- [x] #2 Video is 10 minutes or less and covers the same questions
- [x] #3 Exports in dist/ with the naming convention; no chat text in either
- [x] #4 Report and video show counts and strategy labels only: no quoted or paraphrased messages, no single-conversation trajectories, figures only from committed results/ (never results/private/), and no screens showing data paths or text
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 If code changed: ruff check and pytest pass
- [x] #2 No data, derived artifacts, or raw chat text committed or displayed (hygiene test passes)
- [x] #3 If output was produced (table, figure, page): rendered result inspected, not just executed
- [x] #4 Steps to reproduce recorded (commands, seeds, pinned versions and model revisions)
- [x] #5 Decisions and reasoning written down, and the owner can explain them without help
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Created 2026-12-08 by Claude Code at David's request, from TASK-30's alignment review: the brief asks for this and no task covered it. Work starts Monday 2026-12-14 per decision-59. Priority set High as a final deliverable; adjust if it conflicts with decision-59's rule on dependencies.

2026-12-08, from TASK-32 (decision-89): the report's ethics and trustworthiness discussion should draw on docs/trustworthy-computing.md, which summarises fairness, privacy, transparency, accountability and robustness across both detectors and the review process.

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

2026-12-14 (Claude Code at Yai's direction, proposed for David): scripts/build_report.py builds report.md to PDF (LuaLaTeX, APA layout like the milestones) or Word (reference.docx) with one uv command, citing from report/references.bib in APA 7; see decision-147, status proposed until David accepts it. Which export is the submission stays David's call. Agent-written; the owners attest DoD #5 for it.

Correction 2026-12-14 to the note above: the bibliography is the project's single docs/references/references.bib (beside the notes on each source), not report/references.bib; tests/test_references.py keeps the bib, those notes and the report's citations in step (decision-147).

2026-12-14, after review (Claude Code at Yai's direction): docs/references/references.bib is a seed list, the six sources docs/references/ already listed, taken from publisher BibTeX (DataCite for Bihani, CEUR-WS's index for the two CLEF 2012 papers); add each further source as the report cites it, by key, since hand-typed citations such as those in the outline's notes are caught by neither the tests nor the build. Rendered and inspected: the PDF (APA 7 student-paper style as far as pandoc's template goes; pandoc's title block, not an APA title page) and the Word export, which reference.docx styles. Accepting decision-147 (setting it to accepted in this PR) is David's call and a condition of merging.

Precision on the note above: the PDF was rendered and looked at page by page; the Word export was only read back through pandoc (structure and text), not opened in Word, so its look is unverified until someone opens it.

2026-12-14: Yai accepted decision-147 (one script that builds the report to PDF or to Word, one format per run, citing from docs/references/references.bib). Which export is the submission is still open.

2026-12-14 (Yai): every export goes under dist/, so the /report.docx ignore rule from the old hand-typed command is dropped. Sources the outline names are added to the bibliography as each section is written, by its owner. Other docs/ files keep readable citations; each source they cite gets a references.bib entry and notes in docs/references/README.md. Yai opened the Word export in Word and it looks right, which completes the check the note above left open. The informational tool check for doctor.py and ONBOARDING.md is TASK-46.

2026-12-14 (Yai, via Claude Code): the draft's typed citations are now bib keys, and its reference list is generated. Claude Code did this at Yai's direction, on #61, for David to accept; David's branch is untouched. The 27 new sources were checked against their DOI, ACL or arXiv record or against the publisher's page. This departs from the earlier note that each owner adds their section's sources, so David should review the changes in his sections. Changes from David's typed list for him to settle: GNET (2025) is now Hamming (2025), and Roblox Corporation (2025a) is now Koneru (2025), since both posts are signed. Roblox (2025b) is left out of the generated list because the text does not cite it; it stays in the bib for slide 2. Liu et al. is the 2023 arXiv preprint, since no ICLR 2024 publication was found. Koehler et al. stays at 2023, the issue year; Crossref gives 2022 for online-first. Inches and Crestani is CEUR Vol-1178, not Vol. 30. Bihani is cited by DOI, not by a ProQuest URL. "internet" is lowercase, as APA 7 has it. The in-text abbreviation [NIST] is dropped. In re Roblox (MDL No. 3166) was added. TechCrunch and ir.roblox.com refuse automated requests, so their bylines are not checked. Conventions now in report/README.md: signed web posts are cited by author; laws and cases are cited in running text and listed through nocite; two-author narrative citations are written with "and" [-@key]. Not done: report/video/slides.md still has the typed list (Inches Vol. 30) and its slide-2 marker, which TechCrunch (2026) can answer. DoD #5 remains the owners' to attest.

2026-12-14 (Yai, via Claude Code): report/video/slides.md's reference list now uses the report's rendered entries (Inches as CEUR Vol-1178, Ringenberg 2021 with initials, Vogt with editors), and slide 2 cites TechCrunch (2026) for the January 2026 age checks, which answers its marker. The PowerPoint deck built from this copy needs the same change.

2026-12-16 (Claude Code, at Yai's direction): report.md and video/slides.md updated for decision-179 and decision-180. The cascade (TASK-18) is now a bound from TASK-37's paired counts in 'What a Review Threshold Costs' and on the last slide (with a be-ready note), not an open question; inversion (TASK-16) and calibration (TASK-17) stay limitations; Limitations adds near-verbatim overlap (TASK-44) and says TASK-47 was specified and not run. The last slide grew about 15 words (deck about 9:47 at 140 wpm). The PowerPoint deck built on 2026-12-14 needs the last slide and slide 6's status carried over.

2026-12-16 (David's follow-ups after decision-179; drafted by Claude Code at David's direction, for his review): title page (course title and instructor as David gave them, due December 18, 2026); Sentinel's one-author finding in How Early: Results (mostly a length effect); alert-rule table row 1 and the 0.9 wording; retention count in Policy Recommendation 3; decision-52's untested cuts and Yai's two points in Limitations; slide 3 script line on which forms alert alone. The PowerPoint export of the deck needs the same slide 3 wording.

2026-12-17, report cleanup before the move into Word (Claude, at Yai's direction): removed Backlog references, owner notes and review markers from report.md's visible text, keeping provenance in HTML source comments; resolved the open markers (PAN-2012 single-expert labels against CONDA's Fleiss' kappa .785, checked in Weld et al. 2021, p. 2409; Figure 1's realized subset sizes in its caption; the Ringenberg 2021 claims narrowed to what its abstract supports); checked the "Claude's draft" sentences against committed results; drafted the Abstract for David and Yai to rewrite or approve (marked); an editorial review ran and its findings were fixed. Built dist/2026-12-17_baughm16-ytorresv_CNIT-57400_final-report.docx and moved the draft into Word (decision-188). Remaining for the owners: approve or rewrite the Abstract, place the figures, and attest that they can explain the report without help.

2026-12-17, finalization checks (Claude, at Yai's direction). Checked: AC #1, since the report has sections on how early, who is wrongly flagged, what each design keeps, policy recommendations and the dataset-gap design; DoD #1, since ruff check, ruff format --check and the suite in environment B pass (2,542 passed, 13 skipped for missing data and plotting extras); DoD #2, since the hygiene tests are in that passing suite; DoD #4, since report/README.md records the build commands and pinned tool versions. Left open: AC #2 to #4 and DoD #3 depend on the video and its export, which this session did not see; DoD #5 is the owners' to attest. report/video/slides.md is marked as a historical draft (the deck in PowerPoint is the working copy). The Word export was fitted into the team's shared Word document with the repo's styles (Georgia 11 pt, APA 7 headings and hanging references); saving it back was refused while the file was open in Word.

2026-12-17, the shared Word document (Claude, at Yai's direction). Correction to the note above: the save went through once the file was closed in Word. The live copy then got, as new versions with each earlier one kept in history: the 14 figures (SVG with PNG fallback, APA labels and notes); an editorial review's APA fixes and density cuts, checked against the PowerPoint deck (about 15,500 to 13,200 words: headings regrouped into Focus Areas and Datasets and Experiment and Results, Innocent Until Proven Guilty moved under Policy Recommendations, the weights table labeled Table 1, cross-references matched to headings, Morris et al. 2023 and 18 U.S.C. 2258B added); the deck's title, "Using Language Models to Catch Early Online Grooming and the Cost to Privacy From Bias and Subjectivity Risks"; a Conclusion drawn from the deck's summary slide; and Dr. Rayz's Milestone 1 feedback cited as a personal communication of November 11, 2026. Still open for the owners: the Milestone 3 feedback date, a statute citation for Arkansas's teen privacy law, the Abstract's marker, and a look at the layout in Word, since only a text preview was checked.

2026-12-17, proposed brief edits (decision-55), from the final editorial review of the report. For a team member to approve in the pull request that carries this task; nothing is published until then.
1. Header title. Now: "Catching grooming early, and what it costs kids' privacy". Contradicted by: the report and the video now use the deck's title (Yai, 2026-12-17). New: "Using language models to catch early online grooming, and the cost to privacy from bias and subjectivity risks".
2. The two detectors, d1, Strength. Now: "Explicit sexual talk, secrecy and coercion can raise an alert on their own; trust-building, isolation, deception and the rest add weight." Contradicted by: the alert rule as built (decision-154; the report's Model Behaviors and Table 1): sexualization does not alert alone at the 5% target, secrecy and coercion alert alone only when a minor is evident, and deception carries no weight. New: "Secrecy and coercion can raise an alert on their own when a participant is evidently a minor; explicit sexual talk weighs as much but cannot, because it is common in harmless adult chat. Trust-building, isolation and the rest add weight; deception is shown to the reviewer but not weighted." Note: the deck's slide 3 script says "are meant to alert on their own", which the recording should keep or correct.
3. The two detectors, closing note on the cascade. Now: "on our data, the two detectors' paired results show it would catch fewer grooming conversations than either alone." Contradicted by: the report's bound holds at d1's own threshold only (decision-179). New: "on our data, the two detectors' paired results show that, at d1's own threshold, it would catch fewer grooming conversations than either alone (and flag fewer harmless ones) and could alert no earlier than Sentinel."
4. Focus area: bias and subjectivity. Now: "comparing slang-heavy and standard English". Contradicted by: the report groups CONDA's matches by their share of slang; nothing is measured as standard English. New: "grouping matches by their share of slang".
5. Where we stand. Now: the report and video are under way; trustworthy computing is in review; what the false positives mean for the people flagged and the privacy argument are still to do. Contradicted by: the report now contains both (What a false flag costs; Privacy: What Each Design Keeps and its recommendation), trustworthy computing merged (TASK-32), and the report moved into Word (decision-188). New: "The report is complete in Word and due December 18. Done: [as now], trustworthy computing, what false positives mean for the people flagged, and the privacy argument, which recommends Sentinel for now with its index under deletion and access rules, privacy first remaining the goal."
6. Optional, Where we stand, first-flag item. New: "(both detectors flag before the first suspicious message more often than chance: first flags come early, not on the marked content)".
7. Update line: "Updated December 17, 2026: the title now matches the report and video; d1's alert rule as built, the cascade bound's scope, the slang comparison and the report's completion are reflected."

2026-12-17, correction to the Word-copy note above: the Arkansas citation is no longer open. A side session at Yai's request cited Arkansas Act 952 of 2025 (Ark. Code Ann. §§ 4-88-1501 to -1505, in effect July 1, 2026), whose § 4-88-1503(a)(1)(D) limits keeping a child's or teen's (under 17) personal information to what is reasonably necessary; the report sentence and a reference entry were added in the live copy (version 1810f4e512e0). docs/policy-analysis.md's Arkansas row can cite the statute the same way.

2026-12-17: the Milestone 3 feedback date is no longer open. The Dataset Gap's data-problem paragraph now cites it as (J. Rayz, personal communication, December 2, 2026), beside the four Milestone 1 citations of November 11, 2026 (live copy version after 1810f4e512e0).

2026-12-17: AC #2, #3 and #4 and DoD #3 checked on Yai's attestation (Yai, now the assignee, confirmed the recorded video is 10 minutes or less, exported to dist/ under the naming convention, with no chat text or screens showing data). Claude saw the PowerPoint deck and its notes (14 slides, a timed script ending at about 9:41, counts, strategy labels and committed figures only) and the report's full text and a rendered preview, but not the recorded video or its export. DoD #5 is Yai's to attest.

2026-12-17: DoD #5 checked by Claude on Yai's explicit instruction ("check DoD5 on my behalf"); the attestation that the decisions and reasoning are written down and that the owner can explain them without help is Yai's, as assignee. Task set to Done.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
The final report and the 10-minute video are delivered. The report was written in report/report.md, cleaned of Backlog references (provenance kept in source comments), exported to Word and moved into the team's shared Word document (decision-188), where the last edits were made: the 14 figures, APA 7 formatting (Georgia 11, headings, labeled tables and figures, notes, references), an editorial review's fixes and density cuts checked against the deck (about 15,500 to 13,200 words), the deck's title, a conclusion, and dated citations of the instructor's feedback and the Arkansas statute. The deck moved into PowerPoint (slides.md is a historical draft). Verified: ruff and the environment B suite pass; the report answers how early, who is wrongly flagged, what each design keeps, policy and the dataset gap; cross-references resolve; the Word copy was read back byte for byte after each save. The video items rest on Yai's attestation. Follow-ups: the proposed brief edits in the notes need a team member's approval in this task's pull request; the Abstract's marker and a final look at the layout in Word are the authors'.
<!-- SECTION:FINAL_SUMMARY:END -->
