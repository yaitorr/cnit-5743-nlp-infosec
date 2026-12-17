---
id: decision-188
title: >-
  The report moves into Word on 2026-12-17: the shared Word document is the
  working copy, and every remaining edit and refinement is made there, not in
  report/report.md
date: '2026-12-17T11:14:50Z'
status: accepted
---
## Context

<!-- SECTION:CONTEXT:BEGIN -->
The final report was drafted in report/report.md so drafts could be reviewed in pull requests (TASK-34, decision-146), and exports to Word through scripts/build_report.py (decision-147). The draft is complete apart from the Abstract, which Claude drafted at Yai's direction for both authors to rewrite or approve, and figure placement, which pandoc leaves as placeholders. Before the move, the draft was cleaned for a reader: Backlog task and decision references, owner notes and review markers left the visible text, with provenance kept in HTML comments that neither export shows. The authors also keep a shared Word document in Purdue OneDrive, started as a skeleton: https://purdue0-my.sharepoint.com/:w:/g/personal/baughm16_purdue_edu/cQqvzPd4qgojTLypxXRALEPLEgUDTIbBa0MJ4sRbeG4sLd8Knw. The deadline is 2026-12-18, and final formatting, figures and wording are faster to finish in Word than through Markdown and a rebuild.
<!-- SECTION:CONTEXT:END -->

## Decision

<!-- SECTION:DECISION:BEGIN -->
The draft moves into Word for good on 2026-12-17, as decision-146 provides. The Word export built that day (dist/2026-12-17_baughm16-ytorresv_CNIT-57400_final-report.docx) is fitted into the shared Word document, which from then on is the working copy. Every remaining edit and refinement, including the Abstract, figure placement and the APA title page, is made there. report/report.md gets the one-line move note under its title and is kept as a record, not updated.

Agreed by Yai on 2026-12-17; David, who owns TASK-34, confirms or amends it in review.
<!-- SECTION:DECISION:END -->

## Consequences

<!-- SECTION:CONSEQUENCES:BEGIN -->
Nobody should read numbers from report/report.md after 2026-12-17: a result corrected later is corrected in Word only. The editorial reviewer no longer checks the report draft (decision-146). Pull requests stop carrying report prose, so changes to the report are no longer reviewed in GitHub; the authors review them in Word. The HTML source comments in report/report.md remain the trail from each claim to its result file and decision. Results that change after the move, if any, must be carried into Word by hand.
<!-- SECTION:CONSEQUENCES:END -->

## Alternatives

<!-- SECTION:ALTERNATIVES:BEGIN -->
Keep report.md as the working copy until submission and rebuild the docx for each change: keeps review in GitHub, but every Word-only fix (figures, title page, layout) would be lost on rebuild or made twice. Keep both copies in step: two working copies drift apart, which is what decision-146 exists to prevent.
<!-- SECTION:ALTERNATIVES:END -->

